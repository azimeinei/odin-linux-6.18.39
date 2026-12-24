"""Validate the built-in 6.18 options needed by the Android first stage.

This is deliberately narrower than a full Android/GKI defconfig. It checks
only facilities that the stock ramdisk needs before it can mount logical,
encrypted and verified filesystems and bring up FunctionFS/ADB.
"""
from pathlib import Path
import sys


REQUIRED_Y = (
    "ANDROID_BINDER_IPC",
    "ANDROID_BINDERFS",
    "BLK_DEV_DM",
    "BLK_INLINE_ENCRYPTION",
    "BLK_INLINE_ENCRYPTION_FALLBACK",
    "DEVTMPFS",
    "DEVTMPFS_MOUNT",
    "DM_CRYPT",
    "DM_INIT",
    "DM_UEVENT",
    "DM_VERITY",
    "DM_VERITY_FEC",
    "EXT4_FS",
    "EROFS_FS",
    "F2FS_FS",
    "FS_ENCRYPTION",
    "FS_ENCRYPTION_ALGS",
    "FS_ENCRYPTION_INLINE_CRYPT",
    "FS_VERITY",
    "OVERLAY_FS",
    "SCSI_UFSHCD",
    "SCSI_UFSHCD_PLATFORM",
    "SCSI_UFS_QCOM",
    "SECURITY_NETWORK",
    "SECURITY_PATH",
    "SECURITY_SELINUX",
    "USB_CONFIGFS",
    "USB_CONFIGFS_F_FS",
    "USB_DWC3",
    "USB_DWC3_DUAL_ROLE",
    "USB_DWC3_QCOM",
    "USB_F_FS",
    "USB_GADGET",
    "USB_ROLE_SWITCH",
)


def read_config(path: Path) -> dict[str, str]:
    values: dict[str, str] = {}
    for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
        if line.startswith("CONFIG_") and "=" in line:
            key, value = line.split("=", 1)
            values[key[7:]] = value
        elif line.startswith("# CONFIG_") and line.endswith(" is not set"):
            values[line[9:-11]] = "n"
    return values


def main() -> int:
    if len(sys.argv) != 2:
        raise SystemExit("usage: odin_validate_android_config.py <.config>")
    path = Path(sys.argv[1])
    if not path.is_file():
        raise SystemExit(f"missing config: {path}")
    values = read_config(path)
    bad = [name for name in REQUIRED_Y if values.get(name) != "y"]
    print(f"checked {len(REQUIRED_Y)} Android boot options in {path}")
    if bad:
        for name in bad:
            print(f"MISSING_OR_NOT_BUILT_IN CONFIG_{name}={values.get(name, '<absent>')}")
        return 1
    print("Android first-stage storage, SELinux, binder and FunctionFS options are built in")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
