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
