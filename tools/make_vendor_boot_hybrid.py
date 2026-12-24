"""Replace the first DTB in an Android vendor_boot v3 DTB blob.

The Odin stock image carries several concatenated DTBs.  A mainline DTB must
keep the bootloader's selector-visible slot layout, so this helper replaces
only the first DTB and preserves every later DTB byte-for-byte.  The first
DTB slot is padded by increasing its FDT totalsize; libfdt permits trailing
padding inside a blob, and the following DTB offsets remain unchanged.

This tool does not add an AVB footer.  Run avbtool add_hash_footer on the
fixed-size pre-AVB output after the structural checks pass.
"""

from __future__ import annotations

import argparse
import hashlib
import struct
from pathlib import Path


VENDOR_BOOT_MAGIC = b"VNDRBOOT"
FDT_MAGIC = b"\xd0\x0d\xfe\xed"
VENDOR_BOOT_HEADER_SIZE_OFFSET = 2096
VENDOR_BOOT_DTB_SIZE_OFFSET = 2100
VENDOR_BOOT_PAGE_SIZE_OFFSET = 12
VENDOR_BOOT_RAMDISK_SIZE_OFFSET = 24


def align_up(value: int, alignment: int) -> int:
    return (value + alignment - 1) // alignment * alignment


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stock_vendor_boot", type=Path)
    parser.add_argument("replacement_dtb", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()

    source = args.stock_vendor_boot.read_bytes()
    replacement = args.replacement_dtb.read_bytes()
    if source[:8] != VENDOR_BOOT_MAGIC:
        raise SystemExit("input is not a vendor_boot image")
    if replacement[:4] != FDT_MAGIC:
        raise SystemExit("replacement is not a DTB")

    page_size = struct.unpack_from("<I", source, VENDOR_BOOT_PAGE_SIZE_OFFSET)[0]
    ramdisk_size = struct.unpack_from(
        "<I", source, VENDOR_BOOT_RAMDISK_SIZE_OFFSET
    )[0]
    header_size = struct.unpack_from(
        "<I", source, VENDOR_BOOT_HEADER_SIZE_OFFSET
    )[0]
    dtb_size = struct.unpack_from("<I", source, VENDOR_BOOT_DTB_SIZE_OFFSET)[0]
    if header_size != 2112 or page_size != 4096:
        raise SystemExit(
            f"unsupported vendor_boot layout: header_size={header_size}, "
            f"page_size={page_size}"
        )

    dtb_offset = align_up(page_size + ramdisk_size, page_size)
    blob = source[dtb_offset : dtb_offset + dtb_size]
    if blob[:4] != FDT_MAGIC:
        raise SystemExit("vendor_boot DTB blob does not start with an FDT")
    first_size = struct.unpack_from(">I", blob, 4)[0]
    if first_size < 40 or first_size > len(blob):
        raise SystemExit(f"invalid first DTB size: {first_size}")
    if len(replacement) > first_size:
        raise SystemExit(
            f"replacement DTB ({len(replacement)}) exceeds first slot "
            f"({first_size})"
        )

    # Keep the first slot and every later DTB at the exact stock offsets.
    first = bytearray(first_size)
    first[: len(replacement)] = replacement
    struct.pack_into(">I", first, 4, first_size)
    hybrid_blob = bytes(first) + blob[first_size:]
    if len(hybrid_blob) != dtb_size:
        raise AssertionError("DTB blob size changed")

    output_size = align_up(dtb_offset + dtb_size, page_size)
    candidate = bytearray(source[:output_size])
    candidate[dtb_offset : dtb_offset + dtb_size] = hybrid_blob
    args.output.write_bytes(candidate)

    print(f"output={args.output}")
    print(f"bytes={len(candidate)}")
    print(f"sha256={hashlib.sha256(candidate).hexdigest()}")
    print(f"dtb_offset=0x{dtb_offset:x}")
    print(f"dtb_size={dtb_size}")
    print(f"first_slot_size={first_size}")
    print(f"replacement_size={len(replacement)}")
    print(f"stock_tail_sha256={hashlib.sha256(blob[first_size:]).hexdigest()}")


if __name__ == "__main__":
    main()
