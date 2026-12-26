"""Wire and port the Odin charger present in the Venus 6.18.65 tree."""
from pathlib import Path
import re
import sys


CLASS_CALLBACK_COUNT = 157


def replace_once(text: str, old: str, new: str, label: str) -> str:
    count = text.count(old)
    if count != 1:
        raise SystemExit(f"cannot uniquely locate {label}: matches={count}")
    return text.replace(old, new, 1)


def replace_once_idempotent(text: str, old: str, new: str, label: str) -> str:
    count = text.count(old)
    if count == 1:
        return text.replace(old, new, 1)
    if count == 0 and new in text:
        return text
    raise SystemExit(f"cannot uniquely locate {label}: matches={count}")


def replace_count(text: str, old: str, new: str, expected: int, label: str) -> str:
    count = text.count(old)
    if count == expected:
        return text.replace(old, new)
    if count == 0:
        return text
    raise SystemExit(f"unexpected {label} count: expected={expected}, matches={count}")


def replace_class_callback_types(text: str) -> str:
    replacements = (
        (
            re.compile(r"(?<!const )struct class \*c"),
            "const struct class *c",
            "class callback class parameter",
        ),
        (
            re.compile(r"(?<!const )struct class_attribute \*attr"),
            "const struct class_attribute *attr",
            "class callback attribute parameter",
        ),
    )

    for pattern, replacement, label in replacements:
        count = len(pattern.findall(text))
        if count == CLASS_CALLBACK_COUNT:
            text = pattern.sub(replacement, text)
            continue
        if count == 0 and text.count(replacement) == CLASS_CALLBACK_COUNT:
            continue
        raise SystemExit(
            f"unexpected {label} count: expected={CLASS_CALLBACK_COUNT}, matches={count}"
        )

    return text


def port_battery_chg_remove(text: str) -> str:
    pattern = re.compile(
        r"static (?P<return_type>int|void) battery_chg_remove"
        r"\(struct platform_device \*pdev\)\n\{(?P<body>.*?)\n\}",
        re.DOTALL,
    )
    matches = list(pattern.finditer(text))
    if len(matches) != 1:
        raise SystemExit(
            f"cannot uniquely locate battery_chg_remove: matches={len(matches)}"
        )

    match = matches[0]
    body = match.group("body")
    if match.group("return_type") == "int":
        body = replace_once(
            body,
            "\t\treturn rc;",
            "\t\treturn;",
            "battery_chg_remove error return",
        )
        body = replace_once(
            body,
            "\n\treturn 0;",
            "",
            "battery_chg_remove success return",
        )
    elif re.search(r"\breturn\s+(?:rc|0)\s*;", body):
        raise SystemExit("void battery_chg_remove still returns a value")

    replacement = (
        "static void battery_chg_remove(struct platform_device *pdev)\n{"
        + body
        + "\n}"
    )
    return text[: match.start()] + replacement + text[match.end() :]


def replace_regex_once_idempotent(
    text: str, pattern: re.Pattern, replacement: str, marker: str, label: str
) -> str:
    count = len(pattern.findall(text))
    if count == 1:
        return pattern.sub(lambda _: replacement, text, count=1)
    if count == 0 and marker in text:
        return text
    raise SystemExit(f"cannot uniquely locate {label}: matches={count}")


def odin_bq_attribute_block() -> str:
    attributes = (
        ("bq2597x_chip_ok", "XM_PROP_BQ2597X_CHIP_OK"),
        ("bq2597x_slave_chip_ok", "XM_PROP_BQ2597X_SLAVE_CHIP_OK"),
        ("bq2597x_bus_current", "XM_PROP_BQ2597X_BUS_CURRENT"),
        ("bq2597x_slave_bus_current", "XM_PROP_BQ2597X_SLAVE_BUS_CURRENT"),
        ("bq2597x_bus_delta", "XM_PROP_BQ2597X_BUS_DELTA"),
        ("bq2597x_bus_voltage", "XM_PROP_BQ2597X_BUS_VOLTAGE"),
        ("bq2597x_battery_present", "XM_PROP_BQ2597X_BATTERY_PRESENT"),
        ("bq2597x_slave_battery_present", "XM_PROP_BQ2597X_SLAVE_BATTERY_PRESENT"),
        ("bq2597x_battery_voltage", "XM_PROP_BQ2597X_BATTERY_VOLTAGE"),
    )
    blocks = []
    for name, prop in attributes:
        blocks.append(
            f"""static ssize_t {name}_show(struct class *c,
\t\t\t\t\tstruct class_attribute *attr, char *buf)
{{
\tstruct battery_chg_dev *bcdev = container_of(c, struct battery_chg_dev,
\t\t\t\t\t\tbattery_class);
\tstruct psy_state *pst = &bcdev->psy_list[PSY_TYPE_XM];
\tint rc;

\trc = read_property_id(bcdev, pst, {prop});
\tif (rc < 0)
\t\treturn rc;

\treturn scnprintf(buf, PAGE_SIZE, "%u\\n", pst->prop[{prop}]);
}}
static CLASS_ATTR_RO({name});
"""
        )

    blocks.append(
        """static ssize_t cool_mode_store(struct class *c,
\t\t\t\t\tstruct class_attribute *attr,
\t\t\t\t\tconst char *buf, size_t count)
{
\tstruct battery_chg_dev *bcdev = container_of(c, struct battery_chg_dev,
\t\t\t\t\t\tbattery_class);
\tint rc;
\tint val;

\tif (kstrtoint(buf, 10, &val))
\t\treturn -EINVAL;

\trc = write_property_id(bcdev, &bcdev->psy_list[PSY_TYPE_XM],
\t\t\t\tXM_PROP_COOL_MODE, val);
\tif (rc < 0)
\t\treturn rc;

\treturn count;
}

static ssize_t cool_mode_show(struct class *c,
\t\t\t\t\tstruct class_attribute *attr, char *buf)
{
\tstruct battery_chg_dev *bcdev = container_of(c, struct battery_chg_dev,
\t\t\t\t\t\tbattery_class);
\tstruct psy_state *pst = &bcdev->psy_list[PSY_TYPE_XM];
\tint rc;

\trc = read_property_id(bcdev, pst, XM_PROP_COOL_MODE);
\tif (rc < 0)
\t\treturn rc;

\treturn scnprintf(buf, PAGE_SIZE, "%u\\n", pst->prop[XM_PROP_COOL_MODE]);
}
static CLASS_ATTR_RW(cool_mode);
"""
    )
    return "\n".join(blocks)


def odin_capacity_override_block() -> str:
    return """static ssize_t chg_full_override_store(struct class *c,
\t\t\t\t\tstruct class_attribute *attr,
\t\t\t\t\tconst char *buf, size_t count)
{
\tstruct battery_chg_dev *bcdev = container_of(c, struct battery_chg_dev,
\t\t\t\t\t\tbattery_class);
\tint val;

\tif (kstrtoint(buf, 0, &val) || val < 0)
\t\treturn -EINVAL;

\tbcdev->chg_full_override = val;
\tif (bcdev->psy_list[PSY_TYPE_BATTERY].psy)
\t\tpower_supply_changed(bcdev->psy_list[PSY_TYPE_BATTERY].psy);

\treturn count;
}

static ssize_t chg_full_override_show(struct class *c,
\t\t\t\t\tstruct class_attribute *attr, char *buf)
{
\tstruct battery_chg_dev *bcdev = container_of(c, struct battery_chg_dev,
\t\t\t\t\t\tbattery_class);

\treturn scnprintf(buf, PAGE_SIZE, "%d\\n", bcdev->chg_full_override);
}
static CLASS_ATTR_RW(chg_full_override);

static ssize_t chg_full_design_override_store(struct class *c,
\t\t\t\t\tstruct class_attribute *attr,
\t\t\t\t\tconst char *buf, size_t count)
{
\tstruct battery_chg_dev *bcdev = container_of(c, struct battery_chg_dev,
\t\t\t\t\t\tbattery_class);
\tint val;

\tif (kstrtoint(buf, 0, &val) || val < 0)
\t\treturn -EINVAL;

\tbcdev->chg_full_design_override = val;
\tif (bcdev->psy_list[PSY_TYPE_BATTERY].psy)
\t\tpower_supply_changed(bcdev->psy_list[PSY_TYPE_BATTERY].psy);

\treturn count;
}

static ssize_t chg_full_design_override_show(struct class *c,
\t\t\t\t\tstruct class_attribute *attr, char *buf)
{
\tstruct battery_chg_dev *bcdev = container_of(c, struct battery_chg_dev,
\t\t\t\t\t\tbattery_class);

\treturn scnprintf(buf, PAGE_SIZE, "%d\\n", bcdev->chg_full_design_override);
}
static CLASS_ATTR_RW(chg_full_design_override);

"""


def port_odin_stock_abi(text: str) -> str:
    if "#include <linux/string.h>" not in text:
        text = replace_once(
            text,
            "#include <linux/debugfs.h>",
            "#include <linux/string.h>\n#include <linux/debugfs.h>",
            "string header insertion point",
        )

    text = replace_once_idempotent(
        text,
        "strlcpy(kbuf, buf, 2 * BATTERY_DIGEST_LEN + 1);",
        "strscpy(kbuf, buf, sizeof(kbuf));",
        "removed strlcpy digest copy",
    )
    text = replace_once_idempotent(
        text,
        "count:%d",
        "count:%zu",
        "size_t count format",
    )
    text = replace_once_idempotent(
        text,
        'snprintf(data, sizeof(data), "%08lx", bcdev->ss_auth_data[i]);',
        'snprintf(data, sizeof(data), "%08x", bcdev->ss_auth_data[i]);',
        "u32 authentication word format",
    )
    text = port_battery_chg_remove(text)

    text = replace_once_idempotent(
        text,
        "\tXM_PROP_BQ2597X_SLAVE_CONNECTOR,",
        """\t/* Preserve the Odin 5.4.298 PMIC GLINK property numbering. */
\tXM_PROP_BQ2597X_CHIP_OK,
\tXM_PROP_BQ2597X_SLAVE_CHIP_OK,
\tXM_PROP_BQ2597X_BUS_CURRENT,
\tXM_PROP_BQ2597X_SLAVE_BUS_CURRENT,
\tXM_PROP_BQ2597X_BUS_DELTA,
\tXM_PROP_BQ2597X_BUS_VOLTAGE,
\tXM_PROP_BQ2597X_BATTERY_PRESENT,
\tXM_PROP_BQ2597X_SLAVE_BATTERY_PRESENT,
\tXM_PROP_BQ2597X_BATTERY_VOLTAGE,
\tXM_PROP_COOL_MODE,""",
        "Odin BQ2597X property order",
    )

    old_fg_tail = """\tXM_PROP_FG1_TFULLQ,
\tXM_PROP_FG1_SEAL_STATE,
\tXM_PROP_FG1_SEAL_SET,
\tXM_PROP_FG1_DF_CHECK,
\tXM_PROP_FG1_VOLTAGE_MAX,
\tXM_PROP_FG1_Charge_Current_MAX,
\tXM_PROP_FG1_Discharge_Current_MAX,
\tXM_PROP_FG1_TEMP_MAX,
\tXM_PROP_FG1_TEMP_MIN,
\tXM_PROP_FG1_TIME_HT,
\tXM_PROP_FG1_TIME_OT,
\tXM_PROP_FG1_TIME_UT,
\tXM_PROP_FG1_TIME_LT,
#if defined(CONFIG_BQ_CLOUD_AUTHENTICATION)
\tXM_PROP_SERVER_SN,
\tXM_PROP_SERVER_RESULT,
\tXM_PROP_ADSP_RESULT,
#endif
\tXM_PROP_SHIPMODE_COUNT_RESET,
\tXM_PROP_SPORT_MODE,
\tXM_PROP_CELL1_VOLT,
\tXM_PROP_CELL2_VOLT,
\tXM_PROP_FG_VENDOR_ID,
\tXM_PROP_MAX,"""
    new_fg_tail = """\tXM_PROP_FG1_TFULLQ,
#if defined(CONFIG_BQ_CLOUD_AUTHENTICATION)
\tXM_PROP_SERVER_SN,
\tXM_PROP_SERVER_RESULT,
\tXM_PROP_ADSP_RESULT,
#endif
\tXM_PROP_SHIPMODE_COUNT_RESET,
\tXM_PROP_SPORT_MODE,
\tXM_PROP_CELL1_VOLT,
\tXM_PROP_CELL2_VOLT,
\tXM_PROP_FG_VENDOR_ID,
\t/* Venus-only FG1 properties stay after the Odin firmware contract. */
\tXM_PROP_FG1_SEAL_STATE,
\tXM_PROP_FG1_SEAL_SET,
\tXM_PROP_FG1_DF_CHECK,
\tXM_PROP_FG1_VOLTAGE_MAX,
\tXM_PROP_FG1_Charge_Current_MAX,
\tXM_PROP_FG1_Discharge_Current_MAX,
\tXM_PROP_FG1_TEMP_MAX,
\tXM_PROP_FG1_TEMP_MIN,
\tXM_PROP_FG1_TIME_HT,
\tXM_PROP_FG1_TIME_OT,
\tXM_PROP_FG1_TIME_UT,
\tXM_PROP_FG1_TIME_LT,
\tXM_PROP_MAX,"""
    text = replace_once_idempotent(
        text, old_fg_tail, new_fg_tail, "Odin legacy property enum tail"
    )

    fields = re.compile(r"(\tint[ \t]+fake_soc;\n)")
    if "int\t\t\t\tchg_full_override;" not in text:
        if len(fields.findall(text)) != 1:
            raise SystemExit("cannot uniquely locate capacity override fields")
        text = fields.sub(
            "\tint\t\t\t\tchg_full_override;\n"
            "\tint\t\t\t\tchg_full_design_override;\n"
            "\\1",
            text,
            count=1,
        )
    elif (
        text.count("int\t\t\t\tchg_full_override;") != 1
        or text.count("int\t\t\t\tchg_full_design_override;") != 1
    ):
        raise SystemExit("duplicate or incomplete capacity override fields")

    text = replace_once_idempotent(
        text,
        """\tcase POWER_SUPPLY_PROP_CHARGE_CONTROL_LIMIT_MAX:
\t\tpval->intval = bcdev->num_thermal_levels;
\t\tbreak;
\tdefault:""",
        """\tcase POWER_SUPPLY_PROP_CHARGE_CONTROL_LIMIT_MAX:
\t\tpval->intval = bcdev->num_thermal_levels;
\t\tbreak;
\tcase POWER_SUPPLY_PROP_CHARGE_FULL:
\t\tpval->intval = bcdev->chg_full_override > 0 ?
\t\t\tbcdev->chg_full_override : pst->prop[prop_id];
\t\tbreak;
\tcase POWER_SUPPLY_PROP_CHARGE_FULL_DESIGN:
\t\tpval->intval = bcdev->chg_full_design_override > 0 ?
\t\t\tbcdev->chg_full_design_override : pst->prop[prop_id];
\t\tbreak;
\tdefault:""",
        "battery full capacity override properties",
    )

    model_case = """\t\t\tbcdev->debug_battery_detected = !strcmp(pst->model,
\t\t\t\t\tMODEL_DEBUG_BOARD);
\t\t\tbreak;"""
    model_case_with_override = """\t\t\tbcdev->debug_battery_detected = !strcmp(pst->model,
\t\t\t\t\tMODEL_DEBUG_BOARD);
\t\t\t/*
\t\t\t * Odin OS4 reports the 6100 mAh pack through the legacy
\t\t\t * charger interface; keep the stock userspace-facing scale.
\t\t\t */
\t\t\tif (strstr(pst->model, "6100") &&
\t\t\t    !bcdev->chg_full_override &&
\t\t\t    !bcdev->chg_full_design_override) {
\t\t\t\tbcdev->chg_full_override = 6100000;
\t\t\t\tbcdev->chg_full_design_override = 6100000;
\t\t\t\tif (bcdev->psy_list[PSY_TYPE_BATTERY].psy)
\t\t\t\t\tpower_supply_changed(
\t\t\t\t\t\tbcdev->psy_list[PSY_TYPE_BATTERY].psy);
\t\t\t}
\t\t\tbreak;"""
    text = replace_once_idempotent(
        text, model_case, model_case_with_override, "battery model capacity override"
    )

    capacity_attrs = odin_capacity_override_block()
    if "static ssize_t chg_full_override_store(" not in text:
        text = replace_once(
            text,
            "static ssize_t wireless_boost_en_store(",
            capacity_attrs + "static ssize_t wireless_boost_en_store(",
            "capacity override insertion point",
        )
    elif (
        text.count("static CLASS_ATTR_RW(chg_full_override);") != 1
        or text.count("static CLASS_ATTR_RW(chg_full_design_override);") != 1
    ):
        raise SystemExit("duplicate or incomplete capacity override attributes")

    bq_pattern = re.compile(
        r"static ssize_t bq2597x_slave_connector_show\(.*?"
        r"static CLASS_ATTR_RO\(bq2597x_slave_connector\);\n",
        re.DOTALL,
    )
    bq_attributes = odin_bq_attribute_block()
    text = replace_regex_once_idempotent(
        text,
        bq_pattern,
        bq_attributes,
        "static CLASS_ATTR_RO(bq2597x_chip_ok);",
        "Odin BQ2597X sysfs attribute block",
    )

    old_capacity_members = (
        "\t&class_attr_wireless_input_curr.attr,\n"
        "\t&class_attr_fake_soc.attr,\n"
        "\t&class_attr_wireless_fw_update.attr,"
    )
    new_capacity_members = (
        "\t&class_attr_wireless_input_curr.attr,\n"
        "\t&class_attr_fake_soc.attr,\n"
        "\t&class_attr_chg_full_override.attr,\n"
        "\t&class_attr_chg_full_design_override.attr,\n"
        "\t&class_attr_wireless_fw_update.attr,"
    )
    text = replace_once_idempotent(
        text,
        old_capacity_members,
        new_capacity_members,
        "capacity override class membership",
    )

    old_bq_member = "\t&class_attr_bq2597x_slave_connector.attr,"
    new_bq_members = """\t&class_attr_bq2597x_chip_ok.attr,
\t&class_attr_bq2597x_slave_chip_ok.attr,
\t&class_attr_bq2597x_bus_current.attr,
\t&class_attr_bq2597x_slave_bus_current.attr,
\t&class_attr_bq2597x_bus_delta.attr,
\t&class_attr_bq2597x_bus_voltage.attr,
\t&class_attr_bq2597x_battery_present.attr,
\t&class_attr_bq2597x_slave_battery_present.attr,
\t&class_attr_bq2597x_battery_voltage.attr,
\t&class_attr_cool_mode.attr,"""
    text = replace_once_idempotent(
        text,
        old_bq_member,
        new_bq_members,
        "Odin BQ2597X class membership",
    )

    required = (
        "XM_PROP_BQ2597X_CHIP_OK",
        "XM_PROP_COOL_MODE",
        "static CLASS_ATTR_RO(bq2597x_chip_ok);",
        "static CLASS_ATTR_RW(cool_mode);",
        "static CLASS_ATTR_RW(chg_full_override);",
        "static CLASS_ATTR_RW(chg_full_design_override);",
        "case POWER_SUPPLY_PROP_CHARGE_FULL:",
        "case POWER_SUPPLY_PROP_CHARGE_FULL_DESIGN:",
        "strstr(pst->model, \"6100\")",
    )
    missing = [marker for marker in required if marker not in text]
    if missing:
        raise SystemExit(f"incomplete Odin stock ABI port: {', '.join(missing)}")
    if "XM_PROP_BQ2597X_SLAVE_CONNECTOR" in text:
        raise SystemExit("Venus-only BQ2597X property remains in Odin ABI")
    if "class_attr_bq2597x_slave_connector" in text:
        raise SystemExit("Venus-only BQ2597X sysfs attribute remains in Odin ABI")

    return text


def port_charger_source(text: str) -> str:
    if "static int StringToHex(" not in text:
        text = replace_once(
            text,
            "int StringToHex(char *str, unsigned char *out, unsigned int *outlen)",
            "static int StringToHex(char *str, unsigned char *out, unsigned int *outlen)",
            "Odin-only StringToHex definition",
        )
    elif text.count("static int StringToHex(") != 1:
        raise SystemExit("unexpected Odin StringToHex definition count")

    text = replace_count(
        text, "size:%d", "size:%zu", 3, "sizeof format specifiers"
    )
    text = replace_once_idempotent(
        text,
        """\tif (pst->psy)
\t\tpr_debug("psy: %s prop_id: %u val: %u\\n", pst->psy->desc->name,
\t\t\treq_msg.property_id);""",
        """\tif (pst->psy)
\t\tpr_debug("psy: %s prop_id: %u val: %u\\n", pst->psy->desc->name,
\t\t\treq_msg.property_id, val);""",
        "charger property value log",
    )
    text = replace_once_idempotent(
        text,
        """\t\tpr_debug("Driver initialization failed: Dropping glink callback message: state %d\\n",
\t\t\t bcdev->state);""",
        """\t\tpr_debug("Driver initialization failed: Dropping glink callback message: state %d\\n",
\t\t\t atomic_read(&bcdev->state));""",
        "atomic state log",
    )
    text = replace_once_idempotent(
        text,
        "delta:%ld blank_state=",
        "delta:%lld blank_state=",
        "thermal delta format",
    )

    old_temp_setup = """\tstruct power_supply *psy;
\tstruct battery_chg_dev *bcdev = NULL;
\tstruct psy_state *pst = NULL;
\tstruct psy_state *batt_pst = NULL;
\tint rc = 0, batt_temp;
\tstatic int last_temp;
\tktime_t time_now;
\tstatic ktime_t last_read_time;
\ts64 delta;

\tWARN_ON(tzd == NULL);
\tpsy = tzd->devdata;
\tbcdev = power_supply_get_drvdata(psy);
\tpst = &bcdev->psy_list[PSY_TYPE_XM];
\tbatt_pst = &bcdev->psy_list[PSY_TYPE_BATTERY];"""
    new_temp_setup = """\tstruct battery_chg_dev *bcdev = thermal_zone_device_priv(tzd);
\tstruct psy_state *pst = &bcdev->psy_list[PSY_TYPE_XM];
\tstruct psy_state *batt_pst = &bcdev->psy_list[PSY_TYPE_BATTERY];
\tint rc = 0, batt_temp;
\tstatic int last_temp;
\tktime_t time_now;
\tstatic ktime_t last_read_time;
\ts64 delta;"""
    text = replace_once_idempotent(
        text, old_temp_setup, new_temp_setup, "Odin thermal callback setup"
    )
    text = replace_once_idempotent(
        text,
        "static struct thermal_zone_device_ops psy_tzd_ops = {",
        "static const struct thermal_zone_device_ops psy_tzd_ops = {",
        "thermal zone operations",
    )
    text = replace_once_idempotent(
        text,
        """static const struct thermal_zone_device_ops psy_tzd_ops = {
\t.get_temp = power_supply_read_temp,
};
#endif""",
        """static const struct thermal_zone_device_ops psy_tzd_ops = {
\t.get_temp = power_supply_read_temp,
};

static void battery_chg_unregister_tz(void *tz)
{
\tthermal_zone_device_unregister(tz);
}
#endif""",
        "managed thermal zone cleanup",
    )

    if "usb_psy_supported_types" in text:
        text = replace_once(
            text,
            """static enum power_supply_usb_type usb_psy_supported_types[] = {
\tPOWER_SUPPLY_USB_TYPE_UNKNOWN,
\tPOWER_SUPPLY_USB_TYPE_SDP,
\tPOWER_SUPPLY_USB_TYPE_DCP,
\tPOWER_SUPPLY_USB_TYPE_CDP,
\tPOWER_SUPPLY_USB_TYPE_ACA,
\tPOWER_SUPPLY_USB_TYPE_C,
\tPOWER_SUPPLY_USB_TYPE_PD,
\tPOWER_SUPPLY_USB_TYPE_PD_DRP,
\tPOWER_SUPPLY_USB_TYPE_PD_PPS,
\tPOWER_SUPPLY_USB_TYPE_APPLE_BRICK_ID,
};

""",
            "",
            "legacy USB type array",
        )
    text = replace_once_idempotent(
        text,
        """\t.usb_types\t\t= usb_psy_supported_types,
\t.num_usb_types\t\t= ARRAY_SIZE(usb_psy_supported_types),""",
        """\t.usb_types\t\t= BIT(POWER_SUPPLY_USB_TYPE_UNKNOWN) |
\t\t\t\t  BIT(POWER_SUPPLY_USB_TYPE_SDP) |
\t\t\t\t  BIT(POWER_SUPPLY_USB_TYPE_DCP) |
\t\t\t\t  BIT(POWER_SUPPLY_USB_TYPE_CDP) |
\t\t\t\t  BIT(POWER_SUPPLY_USB_TYPE_ACA) |
\t\t\t\t  BIT(POWER_SUPPLY_USB_TYPE_C) |
\t\t\t\t  BIT(POWER_SUPPLY_USB_TYPE_PD) |
\t\t\t\t  BIT(POWER_SUPPLY_USB_TYPE_PD_DRP) |
\t\t\t\t  BIT(POWER_SUPPLY_USB_TYPE_PD_PPS) |
\t\t\t\t  BIT(POWER_SUPPLY_USB_TYPE_APPLE_BRICK_ID),""",
        "power supply USB type bitmask",
    ) if ".usb_types\t\t= usb_psy_supported_types," in text else text

    text = replace_once_idempotent(
        text,
        "\tpsy_cfg.of_node = bcdev->dev->of_node;",
        "\tpsy_cfg.fwnode = dev_fwnode(bcdev->dev);",
        "power supply firmware node",
    )
    text = replace_once_idempotent(
        text,
        "\tstruct power_supply *psy;\n\n\tpsy_cfg.drv_data = bcdev;",
        "\tpsy_cfg.drv_data = bcdev;",
        "unused battery power supply local",
    )
    text = replace_once_idempotent(
        text,
        """\tpsy = bcdev->psy_list[PSY_TYPE_BATTERY].psy;
#if defined(CONFIG_BQ_FUEL_GAUGE)
\tpsy->tzd = thermal_zone_device_register(psy->desc->name,
\t\t\t\t\t0, 0, psy, &psy_tzd_ops, NULL, 0, 0);
#endif""",
        """#if defined(CONFIG_BQ_FUEL_GAUGE)
\t{
\t\tstruct thermal_zone_device *tz;

\t\ttz = thermal_tripless_zone_device_register(batt_psy_desc.name, bcdev,
\t\t\t\t\t\t\t   &psy_tzd_ops, NULL);
\t\tif (IS_ERR(tz))
\t\t\treturn PTR_ERR(tz);
\t\trc = devm_add_action_or_reset(bcdev->dev, battery_chg_unregister_tz, tz);
\t\tif (rc)
\t\t\treturn rc;
\t\trc = thermal_zone_device_enable(tz);
\t\tif (rc)
\t\t\treturn rc;
\t}
#endif""",
        "tripless Odin thermal zone registration",
    )

    text = port_odin_stock_abi(text)
    text = replace_class_callback_types(text)

    if re.search(r"(?<!static )int StringToHex\(", text):
        raise SystemExit("Odin StringToHex was not made file-local")
    if "size:%d" in text:
        raise SystemExit("legacy sizeof format remains in Odin charger")
    if text.count("size:%zu") != 3:
        raise SystemExit("unexpected number of converted sizeof format specifiers")
    if """\t\tpr_debug("psy: %s prop_id: %u val: %u\\n", pst->psy->desc->name,
\t\t\treq_msg.property_id);""" in text:
        raise SystemExit("charger property value log still has a missing argument")
    if "bcdev->state);" in text:
        raise SystemExit("atomic state log still passes atomic_t directly")
    if "thermal_zone_device_register(" in text or "tzd->devdata" in text:
        raise SystemExit("legacy thermal API remains in Odin charger")
    if "psy_cfg.of_node" in text:
        raise SystemExit("legacy power-supply OF node field remains in Odin charger")
    if text.count("psy_cfg.fwnode = dev_fwnode(bcdev->dev);") != 1:
        raise SystemExit("power supply firmware node was not converted exactly once")
    if "usb_psy_supported_types" in text:
        raise SystemExit("legacy power-supply USB type array remains in Odin charger")
    if "BIT(POWER_SUPPLY_USB_TYPE_APPLE_BRICK_ID)" not in text:
        raise SystemExit("power supply USB type bitmask is incomplete")
    if text.count("thermal_tripless_zone_device_register(") != 1:
        raise SystemExit("tripless thermal zone registration was not converted exactly once")
    if text.count("thermal_zone_device_enable(tz)") != 1:
        raise SystemExit("Odin thermal zone is not enabled exactly once")
    if re.search(r"(?<!const )struct class \*c", text):
        raise SystemExit("mutable class callback parameter remains in Odin charger")
    if re.search(r"(?<!const )struct class_attribute \*attr", text):
        raise SystemExit("mutable class attribute callback parameter remains in Odin charger")

    return text


def main() -> int:
    if len(sys.argv) != 2:
        raise SystemExit("usage: apply_odin_65_compat.py <linux-source-root>")

    root = Path(sys.argv[1])
    source = root / "drivers/power/supply/qti_battery_charger_odin.c"
    notifier_source = root / "drivers/power/supply/mi_disp_notifier_compat.c"
    display_notifier = root / "techpack/display/msm/mi_disp/mi_disp_notifier.c"
    kconfig = root / "drivers/power/supply/Kconfig"
    makefile = root / "drivers/power/supply/Makefile"
    for path in (source, display_notifier, kconfig, makefile):
        if not path.is_file():
            raise SystemExit(f"missing expected Odin 6.18.65 source file: {path}")

    display_notifier_text = display_notifier.read_text(encoding="utf-8")
    display_symbols = (
        "mi_disp_register_client",
        "mi_disp_unregister_client",
        "mi_disp_notifier_call_chain",
    )
    for symbol in display_symbols:
        if not re.search(rf"\b(?:int|void)\s+{symbol}\s*\(", display_notifier_text):
            raise SystemExit(
                f"missing real display notifier implementation: {symbol}"
            )

    remove_notifier_source = False
    if notifier_source.exists():
        stale_text = notifier_source.read_text(encoding="utf-8")
        if "Temporary notifier bridge for the Odin charger port." not in stale_text:
            raise SystemExit(
                "unexpected mi_disp_notifier_compat.c; refusing to remove it"
            )
        remove_notifier_source = True

    source_text = port_charger_source(source.read_text(encoding="utf-8"))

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
    notifier_object = (
        "obj-$(CONFIG_QTI_BATTERY_CHARGER_ODIN) += mi_disp_notifier_compat.o"
    )
    notifier_lines = [
        line
        for line in updated_makefile.splitlines(keepends=True)
        if line.rstrip("\r\n") == notifier_object
    ]
    if len(notifier_lines) > 1:
        raise SystemExit("duplicate Odin notifier shim Makefile entry")
    if notifier_lines:
        updated_makefile = updated_makefile.replace(notifier_lines[0], "", 1)

    source.write_text(source_text, encoding="utf-8", newline="\n")
    if remove_notifier_source:
        notifier_source.unlink()
    kconfig.write_text(updated_kconfig, encoding="utf-8", newline="\n")
    makefile.write_text(updated_makefile, encoding="utf-8", newline="\n")

    print("wired Odin charger and applied Linux 6.18 API compatibility updates")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
