"""Build a boot-v3 image with a new raw kernel and the current stock ramdisk.

The input boot image may contain an AVB footer.  Only its boot header and
ramdisk are reused; the output is an AVB-free, page-aligned image ready for
``avbtool add_hash_footer``.  No DTB or vendor_boot data is touched.
"""

from __future__ import annotations

import argparse
import hashlib
import struct
from pathlib import Path


BOOT_MAGIC = b"ANDROID!"
PAGE_SIZE = 4096
HEADER_SIZE_V3 = 1580


def align_up(value: int, alignment: int) -> int:
    return (value + alignment - 1) // alignment * alignment


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("stock_boot", type=Path)
    parser.add_argument("raw_kernel", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()

    stock = args.stock_boot.read_bytes()
    kernel = args.raw_kernel.read_bytes()
    if stock[:8] != BOOT_MAGIC:
        raise SystemExit("stock input is not an Android boot image")
    if len(stock) < PAGE_SIZE or len(kernel) < 0x40 or kernel[:2] != b"MZ":
        raise SystemExit("kernel must be a raw PE ARM64 Image")

    header_size = struct.unpack_from("<I", stock, 20)[0]
    header_version = struct.unpack_from("<I", stock, 40)[0]
    if header_size != HEADER_SIZE_V3 or header_version != 3:
        raise SystemExit(
            f"expected boot v3 header ({HEADER_SIZE_V3}), "
            f"got header_size={header_size}, version={header_version}"
        )

    old_kernel_size, ramdisk_size = struct.unpack_from("<II", stock, 8)
    old_ramdisk_offset = PAGE_SIZE + align_up(old_kernel_size, PAGE_SIZE)
    old_ramdisk_end = old_ramdisk_offset + ramdisk_size
    if old_ramdisk_end > len(stock):
        raise SystemExit("stock ramdisk exceeds input image")
    ramdisk = stock[old_ramdisk_offset:old_ramdisk_end]

    header = bytearray(stock[:PAGE_SIZE])
    struct.pack_into("<I", header, 8, len(kernel))
    struct.pack_into("<I", header, 12, len(ramdisk))
    output = (
        bytes(header)
        + kernel
        + bytes(align_up(len(kernel), PAGE_SIZE) - len(kernel))
        + ramdisk
        + bytes(align_up(len(ramdisk), PAGE_SIZE) - len(ramdisk))
    )
    args.output.write_bytes(output)
    print(f"output={args.output}")
    print(f"bytes={len(output)}")
    print(f"kernel_size={len(kernel)}")
    print(f"ramdisk_size={len(ramdisk)}")
    print(f"ramdisk_sha256={hashlib.sha256(ramdisk).hexdigest()}")
    print(f"stock_kernel_size={old_kernel_size}")


if __name__ == "__main__":
    main()
