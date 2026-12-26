"""Wire Odin-specific compatibility drivers present in the Venus 6.18.65 tree."""
from pathlib import Path
import sys


def replace_once(text: str, old: str, new: str, label: str) -> str:
    count = text.count(old)
    if count != 1:
        raise SystemExit(f"cannot uniquely locate {label}: matches={count}")
    return text.replace(old, new, 1)


def main() -> int:
    if len(sys.argv) != 2:
        raise SystemExit("usage: apply_odin_65_compat.py <linux-source-root>")

    root = Path(sys.argv[1])
    source = root / "drivers/power/supply/qti_battery_charger_odin.c"
    kconfig = root / "drivers/power/supply/Kconfig"
    makefile = root / "drivers/power/supply/Makefile"
    for path in (source, kconfig, makefile):
        if not path.is_file():
            raise SystemExit(f"missing expected Odin 6.18.65 source file: {path}")

    kconfig_text = kconfig.read_text(encoding="utf-8")
    kconfig_symbol = "config QTI_BATTERY_CHARGER_ODIN"
    if kconfig_symbol not in kconfig_text:
        updated_kconfig = replace_once(
            kconfig_text,
            "endif # ARCH_LAHAINA",
            """if POWER_SUPPLY

config QTI_BATTERY_CHARGER_ODIN
\ttristate "Odin QTI Glink battery charger"
\tdepends on QTI_PMIC_GLINK && EXTCON
\thelp
\t  Enable the Odin-specific QTI battery charger interface used by
\t  the device vendor services.

endif

endif # ARCH_LAHAINA""",
            "ARCH_LAHAINA Kconfig terminator",
        )
    elif kconfig_text.count(kconfig_symbol) != 1:
        raise SystemExit("duplicate QTI_BATTERY_CHARGER_ODIN Kconfig symbol")
    else:
        updated_kconfig = kconfig_text

    makefile_text = makefile.read_text(encoding="utf-8")
    odin_object = "obj-$(CONFIG_QTI_BATTERY_CHARGER_ODIN) += qti_battery_charger_odin.o"
    if odin_object not in makefile_text:
        updated_makefile = replace_once(
            makefile_text,
            "obj-$(CONFIG_QTI_BATTERY_CHARGER_VENUS) += qti_battery_charger_venus.o",
            "obj-$(CONFIG_QTI_BATTERY_CHARGER_VENUS) += qti_battery_charger_venus.o\n"
            + odin_object,
            "Venus charger Makefile entry",
        )
    elif makefile_text.count(odin_object) != 1:
        raise SystemExit("duplicate Odin charger Makefile entry")
    else:
        updated_makefile = makefile_text

    kconfig.write_text(updated_kconfig, encoding="utf-8", newline="\n")
    makefile.write_text(updated_makefile, encoding="utf-8", newline="\n")

    print("wired qti_battery_charger_odin.c behind CONFIG_QTI_BATTERY_CHARGER_ODIN")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
