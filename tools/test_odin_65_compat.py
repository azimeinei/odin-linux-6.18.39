import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


REPO = Path(__file__).resolve().parents[1]
SCRIPT = REPO / "tools" / "apply_odin_65_compat.py"
BASE_CLASS_CALLBACK_COUNT = 143


def charger_source_fixture():
    callbacks = "\n".join(
        (
            f"static ssize_t fixture_{index}(struct class *c, "
            "struct class_attribute *attr)\n"
            "{\n"
            "\treturn 0;\n"
            "}"
        )
        for index in range(BASE_CLASS_CALLBACK_COUNT - 2)
    )
    return (
        "#include <linux/debugfs.h>\n"
        "enum xm_property_id {\n"
        "\tXM_PROP_BQ2597X_SLAVE_CONNECTOR,\n"
        "\tXM_PROP_BT_TRANSFER_START,\n"
        "\tXM_PROP_FG1_TFULLQ,\n"
        "\tXM_PROP_FG1_SEAL_STATE,\n"
        "\tXM_PROP_FG1_SEAL_SET,\n"
        "\tXM_PROP_FG1_DF_CHECK,\n"
        "\tXM_PROP_FG1_VOLTAGE_MAX,\n"
        "\tXM_PROP_FG1_Charge_Current_MAX,\n"
        "\tXM_PROP_FG1_Discharge_Current_MAX,\n"
        "\tXM_PROP_FG1_TEMP_MAX,\n"
        "\tXM_PROP_FG1_TEMP_MIN,\n"
        "\tXM_PROP_FG1_TIME_HT,\n"
        "\tXM_PROP_FG1_TIME_OT,\n"
        "\tXM_PROP_FG1_TIME_UT,\n"
        "\tXM_PROP_FG1_TIME_LT,\n"
        "#if defined(CONFIG_BQ_CLOUD_AUTHENTICATION)\n"
        "\tXM_PROP_SERVER_SN,\n"
        "\tXM_PROP_SERVER_RESULT,\n"
        "\tXM_PROP_ADSP_RESULT,\n"
        "#endif\n"
        "\tXM_PROP_SHIPMODE_COUNT_RESET,\n"
        "\tXM_PROP_SPORT_MODE,\n"
        "\tXM_PROP_CELL1_VOLT,\n"
        "\tXM_PROP_CELL2_VOLT,\n"
        "\tXM_PROP_FG_VENDOR_ID,\n"
        "\tXM_PROP_MAX,\n"
        "};\n"
        "struct battery_chg_dev {\n"
        "\tint\t\t\t\tfake_soc;\n"
        "};\n"
        "static int battery_psy_get_prop(void)\n"
        "{\n"
        "\tswitch (prop) {\n"
        "\tcase POWER_SUPPLY_PROP_CHARGE_CONTROL_LIMIT_MAX:\n"
        "\t\tpval->intval = bcdev->num_thermal_levels;\n"
        "\t\tbreak;\n"
        "\tdefault:\n"
        "\t\tbreak;\n"
        "\t}\n"
        "}\n"
        "static void handle_battery_model(void)\n"
        "{\n"
        "\t\t\tbcdev->debug_battery_detected = !strcmp(pst->model,\n"
        "\t\t\t\t\tMODEL_DEBUG_BOARD);\n"
        "\t\t\tbreak;\n"
        "}\n"
        "int StringToHex(char *str, unsigned char *out, unsigned int *outlen)\n"
        "{ return 0; }\n"
        'pr_debug("psy: prop_id:%d size:%d data\\n", prop, sizeof(req_msg));\n'
        'pr_debug("psy: prop_id:%d size:%d\\n", req_msg.property_id, sizeof(req_msg));\n'
        'pr_debug("psy: prop_id:%d size:%d\\n", req_msg.property_id, sizeof(req_msg));\n'
        '\tif (pst->psy)\n'
        '\t\tpr_debug("psy: %s prop_id: %u val: %u\\n", pst->psy->desc->name,\n'
        "\t\t\treq_msg.property_id);\n"
        '\t\tpr_debug("Driver initialization failed: Dropping glink callback message: state %d\\n",\n'
        "\t\t\t bcdev->state);\n"
        'pr_err("batt_thermal temp:%d ,delta:%ld blank_state=%d\\n", temp, delta);\n'
        "static ssize_t slave_authentic_store(const char *buf, size_t count)\n"
        "{\n"
        "\tchar kbuf[2 * BATTERY_DIGEST_LEN + 1] = {};\n"
        "\tstrlcpy(kbuf, buf, 2 * BATTERY_DIGEST_LEN + 1);\n"
        '\tpr_err("buf:%s, count:%d\\n", buf, count);\n'
        "\treturn count;\n"
        "}\n"
        'snprintf(data, sizeof(data), "%08lx", bcdev->ss_auth_data[i]);\n'
        "static int battery_chg_remove(struct platform_device *pdev)\n"
        "{\n"
        "\tint rc;\n"
        "\trc = pmic_glink_unregister_client(bcdev->client);\n"
        "\tif (rc < 0) {\n"
        '\t\tpr_err("Error unregistering from pmic_glink, rc=%d\\n", rc);\n'
        "\t\treturn rc;\n"
        "\t}\n"
        "\treturn 0;\n"
        "}\n"
        "static int chg_suspend(struct device *dev)\n"
        "{\n"
        "\treturn 0;\n"
        "}\n"
        "static int power_supply_read_temp(struct thermal_zone_device *tzd)\n"
        "{\n"
        "\tstruct power_supply *psy;\n"
        "\tstruct battery_chg_dev *bcdev = NULL;\n"
        "\tstruct psy_state *pst = NULL;\n"
        "\tstruct psy_state *batt_pst = NULL;\n"
        "\tint rc = 0, batt_temp;\n"
        "\tstatic int last_temp;\n"
        "\tktime_t time_now;\n"
        "\tstatic ktime_t last_read_time;\n"
        "\ts64 delta;\n"
        "\n"
        "\tWARN_ON(tzd == NULL);\n"
        "\tpsy = tzd->devdata;\n"
        "\tbcdev = power_supply_get_drvdata(psy);\n"
        "\tpst = &bcdev->psy_list[PSY_TYPE_XM];\n"
        "\tbatt_pst = &bcdev->psy_list[PSY_TYPE_BATTERY];\n"
        "}\n"
        "static struct thermal_zone_device_ops psy_tzd_ops = {\n"
        "\t.get_temp = power_supply_read_temp,\n"
        "};\n"
        "#endif\n"
        "static enum power_supply_usb_type usb_psy_supported_types[] = {\n"
        "\tPOWER_SUPPLY_USB_TYPE_UNKNOWN,\n"
        "\tPOWER_SUPPLY_USB_TYPE_SDP,\n"
        "\tPOWER_SUPPLY_USB_TYPE_DCP,\n"
        "\tPOWER_SUPPLY_USB_TYPE_CDP,\n"
        "\tPOWER_SUPPLY_USB_TYPE_ACA,\n"
        "\tPOWER_SUPPLY_USB_TYPE_C,\n"
        "\tPOWER_SUPPLY_USB_TYPE_PD,\n"
        "\tPOWER_SUPPLY_USB_TYPE_PD_DRP,\n"
        "\tPOWER_SUPPLY_USB_TYPE_PD_PPS,\n"
        "\tPOWER_SUPPLY_USB_TYPE_APPLE_BRICK_ID,\n"
        "};\n"
        "\n"
        "struct power_supply_desc usb_psy_desc = {\n"
        "\t.usb_types\t\t= usb_psy_supported_types,\n"
        "\t.num_usb_types\t\t= ARRAY_SIZE(usb_psy_supported_types),\n"
        "};\n"
        "static int battery_chg_init_psy(struct battery_chg_dev *bcdev)\n"
        "{\n"
        "\tstruct power_supply_config psy_cfg = {};\n"
        "\tint rc;\n"
        "\tstruct power_supply *psy;\n"
        "\n"
        "\tpsy_cfg.drv_data = bcdev;\n"
        "\tpsy_cfg.of_node = bcdev->dev->of_node;\n"
        "\tpsy = bcdev->psy_list[PSY_TYPE_BATTERY].psy;\n"
        "#if defined(CONFIG_BQ_FUEL_GAUGE)\n"
        "\tpsy->tzd = thermal_zone_device_register(psy->desc->name,\n"
        "\t\t\t\t\t0, 0, psy, &psy_tzd_ops, NULL, 0, 0);\n"
        "#endif\n"
        "}\n"
        "static ssize_t wireless_boost_en_store(struct class *c,\n"
        "\t\t\t\t\tstruct class_attribute *attr)\n"
        "{ return 0; }\n"
        "static ssize_t bq2597x_slave_connector_show(struct class *c,\n"
        "\t\t\t\t\tstruct class_attribute *attr, char *buf)\n"
        "{ return 0; }\n"
        "static CLASS_ATTR_RO(bq2597x_slave_connector);\n"
        "static struct attribute *battery_class_attrs[] = {\n"
        "\t&class_attr_wireless_input_curr.attr,\n"
        "\t&class_attr_fake_soc.attr,\n"
        "\t&class_attr_wireless_fw_update.attr,\n"
        "\t&class_attr_bq2597x_slave_connector.attr,\n"
        "};\n"
        + callbacks
        + "\n"
    )


class ApplyOdin65CompatTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name) / "linux"
        power = self.root / "drivers/power/supply"
        power.mkdir(parents=True)
        self.source = power / "qti_battery_charger_odin.c"
        self.source.write_text(charger_source_fixture(), encoding="utf-8")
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
        display_notifier = self.root / "techpack/display/msm/mi_disp"
        display_notifier.mkdir(parents=True)
        (display_notifier / "mi_disp_notifier.c").write_text(
            "int mi_disp_register_client(struct notifier_block *nb) { return 0; }\n"
            "int mi_disp_unregister_client(struct notifier_block *nb) { return 0; }\n"
            "int mi_disp_notifier_call_chain(unsigned long val, void *v) { return 0; }\n",
            encoding="utf-8",
        )

    def apply_compat(self, check=True):
        return subprocess.run(
            [sys.executable, str(SCRIPT), str(self.root)],
            check=check,
            capture_output=True,
            text=True,
        )

    def test_wires_and_ports_odin_charger(self):
        self.apply_compat()
        source = self.source.read_text(encoding="utf-8")
        kconfig = (self.root / "drivers/power/supply/Kconfig").read_text()
        makefile = (self.root / "drivers/power/supply/Makefile").read_text()

        self.assertIn("config QTI_BATTERY_CHARGER_ODIN", kconfig)
        self.assertIn("depends on QTI_PMIC_GLINK && EXTCON", kconfig)
        self.assertIn(
            "obj-$(CONFIG_QTI_BATTERY_CHARGER_ODIN) += "
            "qti_battery_charger_odin.o",
            makefile,
        )
        self.assertNotIn("mi_disp_notifier_compat.o", makefile)
        self.assertFalse(
            (self.root / "drivers/power/supply/mi_disp_notifier_compat.c").exists()
        )
        self.assertIn("static int StringToHex(", source)
        self.assertEqual(source.count("size:%zu"), 3)
        self.assertIn("req_msg.property_id, val);", source)
        self.assertIn("atomic_read(&bcdev->state)", source)
        self.assertIn("delta:%lld", source)
        self.assertIn("thermal_zone_device_priv(tzd)", source)
        self.assertIn("thermal_tripless_zone_device_register", source)
        self.assertIn("devm_add_action_or_reset", source)
        self.assertIn("thermal_zone_device_enable(tz)", source)
        self.assertIn("psy_cfg.fwnode = dev_fwnode(bcdev->dev);", source)
        self.assertIn("BIT(POWER_SUPPLY_USB_TYPE_APPLE_BRICK_ID)", source)
        self.assertNotIn("usb_psy_supported_types", source)
        self.assertNotIn("thermal_zone_device_register(", source)
        self.assertNotIn("tzd->devdata", source)
        self.assertNotIn("psy_cfg.of_node", source)
        self.assertEqual(
            source.count("const struct class *c"), BASE_CLASS_CALLBACK_COUNT + 14
        )
        self.assertEqual(
            source.count("const struct class_attribute *attr"),
            BASE_CLASS_CALLBACK_COUNT + 14,
        )
        self.assertNotIn("XM_PROP_BQ2597X_SLAVE_CONNECTOR", source)
        self.assertNotIn("class_attr_bq2597x_slave_connector", source)
        for name in (
            "bq2597x_chip_ok",
            "bq2597x_slave_chip_ok",
            "bq2597x_bus_current",
            "bq2597x_slave_bus_current",
            "bq2597x_bus_delta",
            "bq2597x_bus_voltage",
            "bq2597x_battery_present",
            "bq2597x_slave_battery_present",
            "bq2597x_battery_voltage",
        ):
            self.assertIn(f"static CLASS_ATTR_RO({name});", source)
            self.assertIn(f"&class_attr_{name}.attr,", source)
        self.assertIn("static CLASS_ATTR_RW(cool_mode);", source)
        self.assertIn("&class_attr_cool_mode.attr,", source)
        self.assertIn("static CLASS_ATTR_RW(chg_full_override);", source)
        self.assertIn("&class_attr_chg_full_override.attr,", source)
        self.assertIn("static CLASS_ATTR_RW(chg_full_design_override);", source)
        self.assertIn("&class_attr_chg_full_design_override.attr,", source)
        self.assertIn("strstr(pst->model, \"6100\")", source)
        self.assertIn("strscpy(kbuf, buf, sizeof(kbuf));", source)
        self.assertNotIn("strlcpy(", source)
        self.assertIn('pr_err("buf:%s, count:%zu\\n", buf, count);', source)
        self.assertNotIn("count:%d", source)
        self.assertIn(
            'snprintf(data, sizeof(data), "%08x", bcdev->ss_auth_data[i]);',
            source,
        )
        self.assertNotIn(
            'snprintf(data, sizeof(data), "%08lx", bcdev->ss_auth_data[i]);',
            source,
        )
        remove_start = source.index(
            "static void battery_chg_remove(struct platform_device *pdev)"
        )
        remove_end = source.index("static int chg_suspend", remove_start)
        remove = source[remove_start:remove_end]
        self.assertIn("return;", remove)
        self.assertNotIn("return rc;", remove)
        self.assertNotIn("return 0;", remove)
        self.assertIn("rc=%d", remove)
        for name, prop in (
            ("bq2597x_chip_ok", "XM_PROP_BQ2597X_CHIP_OK"),
            ("bq2597x_slave_chip_ok", "XM_PROP_BQ2597X_SLAVE_CHIP_OK"),
            ("bq2597x_bus_current", "XM_PROP_BQ2597X_BUS_CURRENT"),
            ("bq2597x_slave_bus_current", "XM_PROP_BQ2597X_SLAVE_BUS_CURRENT"),
        ):
            self.assertIn(
                f'return scnprintf(buf, PAGE_SIZE, "%u\\n", pst->prop[{prop}]);',
                source,
            )
            self.assertIn(f"static CLASS_ATTR_RO({name});", source)
        self.assertNotRegex(
            source,
            r'scnprintf\(buf, PAGE_SIZE, "[^"\n]*\n[^"]*"\s*,',
        )
        self.assertLess(
            source.index("XM_PROP_BQ2597X_BATTERY_VOLTAGE"),
            source.index("XM_PROP_BT_TRANSFER_START"),
        )
        self.assertLess(
            source.index("XM_PROP_FG1_TFULLQ"),
            source.index("XM_PROP_SHIPMODE_COUNT_RESET"),
        )
        self.assertLess(
            source.index("XM_PROP_SHIPMODE_COUNT_RESET"),
            source.index("XM_PROP_FG1_SEAL_STATE"),
        )

    def test_is_idempotent(self):
        self.apply_compat()
        first_source = self.source.read_text(encoding="utf-8")
        self.apply_compat()
        self.assertEqual(self.source.read_text(encoding="utf-8"), first_source)

    def test_missing_source_fails_closed(self):
        self.source.unlink()
        result = self.apply_compat(check=False)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("missing expected Odin 6.18.65 source file", result.stderr)

    def test_missing_real_display_notifier_fails_closed(self):
        display_notifier = (
            self.root / "techpack/display/msm/mi_disp/mi_disp_notifier.c"
        )
        before = display_notifier.read_bytes()
        display_notifier.unlink()
        self.addCleanup(lambda: display_notifier.write_bytes(before))
        result = self.apply_compat(check=False)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("missing expected Odin 6.18.65 source file", result.stderr)

    def test_removes_old_generated_notifier_shim(self):
        makefile = self.root / "drivers/power/supply/Makefile"
        makefile.write_text(
            makefile.read_text(encoding="utf-8")
            + "obj-$(CONFIG_QTI_BATTERY_CHARGER_ODIN) += "
            "mi_disp_notifier_compat.o\n",
            encoding="utf-8",
        )
        shim = self.root / "drivers/power/supply/mi_disp_notifier_compat.c"
        shim.write_text(
            "/* Temporary notifier bridge for the Odin charger port. */\n",
            encoding="utf-8",
        )
        self.apply_compat()
        self.assertNotIn("mi_disp_notifier_compat.o", makefile.read_text())
        self.assertFalse(shim.exists())

    def test_missing_makefile_anchor_does_not_partially_edit_sources(self):
        source_before = self.source.read_text(encoding="utf-8")
        kconfig = self.root / "drivers/power/supply/Kconfig"
        kconfig_before = kconfig.read_text()
        (self.root / "drivers/power/supply/Makefile").write_text(
            "obj-y += unrelated.o\n", encoding="utf-8"
        )
        result = self.apply_compat(check=False)
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(self.source.read_text(encoding="utf-8"), source_before)
        self.assertEqual(kconfig.read_text(), kconfig_before)

    def test_unexpected_sysfs_callback_count_fails_closed(self):
        source_before = self.source.read_text(encoding="utf-8")
        self.source.write_text(
            source_before.replace("struct class *c", "const struct class *c", 1),
            encoding="utf-8",
        )
        changed_before = self.source.read_text(encoding="utf-8")
        result = self.apply_compat(check=False)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("unexpected class callback class parameter count", result.stderr)
        self.assertEqual(self.source.read_text(encoding="utf-8"), changed_before)


if __name__ == "__main__":
    unittest.main()
