"""Generate a reproducible Odin v6.18.39 config from arm64 defconfig.

This is intentionally a config generator, not a build or flashing tool.
It only changes the checked-in out-of-tree overlay symbols and writes a
separate output .config; it never touches a device or userdata.
"""
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
OVERLAY = ROOT / "arch/arm64/configs/odin_6.18.39_minimal.config"

if len(sys.argv) != 2:
    raise SystemExit("usage: odin_apply_minimal_config.py <output.config>")
out = Path(sys.argv[1])
if out.exists():
    raise SystemExit(f"refusing overwrite: {out}")
base = ROOT / "arch/arm64/configs/defconfig"
lines = base.read_text(encoding="utf-8").splitlines()
values = {}
for line in lines:
    if line.startswith("CONFIG_") and "=" in line:
        key, value = line.split("=", 1)
        values[key] = value
    elif line.startswith("# CONFIG_") and line.endswith(" is not set"):
        values[line[2:-11]] = "n"
for line in OVERLAY.read_text(encoding="utf-8").splitlines():
    if line.startswith("CONFIG_") and "=" in line:
        key, value = line.split("=", 1)
        values[key] = value
    elif line.startswith("# CONFIG_") and line.endswith(" is not set"):
        values[line[2:-11]] = "n"
ordered = sorted(values)
out.parent.mkdir(parents=True, exist_ok=True)
out.write_text("\n".join(f"{key}={values[key]}" for key in ordered) + "\n", encoding="utf-8")
print(f"wrote {out} with {len(ordered)} symbols")
