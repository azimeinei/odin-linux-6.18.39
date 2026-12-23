"""Replace only the DTB in a verified vendor_boot v3 image.

The output is a local pre-AVB image. It preserves the vendor ramdisk and all
bytes outside the v3 DTB payload, and refuses to overwrite an existing file.
"""
from __future__ import annotations

import argparse
import hashlib
import struct
from pathlib import Path


PAGE_SIZE = 4096
VENDOR_BOOT_PARTITION_SIZE = 100_663_296
VENDOR_BOOT_ORIGINAL_IMAGE_SIZE = 6_103_040
EXPECTED_STOCK_SHA256 = (
    "70704d5116bcfb77acf4becfbc6f203de127314d3414b15e181cbf588b2aad69"
)


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def align_page(value: int) -> int:
    return (value + PAGE_SIZE - 1) // PAGE_SIZE * PAGE_SIZE


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--stock-vendor-boot", type=Path, required=True)
    parser.add_argument("--dtb", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--marker", default="")
    args = parser.parse_args()

    if args.output.exists():
        raise SystemExit(f"refusing to overwrite existing output: {args.output}")
    stock = args.stock_vendor_boot.read_bytes()
    dtb = args.dtb.read_bytes()
    if sha256(stock) != EXPECTED_STOCK_SHA256:
        raise SystemExit("stock vendor_boot hash mismatch")
    if len(stock) != VENDOR_BOOT_PARTITION_SIZE or stock[:8] != b"VNDRBOOT":
        raise SystemExit("stock vendor_boot size or magic mismatch")
    if len(dtb) < 8 or dtb[:4] != b"\xd0\r\xfe\xed":
        raise SystemExit("DTB input is not a flattened device tree")
    fdt_size = struct.unpack_from(">I", dtb, 4)[0]
    if fdt_size != len(dtb):
        raise SystemExit(f"DTB trailing data is not allowed ({fdt_size} != {len(dtb)})")

    version, page_size, kernel_addr, ramdisk_addr, ramdisk_size = struct.unpack_from(
        "<5I", stock, 8
    )
    header_size = struct.unpack_from("<I", stock, 2096)[0]
    old_dtb_size = struct.unpack_from("<I", stock, 2100)[0]
    dtb_addr = struct.unpack_from("<Q", stock, 2104)[0]
    if (version, page_size, header_size, old_dtb_size, dtb_addr) != (
        3,
        PAGE_SIZE,
        2112,
        4_223_378,
        0x01F00000,
    ):
        raise SystemExit(
            "unexpected vendor_boot v3 header "
            f"{version=} {page_size=} {header_size=} {old_dtb_size=} {dtb_addr=:#x}"
        )

    ramdisk_offset = page_size
    dtb_offset = align_page(ramdisk_offset + ramdisk_size)
    if stock[ramdisk_offset : ramdisk_offset + ramdisk_size][:2] != b"\x1f\x8b":
        raise SystemExit("stock vendor ramdisk is not gzip-compressed")
    if stock[dtb_offset : dtb_offset + old_dtb_size][:4] != b"\xd0\r\xfe\xed":
        raise SystemExit("stock DTB payload offset is invalid")
    if dtb_offset + len(dtb) > VENDOR_BOOT_ORIGINAL_IMAGE_SIZE:
        raise SystemExit("replacement DTB exceeds the AVB original image size")

    marker = args.marker.encode("ascii")
    if b"\0" in marker:
        raise SystemExit("marker must not contain NUL")
    header = bytearray(stock[:dtb_offset])
    if marker:
        cmdline = bytes(header[28 : 28 + 2048]).split(b"\0", 1)[0].rstrip()
        if marker in cmdline:
            raise SystemExit("marker already exists in vendor_boot cmdline")
        updated = (cmdline + b" " + marker).strip()
        if len(updated) >= 2048:
            raise SystemExit("vendor_boot cmdline has no room for marker")
        header[28 : 28 + 2048] = bytes(2048)
        header[28 : 28 + len(updated)] = updated

    base = bytearray(stock[:VENDOR_BOOT_ORIGINAL_IMAGE_SIZE])
    struct.pack_into("<I", header, 2100, len(dtb))
    base[:dtb_offset] = header
    base[dtb_offset:] = bytes(len(base) - dtb_offset)
    base[dtb_offset : dtb_offset + len(dtb)] = dtb
    if base[:dtb_offset] != header:
        raise SystemExit("header round-trip verification failed")
    if base[ramdisk_offset : ramdisk_offset + ramdisk_size] != stock[
        ramdisk_offset : ramdisk_offset + ramdisk_size
    ]:
        raise SystemExit("vendor ramdisk was changed")

    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_bytes(base)
    print(f"candidate={args.output}")
    print(f"candidate_bytes={len(base)}")
    print(f"candidate_sha256={sha256(base)}")
    print(f"stock_ramdisk_sha256={sha256(stock[ramdisk_offset:ramdisk_offset + ramdisk_size])}")
    print(f"dtb_offset={dtb_offset:#x} dtb_bytes={len(dtb)} dtb_sha256={sha256(dtb)}")
    print(f"dtb_addr={dtb_addr:#x} original_image_size={VENDOR_BOOT_ORIGINAL_IMAGE_SIZE}")
    if marker:
        print(f"cmdline_marker={args.marker}")


if __name__ == "__main__":
    main()
