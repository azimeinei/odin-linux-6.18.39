"""Audit the Odin v6.18.39 DTS port without compiling or touching a device."""
from pathlib import Path
import re
root = Path(__file__).resolve().parents[1]
dts = root / "arch/arm64/boot/dts/qcom/sm8350-xiaomi-odin.dts"
s = dts.read_text(encoding="utf-8")
# Remove C-style comments before token balance checks; DTS comments may contain << operators.
code = re.sub(r"/\*.*?\*/", "", s, flags=re.S)
errors = []
for forbidden in ("pcie0_port0", "dwc3-qcom-legacy", "qcom,lahaina-gcc", "qcom,lahaina-videocc", "qcom,lahaina-dispcc", "qcom,lahaina-gpucc"):
    if forbidden in s:
        errors.append(f"forbidden vendor-only token: {forbidden}")
if code.count("{") != code.count("}"):
    errors.append("brace imbalance")
if code.count("(") != code.count(")"):
    errors.append("parenthesis imbalance")
if code.count("<") != code.count(">"):
    errors.append("angle-token imbalance")
qcom_dts = "\n".join(p.read_text(encoding="utf-8", errors="ignore") for p in (root / "arch/arm64/boot/dts/qcom").glob("*.dts*") if p.is_file())
refs = sorted(set(re.findall(r"&([A-Za-z0-9_]+)", s)))
missing = [ref for ref in refs if not re.search(r"\b" + re.escape(ref) + r"\s*:", qcom_dts)]
if missing:
    errors.append("missing labels: " + ", ".join(missing))
print(f"DTS={dts}")
print(f"labels={len(refs)} missing={len(missing)} braces={s.count('{')}/{s.count('}')} angles={s.count('<')}/{s.count('>')}")
if errors:
    for error in errors:
        print("ERROR", error)
    raise SystemExit(1)
print("PASS: Odin DTS port static audit")
