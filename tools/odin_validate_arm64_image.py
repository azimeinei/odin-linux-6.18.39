"""Validate the fields in a little-endian ARM64 Linux Image header."""
import argparse
import hashlib
import struct
from pathlib import Path


parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("image", type=Path)
parser.add_argument("--expected-text-offset", type=lambda value: int(value, 0), required=True)
args = parser.parse_args()

image = args.image.read_bytes()
if len(image) < 64:
    raise SystemExit(f"Image is too short for an ARM64 header: {len(image)} bytes")

code0, code1 = struct.unpack_from("<II", image, 0)
text_offset, image_size, flags = struct.unpack_from("<QQQ", image, 8)
magic = struct.unpack_from("<I", image, 56)[0]
if magic != 0x644D5241:
    raise SystemExit(f"invalid ARM64 Image magic: {magic:#010x}")
if text_offset != args.expected_text_offset:
    raise SystemExit(
        f"text_offset={text_offset:#x}, expected {args.expected_text_offset:#x}"
    )
if image_size == 0:
    raise SystemExit("Image header has zero image_size")
if (flags >> 1) & 0x3 != 1:
    raise SystemExit(f"Image page-size flag is not 4 KiB: flags={flags:#x}")
if flags & ~0xF:
    raise SystemExit(f"Image header has reserved flag bits set: flags={flags:#x}")

print(f"file_bytes={len(image)}")
print(f"sha256={hashlib.sha256(image).hexdigest()}")
print(f"code0={code0:#010x}")
print(f"code1={code1:#010x}")
print(f"text_offset={text_offset:#x}")
print(f"image_size={image_size:#x}")
print(f"flags={flags:#x}")
