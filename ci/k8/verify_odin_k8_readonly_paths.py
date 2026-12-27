"""Fail-closed source-pattern audit for the pinned Odin K8 FTS snapshot.

This checker is intentionally explicit and version-sensitive. Passing it is a
static guard regression result, not proof that undocumented silicon behavior or
other kernel code cannot write the controller's NVM.
"""
from __future__ import annotations

import argparse
import re
import shutil
import tempfile
from pathlib import Path

OPTION = "CONFIG_TOUCHSCREEN_ST_FTS_V521_SPI_K8_READONLY"
FTS_REL = Path("drivers/input/touchscreen/fts_spi")
FILES = {
    "fts": Path("fts.c"),
    "proc": Path("fts_proc.c"),
    "core": Path("fts_lib/ftsCore.c"),
    "flash": Path("fts_lib/ftsFlash.c"),
    "hardware": Path("fts_lib/ftsHardware.h"),
    "kconfig": Path("Kconfig"),
}


def function_body(text: str, name: str) -> str:
    """Return a function body using balanced braces while ignoring comments/strings."""
    match = re.search(r"\b" + re.escape(name) + r"\s*\([^;]*?\)\s*\{", text, re.S)
    if not match:
        raise ValueError(f"function missing: {name}")
    start = text.find("{", match.start())
    depth = 0
    state = "code"
    i = start
    while i < len(text):
        ch = text[i]
        nxt = text[i + 1] if i + 1 < len(text) else ""
        if state == "code":
            if ch == "/" and nxt == "*":
                state = "comment"; i += 2; continue
            if ch == "/" and nxt == "/":
                state = "line"; i += 2; continue
            if ch == '"':
                state = "string"
            elif ch == "'":
                state = "char"
            elif ch == "{":
                depth += 1
            elif ch == "}":
                depth -= 1
                if depth == 0:
                    return text[start + 1:i]
        elif state == "comment" and ch == "*" and nxt == "/":
            state = "code"; i += 2; continue
        elif state == "line" and ch == "\n":
            state = "code"
        elif state in ("string", "char"):
            if ch == "\\":
                i += 2; continue
            if (state == "string" and ch == '"') or (state == "char" and ch == "'"):
                state = "code"
        i += 1
    raise ValueError(f"unterminated function: {name}")


def guard_occurrences(body: str) -> list[re.Match[str]]:
    return list(re.finditer(r"IS_ENABLED\(" + re.escape(OPTION) + r"\)", body))


def has_early_guard(body: str, expected_error: str) -> bool:
    guards = guard_occurrences(body)
    if len(guards) != 1:
        return False
    guard = guards[0]
    tail = body[guard.end():]
    ret = re.search(
        r"return\s+(?:-EOPNOTSUPP|ERROR_OP_NOT_ALLOW|ERROR_FLASH_[A-Z_]+(?:\s*\|\s*ERROR_OP_NOT_ALLOW)?)\s*;",
        tail,
    )
    if not ret or expected_error not in ret.group(0):
        return False
    prefix = body[:guard.start()]
    # The fail-closed check must precede allocations and all FTS write APIs.
    side_effect = re.search(
        r"\b(?:fts_write\w*|writeSysCmd|writeLockDownInfo|flash\w*|fillFlash|start_flash_dma|kmalloc|kzalloc)\s*\(",
        prefix,
    )
    return side_effect is None


def parse_kconfig_block(text: str, name: str) -> str | None:
    lines = text.splitlines()
    starts = [i for i, line in enumerate(lines) if line.strip() == f"config {name}"]
    if len(starts) != 1:
        return None
    start = starts[0] + 1
    end = next((i for i in range(start, len(lines)) if lines[i].startswith("config ")), len(lines))
    return "\n".join(lines[start:end])


def load_sources(root: Path) -> dict[str, str]:
    base = root / FTS_REL
    return {key: (base / rel).read_text(encoding="utf-8", errors="strict") for key, rel in FILES.items()}


def all_fts_sources(root: Path) -> dict[Path, str]:
    base = root / FTS_REL
    return {path.relative_to(base): path.read_text(encoding="utf-8", errors="strict")
            for path in base.rglob("*") if path.is_file() and path.suffix in (".c", ".h")}


def check(root: Path, verbose: bool = True) -> list[str]:
    src = load_sources(root)
    fts, proc, core, flash, hardware, kconfig = (src[k] for k in ("fts", "proc", "core", "flash", "hardware", "kconfig"))
    checks: list[tuple[str, bool]] = []
    name = OPTION.removeprefix("CONFIG_")
    block = parse_kconfig_block(kconfig, name)
    checks.append(("Kconfig option declared exactly once", block is not None))
    checks.append(("K8 option excludes K2 variant", bool(block and re.search(
        r"^\s*depends on TOUCHSCREEN_ST_FTS_V521_SPI\s*&&\s*!TOUCHSCREEN_ST_FTS_V521_SPI_K2\s*$", block, re.M))))
    checks.append(("SALIXP hardware map is 36:40", bool(
        re.search(r"#ifndef CONFIG_TOUCHSCREEN_ST_FTS_V521_SPI_K2[\s\S]{0,500}#define SALIXP", hardware)
        and re.search(r"#elif defined\(SALIXP\)[\s\S]{0,180}DCHIP_ID_0\s+0x36[\s\S]{0,180}DCHIP_ID_1\s+0x40", hardware)
    )))

    # One explicit check per supported FTS NVM/programming sink or exposed
    # arbitrary-command entry point in the pinned source inventory.
    entries = [
        ("sysfs firmware update", fts, "fts_fwupdate_store", "-EOPNOTSUPP"),
        ("THP raw firmware switch", fts, "fts_enable_touch_raw", "-EOPNOTSUPP"),
        ("sysfs lockdown update", fts, "fts_lockdown_store", "-EOPNOTSUPP"),
        ("sysfs hover calibration/save", fts, "fts_hover_auto_tune", "-EOPNOTSUPP"),
        ("sysfs production-test dispatcher", fts, "stm_fts_cmd_show", "-EOPNOTSUPP"),
        ("proc selftest/calibration entry", fts, "fts_selftest_write", "-EOPNOTSUPP"),
        ("proc debug state-write entry", fts, "tpdbg_write", "-EOPNOTSUPP"),
        ("proc arbitrary command entry", proc, "fts_driver_test_write", "-EOPNOTSUPP"),
        ("SAVE_FLASH system command", core, "writeSysCmd", "ERROR_OP_NOT_ALLOW"),
        ("lockdown low-level writer", core, "writeLockDownInfo", "ERROR_OP_NOT_ALLOW"),
        ("firmware flash procedure", flash, "flashProcedure", "ERROR_OP_NOT_ALLOW"),
        ("firmware flash burn", flash, "flash_burn", "ERROR_FLASH_BURN_FAILED"),
        ("flash staging fillFlash", flash, "fillFlash", "ERROR_FLASH_BURN_FAILED"),
        ("flash DMA start", flash, "start_flash_dma", "ERROR_FLASH_BURN_FAILED"),
        ("flash UVLO/autopowerdown programming", flash, "flash_enable_uvlo_autopowerdown", "ERROR_FLASH_BURN_FAILED"),
        ("flash unlock", flash, "flash_unlock", "ERROR_FLASH_BURN_FAILED"),
        ("flash erase unlock", flash, "flash_erase_unlock", "ERROR_FLASH_BURN_FAILED"),
        ("full flash erase", flash, "flash_full_erase", "ERROR_FLASH_BURN_FAILED"),
        ("page flash erase", flash, "flash_erase_page_by_page", "ERROR_FLASH_BURN_FAILED"),
    ]
    labels = [entry[0] for entry in entries]
    checks.append(("sink inventory has unique labels", len(labels) == len(set(labels))))
    for label, text, fn, err in entries:
        try:
            checks.append((label, has_early_guard(function_body(text, fn), err)))
        except ValueError:
            checks.append((label, False))

    try:
        auto = function_body(fts, "fts_fw_update")
        checks.append(("automatic/deferred update returns through read-only verifier", bool(
            len(guard_occurrences(auto)) == 1
            and re.search(r"return\s+fts_fw_verify_existing\s*\(info,\s*fw_name\s*\)\s*;", auto)
        )))
    except ValueError:
        checks.append(("automatic/deferred update returns through read-only verifier", False))

    write_cmds = (
        "case CMD_WRITE:", "case CMD_WRITE_BYTE:",
        "case CMD_WRITETHENWRITEREAD:", "case CMD_WRITETHENWRITEREAD_BYTE:",
        "case CMD_WRITEU8UX:", "case CMD_WRITEU8UX_BYTE:",
        "case CMD_WRITEU8UXTHENWRITEU8UX:", "case CMD_WRITEU8UXTHENWRITEU8UX_BYTE:",
        "case CMD_WRITEU8UXTHENWRITEREADU8UX:",
        "case CMD_WRITEU8UXTHENWRITEREADU8UX_BYTE:", "case CMD_FWWRITE:",
    )
    checks.append(("all known proc write opcodes remain behind blocked dispatcher", all(op in proc for op in write_cmds)))
    checks.append(("SAVE_FLASH condition is explicit", "sys_cmd == SYS_CMD_SAVE_FLASH" in function_body(core, "writeSysCmd")))
    all_sources = all_fts_sources(root)
    direct_xfers = [str(path) for path, text in all_sources.items()
                    if path != Path("fts_lib/ftsIO.c") and re.search(r"\b(?:spi_sync|i2c_transfer)\s*\(", text)]
    io = all_sources.get(Path("fts_lib/ftsIO.c"), "")
    checks.append(("no direct SPI/I2C transfers outside ftsIO", not direct_xfers))
    checks.append(("ftsIO is the only transport and has expected write helpers", all(
        token in io for token in ("int fts_write(", "int fts_writeFwCmd(", "spi_sync(", "i2c_transfer("))))

    failures = [label for label, ok in checks if not ok]
    if verbose:
        for label, ok in checks:
            print(("PASS" if ok else "FAIL") + ": " + label)
        print(f"summary: {len(checks) - len(failures)}/{len(checks)} checks passed")
    return failures


def remove_one_guard(text: str, function: str) -> str:
    """Remove only the K8 clause/statement in a named function for mutation tests."""
    body = function_body(text, function)
    if function == "fts_fw_update":
        changed, count = re.subn(r"\s*\|\|\s*IS_ENABLED\(" + re.escape(OPTION) + r"\)", "", body, count=1)
        if count != 1:
            raise ValueError("K8 clause not found in fts_fw_update")
    else:
        occ = guard_occurrences(body)
        if len(occ) != 1:
            raise ValueError(f"expected one K8 guard in {function}, found {len(occ)}")
        guard = occ[0]
        ifpos = body.rfind("if", 0, guard.start())
        brace = body.find("{", guard.end())
        semicolon = body.find(";", guard.end())
        if brace >= 0 and (semicolon < 0 or brace < semicolon):
            depth = 0
            end = brace
            for end in range(brace, len(body)):
                if body[end] == "{": depth += 1
                elif body[end] == "}":
                    depth -= 1
                    if depth == 0:
                        end += 1
                        break
        else:
            end = semicolon + 1
        line_start = body.rfind("\n", 0, ifpos) + 1
        changed = body[:line_start] + body[end:]
    match = re.search(r"\b" + re.escape(function) + r"\s*\([^;]*?\)\s*\{", text, re.S)
    if not match:
        raise ValueError(f"function signature missing: {function}")
    start = text.find("{", match.start())
    depth = 0
    for end in range(start, len(text)):
        if text[end] == "{": depth += 1
        elif text[end] == "}":
            depth -= 1
            if depth == 0:
                return text[:start + 1] + changed + text[end:]
    raise ValueError(f"function close brace missing: {function}")


def self_test(root: Path) -> None:
    mutations = [
        ("fts.c", "fts_fwupdate_store", "sysfs firmware update"),
        ("fts.c", "fts_enable_touch_raw", "THP raw firmware switch"),
        ("fts.c", "fts_lockdown_store", "sysfs lockdown update"),
        ("fts.c", "fts_hover_auto_tune", "sysfs hover calibration/save"),
        ("fts.c", "stm_fts_cmd_show", "sysfs production-test dispatcher"),
        ("fts.c", "fts_selftest_write", "proc selftest/calibration entry"),
        ("fts.c", "tpdbg_write", "proc debug state-write entry"),
        ("fts_proc.c", "fts_driver_test_write", "proc arbitrary command entry"),
        ("fts_lib/ftsCore.c", "writeSysCmd", "SAVE_FLASH system command"),
        ("fts_lib/ftsCore.c", "writeLockDownInfo", "lockdown low-level writer"),
        ("fts_lib/ftsFlash.c", "flashProcedure", "firmware flash procedure"),
        ("fts_lib/ftsFlash.c", "flash_burn", "firmware flash burn"),
        ("fts_lib/ftsFlash.c", "fillFlash", "flash staging fillFlash"),
        ("fts_lib/ftsFlash.c", "start_flash_dma", "flash DMA start"),
        ("fts_lib/ftsFlash.c", "flash_enable_uvlo_autopowerdown", "flash UVLO/autopowerdown programming"),
        ("fts_lib/ftsFlash.c", "flash_unlock", "flash unlock"),
        ("fts_lib/ftsFlash.c", "flash_erase_unlock", "flash erase unlock"),
        ("fts_lib/ftsFlash.c", "flash_full_erase", "full flash erase"),
        ("fts_lib/ftsFlash.c", "flash_erase_page_by_page", "page flash erase"),
        ("fts.c", "fts_fw_update", "automatic/deferred update returns through read-only verifier"),
    ]
    with tempfile.TemporaryDirectory(prefix="fts-k8-guard-negative-") as temp:
        for index, (rel, function, expected_label) in enumerate(mutations):
            copy_root = Path(temp) / str(index)
            copy_fts = copy_root / FTS_REL
            copy_fts.parent.mkdir(parents=True, exist_ok=True)
            shutil.copytree(root / FTS_REL, copy_fts, symlinks=True)
            path = copy_fts / rel
            text = path.read_text(encoding="utf-8")
            path.write_text(remove_one_guard(text, function), encoding="utf-8")
            failures = check(copy_root, verbose=False)
            if expected_label not in failures:
                raise SystemExit(f"negative test FAILED: removed guard not detected: {expected_label}")
            print("PASS: negative guard-removal detected: " + expected_label)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("kernel_source_root", type=Path, help="source root containing drivers/input/touchscreen/fts_spi")
    parser.add_argument("--self-test", action="store_true", help="run disposable negative guard-removal tests")
    args = parser.parse_args()
    failures = check(args.kernel_source_root)
    if failures:
        raise SystemExit("missing/unsafe K8 read-only guards: " + ", ".join(failures))
    if args.self_test:
        self_test(args.kernel_source_root)
    print("PASS: static FTS guard audit complete; not a hardware or build proof")


if __name__ == "__main__":
    main()
