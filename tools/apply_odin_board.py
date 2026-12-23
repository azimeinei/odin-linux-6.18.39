"""Copy the Odin mainline DTB port into an extracted Linux v6.18.39 source tree."""
import argparse
from pathlib import Path

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("linux_source_root", type=Path)
parser.add_argument(
    "--defer-early-sysregs",
    action="store_true",
    help="apply the experimental CPACR_EL1/MDSCR_EL1 deferral in __cpu_setup()",
)
parser.add_argument(
    "--odin-text-offset",
    type=lambda value: int(value, 0),
    choices=(0x80000,),
    metavar="0x80000",
    help="experimental ARM64 Image offset matching the observed stock load address; not a proven fix",
)
parser.add_argument(
    "--odin-segment-align-4k",
    action="store_true",
    help="experimental PE layout matching stock Odin/Venus raw Images",
)
parser.add_argument(
    "--mask-early-debug",
    action="store_true",
    help="mask PSTATE.D at primary_entry as an opt-in ABL handoff experiment",
)
args = parser.parse_args()

repo = Path(__file__).resolve().parents[1]
root = args.linux_source_root.resolve()
if not (root / "Makefile").is_file():
    raise SystemExit(f"not a Linux source tree: {root}")
rel = Path("arch/arm64/boot/dts/qcom")
source = repo / rel / "sm8350-xiaomi-odin.dts"
target = root / rel / source.name
target.parent.mkdir(parents=True, exist_ok=True)
target.write_bytes(source.read_bytes())
config_src = repo / "arch/arm64/configs/odin_6.18.39_minimal.config"
config_dst = root / "arch/arm64/configs/odin_6.18.39_minimal.config"
config_dst.write_bytes(config_src.read_bytes())
tools_dst = root / "tools"
for helper in repo.glob("tools/odin_*.py"):
    (tools_dst / helper.name).write_bytes(helper.read_bytes())
mk = root / rel / "Makefile"
text = mk.read_text(encoding="utf-8")
entry = "dtb-$(CONFIG_ARCH_QCOM)\t+= sm8350-xiaomi-odin.dtb"
if entry not in text:
    anchor = "dtb-$(CONFIG_ARCH_QCOM)\t+= sm8350-sony-xperia-sagami-pdx215.dtb"
    if anchor not in text:
        raise SystemExit("cannot locate SM8350 DTB insertion anchor")
    text = text.replace(anchor, anchor + "\n" + entry, 1)
    mk.write_text(text, encoding="utf-8", newline="\n")
print(f"installed {target}, {config_dst}, and Odin config/audit helpers")

if args.defer_early_sysregs:
    proc = root / "arch/arm64/mm/proc.S"
    proc_text = proc.read_text(encoding="utf-8")
    old = """\tmsr\tcpacr_el1, xzr\t\t\t// Reset cpacr_el1
\tmov\tx1, MDSCR_EL1_TDCC\t\t// Reset mdscr_el1 and disable
\tmsr\tmdscr_el1, x1\t\t\t// access to the DCC from EL0
"""
    new = """\t// Odin experiment: defer CPACR_EL1/MDSCR_EL1 writes past early setup.
\tnop
\tnop
\tnop
"""
    if old not in proc_text:
        raise SystemExit("cannot locate __cpu_setup CPACR/MDSCR sequence")
    proc.write_text(proc_text.replace(old, new, 1), encoding="utf-8", newline="\n")
    print(f"applied experimental early sysreg deferral to {proc}")

if args.odin_text_offset is not None:
    head = root / "arch/arm64/kernel/head.S"
    head_text = head.read_text(encoding="utf-8")
    old = (
        "\t.quad\t0\t\t\t\t// Image load offset from start of RAM, little-endian\n"
    )
    new = (
        f"\t.quad\t0x{args.odin_text_offset:x}\t\t\t\t// "
        "Image load offset from start of RAM, little-endian\n"
    )
    if head_text.count(old) != 1:
        raise SystemExit("cannot uniquely locate ARM64 Image text_offset field")
    head.write_text(head_text.replace(old, new, 1), encoding="utf-8", newline="\n")
    print(f"set ARM64 Image text_offset to {args.odin_text_offset:#x} in {head}")

if args.odin_segment_align_4k:
    memory = root / "arch/arm64/include/asm/memory.h"
    memory_text = memory.read_text(encoding="utf-8")
    old = "#define SEGMENT_ALIGN\t\tSZ_64K\n"
    new = "#define SEGMENT_ALIGN\t\tSZ_4K\n"
    if memory_text.count(old) != 1:
        raise SystemExit("cannot uniquely locate ARM64 SEGMENT_ALIGN definition")
    memory.write_text(memory_text.replace(old, new, 1), encoding="utf-8", newline="\n")
    print(f"set ARM64 PE segment alignment to 4 KiB in {memory}")

    efi_header = root / "arch/arm64/kernel/efi-header.S"
    efi_text = efi_header.read_text(encoding="utf-8")
    old = "\t.short\tIMAGE_DLLCHARACTERISTICS_NX_COMPAT\t// DllCharacteristics\n"
    new = "\t.short\t0\t\t\t\t// DllCharacteristics (stock Odin/Venus)\n"
    if efi_text.count(old) != 1:
        raise SystemExit("cannot uniquely locate EFI PE DllCharacteristics field")
    efi_header.write_text(efi_text.replace(old, new, 1), encoding="utf-8", newline="\n")
    print(f"cleared EFI PE NX_COMPAT for stock Odin/Venus in {efi_header}")

if args.mask_early_debug:
    head = root / "arch/arm64/kernel/head.S"
    head_text = head.read_text(encoding="utf-8")
    old = """SYM_CODE_START(primary_entry)
\tbl\trecord_mmu_state
"""
    new = """SYM_CODE_START(primary_entry)
\tmsr\tdaifset, #8
\tisb
\tbl\trecord_mmu_state
"""
    if head_text.count(old) != 1:
        raise SystemExit("cannot uniquely locate primary_entry")
    head.write_text(head_text.replace(old, new, 1), encoding="utf-8", newline="\n")
    print(f"masked PSTATE.D at the first primary_entry instructions in {head}")
