"""Apply the Round 15 minimal UFS/early-userspace config delta.

This helper is intentionally limited to a config seed copy. It does not run
olddefconfig, build a kernel, touch a device, or modify an existing output.
Run it later in a fresh pinned Linux worktree, then let that tree's Kconfig
resolve dependencies and record the final .config hash separately.
"""

from pathlib import Path
import hashlib
import sys


BASE_SHA256 = "d95c1137b484365cbdd4e0c03a516ef1baadd45464350cc200b9d097963f938f"
DELTA = (
    "CONFIG_DEVTMPFS",
    "CONFIG_ANDROID_BINDERFS",
    "CONFIG_REGULATOR_FIXED_VOLTAGE",
    "CONFIG_REGULATOR_QCOM_RPMH",
    "CONFIG_REGULATOR_REFGEN",
    "CONFIG_INTERCONNECT_QCOM_SM8350",
    "CONFIG_PHY_QCOM_QMP",
)


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def apply(base: Path, output: Path) -> str:
    if not base.is_file():
        raise SystemExit(f"missing base config: {base}")
    if output.exists():
        raise SystemExit(f"refusing overwrite: {output}")
    actual = sha256(base)
    if actual != BASE_SHA256:
        raise SystemExit(f"base config hash mismatch: {actual}")

    lines = base.read_text(encoding="utf-8").splitlines()
    seen = set()
    result = []
    for line in lines:
        key = None
        if line.startswith("CONFIG_") and "=" in line:
            key = line.split("=", 1)[0]
        elif line.startswith("# CONFIG_") and line.endswith(" is not set"):
            key = line[2:].split()[0]
        if key in DELTA:
            if key in seen:
                raise SystemExit(f"duplicate config symbol: {key}")
            seen.add(key)
            result.append(f"{key}=y")
        else:
            result.append(line)

    for key in DELTA:
        if key not in seen:
            result.append(f"{key}=y")

    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text("\n".join(result) + "\n", encoding="utf-8", newline="\n")
    return sha256(output)


if len(sys.argv) != 3:
    raise SystemExit("usage: apply_round15_minimal_ufs_config.py <base.config> <output.config>")

base_path, output_path = map(Path, sys.argv[1:])
result_sha = apply(base_path, output_path)
print(f"base_sha256={BASE_SHA256}")
print(f"output_sha256={result_sha}")
print(f"output_bytes={output_path.stat().st_size}")
for symbol in DELTA:
    print(f"{symbol}=y")
