"""Validate Odin 6.18 K8 config/firmware and optionally a compressed image.

This script performs local read-only checks; it does not prove the source,
binary, .config, or firmware were produced together by a specific build.
"""
import hashlib
from pathlib import Path
import re
import sys

config_only = len(sys.argv) == 4 and sys.argv[3] == '--config-only'
if len(sys.argv) not in (3,4):
    raise SystemExit('usage: verify_odin_k8_config.py <kernel.config> <st_fts_k8.ftb> [Image.gz|--config-only]')
config_path, fw_path = map(Path, sys.argv[1:3])
image_path = None if config_only else (Path(sys.argv[3]) if len(sys.argv)==4 else None)
config_text = config_path.read_text(encoding='utf-8', errors='replace')
values = {}
for line in config_text.splitlines():
    line = line.strip()
    if line.startswith('# CONFIG_') and line.endswith(' is not set'):
        values[line[2:].split()[0]] = 'n'
    elif line.startswith('CONFIG_') and '=' in line:
        key,val = line.split('=',1); values[key]=val.strip()

required_y = [
    'CONFIG_MACH_XIAOMI_ODIN',
    'CONFIG_TOUCHSCREEN_ST_FTS_V521_SPI',
    'CONFIG_TOUCHSCREEN_ST_FTS_V521_SPI_K8_READONLY',
    'CONFIG_TOUCHSCREEN_XIAOMI_TOUCHFEATURE',
    'CONFIG_SPI_MSM_GENI',
    'CONFIG_F2FS_UNFAIR_RWSEM',
    'CONFIG_USB_GADGET', 'CONFIG_USB_CONFIGFS', 'CONFIG_USB_CONFIGFS_F_FS',
    'CONFIG_USB_DWC3', 'CONFIG_USB_DWC3_DUAL_ROLE', 'CONFIG_USB_DWC3_QCOM',
    # Odin's sm8350 DTS binds the legacy QCOM DWC3 wrapper to the MSM USB2
    # HS PHY and QMP SS PHY; FEMTO V2 is not the PHY on this board.
    'CONFIG_USB_PHY', 'CONFIG_MSM_HSUSB_PHY', 'CONFIG_USB_MSM_SSPHY_QMP',
]
for key in required_y:
    print(f'{key}={values.get(key,"MISSING")}')
    if values.get(key)!='y': raise SystemExit(f'required config missing: {key}')
if values.get('CONFIG_MACH_XIAOMI_VENUS') == 'y':
    raise SystemExit('wrong board enabled: CONFIG_MACH_XIAOMI_VENUS=y')
if values.get('CONFIG_TOUCHSCREEN_ST_FTS_V521_SPI_K2', 'n') != 'n':
    raise SystemExit('wrong touch variant enabled: K2 option must be off for Odin K8')
if values.get('CONFIG_TOUCHSCREEN_ST_FTS_V521_SPI_K2_AUTO_UPDATE', 'n') != 'n':
    raise SystemExit('K2 automatic update must be off for Odin K8 candidate')
if values.get('CONFIG_EXTRA_FIRMWARE') != '"st_fts_k8.ftb"':
    raise SystemExit('CONFIG_EXTRA_FIRMWARE must contain only st_fts_k8.ftb')
if values.get('CONFIG_EXTRA_FIRMWARE_DIR') != '"prebuilts/firmware/odin"':
    raise SystemExit('unexpected embedded firmware directory')
if values.get('CONFIG_USB_DWC3_MSM') == 'y':
    raise SystemExit('legacy USB_DWC3_MSM must be off for Odin K8 candidate')
if values.get('CONFIG_USB_CONFIGFS_F_FS') != 'y':
    raise SystemExit('USB_CONFIGFS_F_FS must be enabled for the FunctionFS ADB gadget')

fw=fw_path.read_bytes()
want='dedfe0fd65d0801d2d7a557f6d87d01fa1fe6d341494a565f28fa623d5144c79'
h=hashlib.sha256(fw).hexdigest()
print('K8 firmware bytes=',len(fw),'sha256=',h,'magic=',fw[:4].hex())
target = fw[8:10]
print('K8 firmware target=', target.hex())
if len(fw)!=124072 or h!=want or fw[:4]!=b'\x55\xaa\x55\xaa' or target != b'\x36\x40':
    raise SystemExit('K8 firmware does not match extracted stock vendor file')
if values.get('CONFIG_EXTRA_FIRMWARE') != '"st_fts_k8.ftb"':
    raise SystemExit('only K8 firmware may be embedded in Odin candidate')
if image_path is not None:
    if not image_path.is_file() or image_path.read_bytes()[:2] != b'\x1f\x8b':
        raise SystemExit('Image.gz missing or invalid gzip header')
    print('Image.gz bytes=',image_path.stat().st_size,'sha256=',hashlib.sha256(image_path.read_bytes()).hexdigest())
else:
    print('Image.gz validation deferred until after build')
print('PASS: Odin board, FTS K8, firmware and USB gadget config validated')
