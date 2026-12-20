"""Copy the Odin mainline DTB port into an extracted Linux v6.18.39 source tree."""
from pathlib import Path
import sys
repo = Path(__file__).resolve().parents[1]
if len(sys.argv) != 2:
    raise SystemExit("usage: apply_odin_board.py <linux-source-root>")
root = Path(sys.argv[1]).resolve()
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
    mk.write_text(text, encoding="utf-8")
print(f"installed {target}, {config_dst}, and Odin config/audit helpers")

# Odin early-boot experiment: defer the CPACR/MDSCR writes in __cpu_setup().
# Stock 5.4 performs these writes later in its per-CPU path; removing them from
# the first MMU-on preparation sequence lets us distinguish a system-register
# trap from the surrounding TLB/cache setup without copying vendor code.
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
proc.write_text(proc_text.replace(old, new, 1), encoding="utf-8")
print(f"patched {proc} to defer early CPACR_EL1/MDSCR_EL1 writes")
