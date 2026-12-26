"""Validate Odin's Android, secure UFS, and SukiSU LKM requirements."""
from pathlib import Path
import sys


REQUIRED_Y = (
    "ARCH_QCOM",
    "ARCH_LAHAINA",
    "ANDROID",
    "ANDROID_BINDER_IPC",
    "ANDROID_BINDERFS",
    "BLK_DEV_DM",
    "BLK_INLINE_ENCRYPTION",
    "BLK_INLINE_ENCRYPTION_FALLBACK",
    "DEVTMPFS",
    "DEVTMPFS_MOUNT",
    "DM_CRYPT",
    "DM_UEVENT",
    "DM_VERITY",
    "DM_VERITY_FEC",
    "EXT4_FS",
    "F2FS_FS",
    "FS_ENCRYPTION",
    "FS_ENCRYPTION_ALGS",
    "FS_ENCRYPTION_INLINE_CRYPT",
    "FS_VERITY",
    "FS_VERITY_BUILTIN_SIGNATURES",
    "KALLSYMS",
    "KALLSYMS_ALL",
    "KSU_MANUAL_SU",
    "MODULES",
    "MSM_GENI_SE",
    "MSM_HSUSB_PHY",
    "OVERLAY_FS",
    "QCOM_SCM",
    "QTI_BATTERY_CHARGER_ODIN",
    "QTI_CRYPTO_COMMON",
    "QTI_HW_KEY_MANAGER",
    "SERIAL_MSM_GENI",
    "SCSI_UFSHCD",
    "SCSI_UFSHCD_PLATFORM",
    "SCSI_UFS_QCOM",
    "SCSI_UFS_CRYPTO",
    "SCSI_UFSHCD_QTI",
    "SCSI_UFS_CRYPTO_QTI",
    "SECURITY_NETWORK",
    "SECURITY_SELINUX",
    "USB_CONFIGFS",
    "USB_CONFIGFS_F_FS",
    "USB_DWC3",
    "USB_DWC3_MSM",
    "USB_DWC3_QCOM",
    "USB_F_FS",
    "USB_GADGET",
    "USB_ROLE_SWITCH",
    "TOUCHSCREEN_ST_FTS_V521_SPI",
    "TOUCHSCREEN_XIAOMI_TOUCHFEATURE",
)

REQUIRED_VALUES = {
    "ARM64_VA_BITS": "39",
    "ARM64_PA_BITS": "48",
    "LOCALVERSION": '""',
    "LOCALVERSION_AUTO": "n",
}

REQUIRED_N = (
    "DEBUG_INFO_BTF",
    "DEBUG_INFO_BTF_MODULES",
    "QTI_BATTERY_CHARGER_VENUS",
    "TOUCHSCREEN_ST_FTS_V521_SPI_K2",
)

REQUIRED_M = (
    "KSU",
)


def read_config(path: Path) -> dict[str, str]:
    values: dict[str, str] = {}
    for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
        if line.startswith("CONFIG_") and "=" in line:
            key, value = line.split("=", 1)
            values[key[7:]] = value
        elif line.startswith("# CONFIG_") and line.endswith(" is not set"):
            values[line[9:-11]] = "n"
    return values


def main() -> int:
    if len(sys.argv) != 2:
        raise SystemExit("usage: odin_validate_65_config.py <.config>")
    path = Path(sys.argv[1])
    if not path.is_file():
        raise SystemExit(f"missing config: {path}")

    values = read_config(path)
    failures = [
        f"CONFIG_{name}={values.get(name, '<absent>')} (expected y)"
        for name in REQUIRED_Y
        if values.get(name) != "y"
    ]
    failures.extend(
        f"CONFIG_{name}={values.get(name, '<absent>')} (expected {expected})"
        for name, expected in REQUIRED_VALUES.items()
        if values.get(name) != expected
    )
    failures.extend(
        f"CONFIG_{name}={values.get(name, '<absent>')} (expected n)"
        for name in REQUIRED_N
        if values.get(name, "n") != "n"
    )
    failures.extend(
        f"CONFIG_{name}={values.get(name, '<absent>')} (expected m)"
        for name in REQUIRED_M
        if values.get(name) != "m"
    )
    print(f"checked Odin/Android options in {path}")
    if failures:
        print("\n".join(failures))
        return 1
    print("Odin UFS HWKM, Android, USB, GENI, and SukiSU LKM options are enabled")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
