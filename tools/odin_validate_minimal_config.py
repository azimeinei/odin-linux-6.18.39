"""Static check that Odin config symbols exist in v6.18.39 Kconfig files."""
from pathlib import Path
import re
import sys
root = Path(__file__).resolve().parents[1]
cfg = Path(sys.argv[1]) if len(sys.argv) > 1 else root / "arch/arm64/configs/odin_6.18.39_minimal.config"
all_text = "\n".join(p.read_text(encoding="utf-8", errors="ignore") for p in root.rglob("Kconfig*") if p.is_file())
known = set(re.findall(r"\b(?:config|menuconfig)\s+([A-Za-z0-9_]+)", all_text))
vals = []
for line in cfg.read_text(encoding="utf-8").splitlines():
    if line.startswith("CONFIG_") and "=" in line:
        vals.append(line.split("=", 1)[0][7:])
    elif line.startswith("# CONFIG_") and line.endswith(" is not set"):
        vals.append(line[9:-11])
missing = sorted(set(vals) - known - {"ARCH_QCOM", "ARM64_4K_PAGES", "ARM64_VA_BITS_39", "ARM64_PA_BITS_48", "CPU_LITTLE_ENDIAN", "EFI_STUB"})
print(f"config symbols={len(set(vals))} Kconfig symbols={len(known)} missing={len(missing)}")
for item in missing:
    print("MISSING", item)
if missing:
    raise SystemExit(1)
