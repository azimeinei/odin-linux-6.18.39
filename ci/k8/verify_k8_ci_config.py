from pathlib import Path
import hashlib
import sys

if len(sys.argv) != 3:
    raise SystemExit("usage: verify_k8_ci_config.py <config> <firmware>")
config = Path(sys.argv[1]).read_text(encoding="utf-8", errors="replace").splitlines()
fw = Path(sys.argv[2]).read_bytes()
values = {}
for line in config:
    line = line.strip()
    if line.startswith("# CONFIG_") and line.endswith(" is not set"):
        values[line[2:].split()[0]] = "n"
    elif line.startswith("CONFIG_") and "=" in line:
        key, value = line.split("=", 1)
        values[key] = value.strip()

def require(key, expected):
    actual = values.get(key, "MISSING")
    print(f"{key}={actual}")
    if actual != expected:
        raise SystemExit(f"{key}: expected {expected}, got {actual}")

for key in (
    "CONFIG_ARCH_QCOM",
    "CONFIG_ARCH_LAHAINA",
    "CONFIG_TOUCHSCREEN_ST_FTS_V521_SPI",
    "CONFIG_TOUCHSCREEN_ST_FTS_V521_SPI_K8_READONLY",
):
    require(key, "y")
require("CONFIG_TOUCHSCREEN_ST_FTS_V521_SPI_K2", "n")
# K2_AUTO_UPDATE depends on K2 and is legitimately absent after K2=n.
auto_update = values.get("CONFIG_TOUCHSCREEN_ST_FTS_V521_SPI_K2_AUTO_UPDATE", "n")
print(f"CONFIG_TOUCHSCREEN_ST_FTS_V521_SPI_K2_AUTO_UPDATE={auto_update}")
if auto_update != "n":
    raise SystemExit(f"CONFIG_TOUCHSCREEN_ST_FTS_V521_SPI_K2_AUTO_UPDATE: expected n/absent, got {auto_update}")
require("CONFIG_EXTRA_FIRMWARE", '"st_fts_k8.ftb"')
require("CONFIG_EXTRA_FIRMWARE_DIR", '"prebuilts/firmware/odin"')
if len(fw) != 124072 or fw[:4] != bytes.fromhex("55aa55aa") or fw[8:10] != bytes.fromhex("3640"):
    raise SystemExit("K8 firmware size/magic/target mismatch")
want = "dedfe0fd65d0801d2d7a557f6d87d01fa1fe6d341494a565f28fa623d5144c79"
actual = hashlib.sha256(fw).hexdigest()
print(f"firmware_sha256={actual}")
if actual != want:
    raise SystemExit("K8 firmware SHA-256 mismatch")
print("PASS: K8 CI config and firmware validated")
