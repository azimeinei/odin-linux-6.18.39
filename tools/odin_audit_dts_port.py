"""Audit the Odin v6.18.39 DTS port without compiling or touching a device."""
import argparse
from pathlib import Path
import re

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--dts", type=Path, help="audit this DTS instead of the repo default")
parser.add_argument(
    "--reserved-memory-only",
    action="store_true",
    help="skip mainline label and general syntax checks",
)
args = parser.parse_args()

root = Path(__file__).resolve().parents[1]
dts = args.dts or root / "arch/arm64/boot/dts/qcom/sm8350-xiaomi-odin.dts"
s = dts.read_text(encoding="utf-8")
# Remove C-style comments before token balance checks; DTS comments may contain << operators.
code = re.sub(r"/\*.*?\*/", "", s, flags=re.S)
errors = []
for forbidden in ("pcie0_port0", "dwc3-qcom-legacy", "qcom,lahaina-gcc", "qcom,lahaina-videocc", "qcom,lahaina-dispcc", "qcom,lahaina-gpucc"):
    if forbidden in s:
        errors.append(f"forbidden vendor-only token: {forbidden}")

def node_body(source, pattern, label):
    matches = list(re.finditer(pattern, source, flags=re.S | re.M))
    if len(matches) != 1:
        errors.append(f"expected exactly one {label} node, found {len(matches)}")
        return None
    return matches[0].group(1)

def reg_range(body, label):
    match = re.search(r"\breg\s*=\s*<([^>]+)>;", body)
    if not match:
        errors.append(f"{label} has no reg property")
        return None
    try:
        cells = [int(cell, 0) for cell in match.group(1).split()]
    except ValueError:
        errors.append(f"{label} has a non-integer reg cell")
        return None
    if len(cells) != 4:
        errors.append(f"{label} reg must contain two address and two size cells")
        return None
    return (cells[0] << 32) | cells[1], (cells[2] << 32) | cells[3]

def rounddown_power_of_two(value):
    return 1 << (value.bit_length() - 1) if value else 0

removed = node_body(
    code,
    r"^\s*(?:removed_mem|odin_removed_mem):\s*memory@[^\s{]+\s*\{(.*?)^\s*\};",
    "removed memory",
)
ramoops_matches = list(
    re.finditer(r"^\s*(ramoops@[^\s{]+)\s*\{(.*?)^\s*\};", code, flags=re.S | re.M)
)
stock_start = 0xd8800000
stock_end = stock_start + 0x0a000000
if len(ramoops_matches) == 0:
    if removed is not None and reg_range(removed, "removed_mem") != (stock_start, stock_end - stock_start):
        errors.append("default removed_mem no longer matches the full stock 160 MiB range")
    if removed is not None and not re.search(r"^[ \t]*no-map[ \t]*;", removed, flags=re.M):
        errors.append("removed_mem must remain excluded from the linear map with no-map")
elif len(ramoops_matches) == 1:
    ramoops_name, ramoops_body = ramoops_matches[0].groups()
    ramoops_range = reg_range(ramoops_body, ramoops_name)
    if not re.search(r"^[ \t]*/delete-node/[ \t]+memory@d8800000[ \t]*;", code, flags=re.M):
        errors.append("ramoops diagnostic must delete the inherited memory@d8800000 node")
    removed_range = reg_range(removed, "removed memory") if removed is not None else None
    if 'compatible = "ramoops";' not in ramoops_body:
        errors.append("ramoops node is missing its compatible")
    if not re.search(r"^[ \t]*no-map[ \t]*;", ramoops_body, flags=re.M):
        errors.append("ramoops region must be excluded from the linear map with no-map")
    if removed is not None and not re.search(r"^[ \t]*no-map[ \t]*;", removed, flags=re.M):
        errors.append("removed_mem must remain excluded from the linear map with no-map")
    if ramoops_range is None or removed_range is None:
        pass
    elif (
        ramoops_range[0] != stock_start
        or ramoops_range[1] == 0
        or removed_range[0] != ramoops_range[0] + ramoops_range[1]
        or removed_range[0] + removed_range[1] != stock_end
    ):
        errors.append("ramoops and removed_mem do not split the stock 160 MiB region contiguously")
    buffer_total = 0
    buffer_sizes = {}
    for prop in ("console-size", "record-size", "pmsg-size", "ftrace-size", "ecc-size"):
        match = re.search(rf"\b{prop}\s*=\s*<([^>]+)>;", ramoops_body)
        if match:
            try:
                cells = [int(cell, 0) for cell in match.group(1).split()]
            except ValueError:
                errors.append(f"ramoops {prop} has a non-integer cell")
                continue
            if len(cells) != 1:
                errors.append(f"ramoops {prop} must contain exactly one cell")
                continue
            size = cells[0]
            if size < 0 or size > 0xffffffff:
                errors.append(f"ramoops {prop} must fit an unsigned 32-bit cell")
                continue
            if prop != "ecc-size":
                size = rounddown_power_of_two(size)
            buffer_sizes[prop] = size
            if prop != "ecc-size":
                if prop != "record-size":
                    buffer_total += size
    if ramoops_range is not None and buffer_total > ramoops_range[1]:
        errors.append(
            f"ramoops buffers require {buffer_total:#x} bytes, "
            f"but the reserved region is only {ramoops_range[1]:#x} bytes"
        )
    dump_size = (
        ramoops_range[1] - buffer_total
        if ramoops_range is not None and buffer_total <= ramoops_range[1]
        else 0
    )
    record_size = buffer_sizes.get("record-size", 0)
    if record_size and record_size > dump_size:
        errors.append(
            f"ramoops record-size {record_size:#x} exceeds the dmesg area {dump_size:#x}"
        )
    ecc_size = buffer_sizes.get("ecc-size", 0)
    if ecc_size:
        for prop in ("console-size", "record-size", "pmsg-size", "ftrace-size"):
            buffer_size = buffer_sizes.get(prop, 0)
            if not buffer_size:
                continue
            ecc_blocks = (
                max(buffer_size - ecc_size, 0) + 128 + ecc_size - 1
            ) // (128 + ecc_size)
            ecc_total = (ecc_blocks + 1) * ecc_size
            if ecc_total >= buffer_size:
                errors.append(f"ramoops ecc-size leaves no usable space in {prop}")
else:
    errors.append(f"expected at most one ramoops node, found {len(ramoops_matches)}")

if args.reserved_memory_only:
    print(f"DTS={dts}")
    if errors:
        for error in errors:
            print("ERROR", error)
        raise SystemExit(1)
    print("PASS: Odin reserved-memory audit")
    raise SystemExit(0)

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
