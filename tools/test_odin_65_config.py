import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from odin_validate_65_config import REQUIRED_M, REQUIRED_N, REQUIRED_VALUES, REQUIRED_Y


SCRIPT = Path(__file__).with_name("odin_validate_65_config.py")


class Odin65ConfigTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.config = Path(self.temp.name) / ".config"
        self.values = {name: "y" for name in REQUIRED_Y}
        self.values.update(REQUIRED_VALUES)
        self.values.update({name: "n" for name in REQUIRED_N})
        self.values.update({name: "m" for name in REQUIRED_M})

    def run_validator(self):
        lines = [
            f"CONFIG_{name}={value}"
            for name, value in self.values.items()
            if value != "n"
        ]
        lines.extend(
            f"# CONFIG_{name} is not set"
            for name, value in self.values.items()
            if value == "n"
        )
        self.config.write_text("\n".join(lines) + "\n", encoding="utf-8")
        return subprocess.run(
            [sys.executable, str(SCRIPT), str(self.config)],
            check=False,
            capture_output=True,
            text=True,
        )

    def test_accepts_lkm_and_manual_su_config(self):
        result = self.run_validator()
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("SukiSU LKM options are enabled", result.stdout)

    def test_rejects_builtin_ksu(self):
        self.values["KSU"] = "y"
        result = self.run_validator()
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("CONFIG_KSU=y (expected m)", result.stdout)

    def test_rejects_disabled_ksu(self):
        self.values["KSU"] = "n"
        result = self.run_validator()
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("CONFIG_KSU=n (expected m)", result.stdout)

    def test_requires_manual_su(self):
        self.values["KSU_MANUAL_SU"] = "n"
        result = self.run_validator()
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("CONFIG_KSU_MANUAL_SU=n (expected y)", result.stdout)

    def test_requires_full_kallsyms_for_lkm_resolution(self):
        self.values["KALLSYMS_ALL"] = "n"
        result = self.run_validator()
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("CONFIG_KALLSYMS_ALL=n (expected y)", result.stdout)


if __name__ == "__main__":
    unittest.main()
