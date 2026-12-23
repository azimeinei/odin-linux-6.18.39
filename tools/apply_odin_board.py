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
    "--mask-early-debug",
    action="store_true",
    help="mask PSTATE.D at primary_entry as an opt-in ABL handoff experiment",
)
parser.add_argument(
    "--stock-code0",
    action="store_true",
    help="use stock Odin's add x13, x18, #0x16 Image code0 instruction",
)
parser.add_argument(
    "--assume-mmu-off",
    action="store_true",
    help="assume the ABL handoff has MMU and D-cache disabled",
)
parser.add_argument(
    "--ramoops-diagnostic",
    action="store_true",
    help="reserve 2 MiB inside Odin's existing bootloader-reserved region for pstore",
)
parser.add_argument(
    "--no-early-bti",
    action="store_true",
    help="omit BTI landing pads from the primary early CPU setup functions",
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
if args.ramoops_diagnostic:
    dts = target.read_text(encoding="utf-8")
    old = """\t\tremoved_mem: memory@d8800000 {
\t\t\t/* Match stock vendor_boot: removed_region@d8800000, 160 MiB. */
\t\t\treg = <0x0 0xd8800000 0x0 0x0a000000>;
\t\t\tno-map;
\t\t};"""
    new = """\t\tramoops@d8800000 {
\t\t\tcompatible = "ramoops";
\t\t\treg = <0x0 0xd8800000 0x0 0x200000>;
\t\t\tno-map;
\t\t\tconsole-size = <0x100000>;
\t\t\trecord-size = <0x40000>;
\t\t\tecc-size = <16>;
\t\t};

\t\t/delete-node/ memory@d8800000;

\t\todin_removed_mem: memory@d8a00000 {
\t\t\t/* Preserve the remainder of stock's 160 MiB reserved span. */
\t\t\treg = <0x0 0xd8a00000 0x0 0x09e00000>;
\t\t\tno-map;
\t\t};"""
    if dts.count(old) != 1 or "ramoops@" in dts:
        raise SystemExit("cannot uniquely split the stock Odin removed-memory region")
    target.write_text(dts.replace(old, new, 1), encoding="utf-8", newline="\n")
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
if args.ramoops_diagnostic:
    print("enabled 2 MiB pstore RAM within the unchanged stock reserved span")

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

if args.stock_code0:
    head = root / "arch/arm64/kernel/head.S"
    head_text = head.read_text(encoding="utf-8")
    old = "\tefi_signature_nop\t\t\t// special NOP to identity as PE/COFF executable\n"
    new = (
        "\t// Odin experiment: match stock 5.4 Image code0 instruction.\n"
        ".L_head:\n"
        "\tadd\tx13, x18, #0x16\n"
    )
    if head_text.count(old) != 1:
        raise SystemExit("cannot uniquely locate EFI Image code0 instruction")
    head.write_text(head_text.replace(old, new, 1), encoding="utf-8", newline="\n")
    print(f"matched stock Image code0 instruction in {head}")

if args.assume_mmu_off:
    head = root / "arch/arm64/kernel/head.S"
    head_text = head.read_text(encoding="utf-8")
    old = "\tbl\trecord_mmu_state\n"
    new = (
        "\t// Odin experiment: LinuxLoader hands off with MMU and D-cache off.\n"
        "\tmov\tx19, xzr\n"
    )
    if head_text.count(old) != 1:
        raise SystemExit("cannot uniquely locate record_mmu_state call")
    head.write_text(head_text.replace(old, new, 1), encoding="utf-8", newline="\n")
    print(f"assumed MMU-off handoff in {head}")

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

if args.no_early_bti:
    head = root / "arch/arm64/kernel/head.S"
    proc = root / "arch/arm64/mm/proc.S"
    head_text = head.read_text(encoding="utf-8")
    proc_text = proc.read_text(encoding="utf-8")
    replacements = (
        ("SYM_FUNC_START(init_kernel_el)", "SYM_CODE_START(init_kernel_el)"),
        ("SYM_FUNC_START_LOCAL(__primary_switch)", "SYM_CODE_START_LOCAL(__primary_switch)"),
    )
    for old, new in replacements:
        if head_text.count(old) != 1:
            raise SystemExit(f"cannot uniquely locate {old}")
        head_text = head_text.replace(old, new, 1)
    old = "SYM_FUNC_START(__cpu_setup)"
    if proc_text.count(old) != 1:
        raise SystemExit("cannot uniquely locate SYM_FUNC_START(__cpu_setup)")
    proc_text = proc_text.replace(old, "SYM_CODE_START(__cpu_setup)", 1)
    head.write_text(head_text, encoding="utf-8", newline="\n")
    proc.write_text(proc_text, encoding="utf-8", newline="\n")
    print("omitted BTI landing pads from init_kernel_el, __primary_switch and __cpu_setup")
