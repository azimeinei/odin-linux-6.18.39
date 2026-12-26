import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


REPO = Path(__file__).resolve().parents[1]
SCRIPT = REPO / "tools" / "apply_odin_65_compat.py"


class ApplyOdin65CompatTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name) / "linux"
        power = self.root / "drivers/power/supply"
        power.mkdir(parents=True)
        (power / "qti_battery_charger_odin.c").write_text(
            "/* pinned Odin driver */\n", encoding="utf-8"
        )
        (power / "Kconfig").write_text(
            "if ARCH_LAHAINA\n"
            "if POWER_SUPPLY\n"
            "config QTI_BATTERY_CHARGER_VENUS\n"
            "\ttristate \"Venus charger\"\n"
            "endif\n"
            "endif # ARCH_LAHAINA\n",
            encoding="utf-8",
        )
        (power / "Makefile").write_text(
            "ifeq ($(CONFIG_ARCH_LAHAINA),y)\n"
            "obj-$(CONFIG_QTI_BATTERY_CHARGER_VENUS) += "
            "qti_battery_charger_venus.o\n"
            "endif\n",
            encoding="utf-8",
        )

    def apply_compat(self, check=True):
        return subprocess.run(
            [sys.executable, str(SCRIPT), str(self.root)],
            check=check,
            capture_output=True,
            text=True,
        )

    def test_adds_odin_symbol_and_object(self):
        self.apply_compat()
        kconfig = (self.root / "drivers/power/supply/Kconfig").read_text()
        makefile = (self.root / "drivers/power/supply/Makefile").read_text()
        self.assertIn("config QTI_BATTERY_CHARGER_ODIN", kconfig)
        self.assertIn("depends on QTI_PMIC_GLINK && EXTCON", kconfig)
        self.assertIn(
            "obj-$(CONFIG_QTI_BATTERY_CHARGER_ODIN) += "
            "qti_battery_charger_odin.o",
            makefile,
        )

    def test_is_idempotent(self):
        self.apply_compat()
        self.apply_compat()
        kconfig = (self.root / "drivers/power/supply/Kconfig").read_text()
        makefile = (self.root / "drivers/power/supply/Makefile").read_text()
        self.assertEqual(kconfig.count("config QTI_BATTERY_CHARGER_ODIN"), 1)
        self.assertEqual(makefile.count("qti_battery_charger_odin.o"), 1)

    def test_missing_source_fails_closed(self):
        (self.root / "drivers/power/supply/qti_battery_charger_odin.c").unlink()
        result = self.apply_compat(check=False)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("missing expected Odin 6.18.65 source file", result.stderr)

    def test_missing_makefile_anchor_does_not_partially_edit_kconfig(self):
        kconfig = self.root / "drivers/power/supply/Kconfig"
        before = kconfig.read_text()
        (self.root / "drivers/power/supply/Makefile").write_text(
            "obj-y += unrelated.o\n", encoding="utf-8"
        )
        result = self.apply_compat(check=False)
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(kconfig.read_text(), before)


if __name__ == "__main__":
    unittest.main()
