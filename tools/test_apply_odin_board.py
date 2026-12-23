import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


REPO = Path(__file__).resolve().parents[1]
SCRIPT = REPO / "tools" / "apply_odin_board.py"
PRIMARY_ENTRY = "SYM_CODE_START(primary_entry)\n\tbl\trecord_mmu_state\n"


class ApplyOdinBoardTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name) / "linux"
        (self.root / "arch/arm64/kernel").mkdir(parents=True)
        (self.root / "arch/arm64/include/asm").mkdir(parents=True)
        (self.root / "arch/arm64/boot/dts/qcom").mkdir(parents=True)
        (self.root / "arch/arm64/configs").mkdir(parents=True)
        (self.root / "tools").mkdir()
        (self.root / "Makefile").write_text("VERSION = 6\n", encoding="utf-8")
        (self.root / "arch/arm64/kernel/head.S").write_text(
            "before\n" + PRIMARY_ENTRY + "\tret\n"
            "\t.quad\t0\t\t\t\t// Image load offset from start of RAM, little-endian\n",
            encoding="utf-8",
        )
        (self.root / "arch/arm64/include/asm/memory.h").write_text(
            "#define SEGMENT_ALIGN\t\tSZ_64K\n",
            encoding="utf-8",
        )
        (self.root / "arch/arm64/kernel/efi-header.S").write_text(
            "\t.short\tIMAGE_DLLCHARACTERISTICS_NX_COMPAT\t// DllCharacteristics\n",
            encoding="utf-8",
        )
        (self.root / "arch/arm64/boot/dts/qcom/Makefile").write_text(
            "dtb-$(CONFIG_ARCH_QCOM)\t+= sm8350-xiaomi-odin.dtb\n",
            encoding="utf-8",
        )

    def run_apply(self, *options):
        return subprocess.run(
            [sys.executable, str(SCRIPT), str(self.root), *options],
            check=True,
            capture_output=True,
            text=True,
        )

    def test_default_keeps_entry_and_offset_upstream(self):
        self.run_apply()
        head = (self.root / "arch/arm64/kernel/head.S").read_text()
        self.assertIn(PRIMARY_ENTRY, head)
        self.assertIn("\t.quad\t0\t\t\t\t// Image load offset", head)
        self.assertNotIn("daifset", head)

    def test_debug_mask_is_opt_in_and_precedes_first_call(self):
        self.run_apply("--mask-early-debug")
        head = (self.root / "arch/arm64/kernel/head.S").read_text()
        self.assertEqual(head.count("msr\tdaifset, #8"), 1)
        self.assertLess(head.index("msr\tdaifset, #8"), head.index("bl\trecord_mmu_state"))
        self.assertIn("\t.quad\t0\t\t\t\t// Image load offset", head)

    def test_offset_and_debug_options_compose(self):
        self.run_apply("--odin-text-offset", "0x80000", "--mask-early-debug")
        head = (self.root / "arch/arm64/kernel/head.S").read_text()
        self.assertIn("msr\tdaifset, #8", head)
        self.assertIn("\t.quad\t0x80000\t\t\t\t// Image load offset", head)

    def test_venus_layout_is_opt_in(self):
        self.run_apply("--odin-segment-align-4k")
        memory = (self.root / "arch/arm64/include/asm/memory.h").read_text()
        self.assertIn("#define SEGMENT_ALIGN\t\tSZ_4K", memory)
        efi = (self.root / "arch/arm64/kernel/efi-header.S").read_text()
        self.assertIn("\t.short\t0\t\t\t\t// DllCharacteristics", efi)

    def test_missing_entry_fails_closed(self):
        (self.root / "arch/arm64/kernel/head.S").write_text(
            "no matching entry\n", encoding="utf-8"
        )
        result = subprocess.run(
            [sys.executable, str(SCRIPT), str(self.root), "--mask-early-debug"],
            capture_output=True,
            text=True,
        )
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("cannot uniquely locate primary_entry", result.stderr)


if __name__ == "__main__":
    unittest.main()
