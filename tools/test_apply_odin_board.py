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
            "before\n"
            "\tefi_signature_nop\t\t\t// special NOP to identity as PE/COFF executable\n"
            + PRIMARY_ENTRY
            + "\tret\n"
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
        dts = (self.root / "arch/arm64/boot/dts/qcom/sm8350-xiaomi-odin.dts").read_text()
        self.assertIn(PRIMARY_ENTRY, head)
        self.assertIn("\t.quad\t0\t\t\t\t// Image load offset", head)
        self.assertNotIn("daifset", head)
        self.assertNotIn("ramoops@", dts)
        self.assertIn("reg = <0x0 0xd8800000 0x0 0x0a000000>;", dts)

    def test_ramoops_diagnostic_splits_stock_reserved_region(self):
        self.run_apply("--ramoops-diagnostic")
        dts = (self.root / "arch/arm64/boot/dts/qcom/sm8350-xiaomi-odin.dts").read_text()
        self.assertIn('ramoops@d8800000 {\n\t\t\tcompatible = "ramoops";', dts)
        self.assertIn("reg = <0x0 0xd8800000 0x0 0x200000>;", dts)
        self.assertIn("console-size = <0x100000>;", dts)
        self.assertIn("record-size = <0x40000>;", dts)
        self.assertIn("\t\t\tno-map;", dts)
        self.assertIn("/delete-node/ memory@d8800000;", dts)
        self.assertIn("odin_removed_mem: memory@d8a00000", dts)
        self.assertIn("reg = <0x0 0xd8a00000 0x0 0x09e00000>;", dts)
        self.assertNotIn("reg = <0x0 0xd8800000 0x0 0x0a000000>;", dts)
        result = subprocess.run(
            [
                sys.executable,
                str(REPO / "tools" / "odin_audit_dts_port.py"),
                "--dts",
                str(self.root / "arch/arm64/boot/dts/qcom/sm8350-xiaomi-odin.dts"),
                "--reserved-memory-only",
            ],
            capture_output=True,
            text=True,
        )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_ramoops_audit_validates_reserved_capacity(self):
        audit = REPO / "tools" / "odin_audit_dts_port.py"
        with tempfile.TemporaryDirectory() as temp_dir:
            dts = Path(temp_dir) / "odin.dts"
            dts.write_text(
                """/ {
                    reserved-memory {
                        /delete-node/ memory@d8800000;
                        odin_removed_mem: memory@d8a00000 {
                            reg = <0x0 0xd8a00000 0x0 0x09e00000>;
                            no-map;
                        };
                        ramoops@d8800000 {
                            compatible = "ramoops";
                            reg = <0x0 0xd8800000 0x0 0x200000>;
                            no-map;
                            console-size = <0x100000>;
                            record-size = <0x40000>;
                            ecc-size = <16>;
                        };
                    };
                };
                """,
                encoding="utf-8",
            )
            args = [
                sys.executable,
                str(audit),
                "--dts",
                str(dts),
                "--reserved-memory-only",
            ]
            result = subprocess.run(args, capture_output=True, text=True)
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            valid_dts = dts.read_text(encoding="utf-8")

            dts.write_text(
                valid_dts.replace(
                    "                        /delete-node/ memory@d8800000;\n", ""
                ),
                encoding="utf-8",
            )
            result = subprocess.run(args, capture_output=True, text=True)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("must delete the inherited", result.stdout)

            dts.write_text(
                valid_dts.replace(
                    "record-size = <0x40000>;", "record-size = <0x200000>;"
                ),
                encoding="utf-8",
            )
            result = subprocess.run(args, capture_output=True, text=True)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("record-size", result.stdout)

            dts.write_text(
                valid_dts.replace(
                    "console-size = <0x100000>;",
                    "console-size = <0x200000>;\n                            pmsg-size = <0x200000>;",
                ),
                encoding="utf-8",
            )
            result = subprocess.run(args, capture_output=True, text=True)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("buffers require", result.stdout)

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

    def test_stock_code0_is_opt_in(self):
        self.run_apply("--stock-code0")
        head = (self.root / "arch/arm64/kernel/head.S").read_text()
        self.assertIn(".L_head:\n\tadd\tx13, x18, #0x16", head)
        self.assertIn("\tadd\tx13, x18, #0x16", head)
        self.assertNotIn("efi_signature_nop", head)

    def test_assume_mmu_off_replaces_state_probe(self):
        self.run_apply("--assume-mmu-off")
        head = (self.root / "arch/arm64/kernel/head.S").read_text()
        self.assertIn("\tmov\tx19, xzr", head)
        self.assertNotIn("\tbl\trecord_mmu_state", head)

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
