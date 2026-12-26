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
        (self.root / "arch/arm64/boot/dts/qcom").mkdir(parents=True)
        (self.root / "arch/arm64/configs").mkdir(parents=True)
        (self.root / "tools").mkdir()
        (self.root / "Makefile").write_text("VERSION = 6\n", encoding="utf-8")
        (self.root / "arch/arm64/kernel/head.S").write_text(
            "before\n" + PRIMARY_ENTRY + "\tret\n"
            "\t.quad\t0\t\t\t\t// Image load offset from start of RAM, little-endian\n",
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

    def test_keep_source_config_does_not_replace_it(self):
        config = self.root / "arch/arm64/configs/odin_6.18.39_minimal.config"
        config.write_text("source config\n", encoding="utf-8")
        self.run_apply("--keep-source-config")
        self.assertEqual(config.read_text(encoding="utf-8"), "source config\n")

    def test_debug_mask_is_opt_in_and_precedes_first_call(self):
        self.run_apply("--mask-early-debug")
        head = (self.root / "arch/arm64/kernel/head.S").read_text()
        self.assertEqual(head.count("msr\tdaifset, #8"), 1)
        self.assertLess(head.index("msr\tdaifset, #8"), head.index("bl\trecord_mmu_state"))
        self.assertIn("\t.quad\t0\t\t\t\t// Image load offset", head)

    def test_full_daif_mask_is_opt_in_and_precedes_first_call(self):
        self.run_apply("--mask-early-daif")
        head = (self.root / "arch/arm64/kernel/head.S").read_text()
        self.assertEqual(head.count("msr\tdaifset, #0xf"), 1)
        self.assertLess(head.index("msr\tdaifset, #0xf"), head.index("bl\trecord_mmu_state"))
        self.assertIn("\t.quad\t0\t\t\t\t// Image load offset", head)

    def test_offset_and_debug_options_compose(self):
        self.run_apply("--odin-text-offset", "0x80000", "--mask-early-debug")
        head = (self.root / "arch/arm64/kernel/head.S").read_text()
        self.assertIn("msr\tdaifset, #8", head)
        self.assertIn("\t.quad\t0x80000\t\t\t\t// Image load offset", head)

    def test_daif_mask_modes_are_mutually_exclusive(self):
        result = subprocess.run(
            [
                sys.executable,
                str(SCRIPT),
                str(self.root),
                "--mask-early-debug",
                "--mask-early-daif",
            ],
            capture_output=True,
            text=True,
        )
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("not allowed with argument", result.stderr)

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
