"""Validate the fields in a little-endian ARM64 Linux Image header."""
import argparse
import hashlib
import struct
from pathlib import Path


parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("image", type=Path)
parser.add_argument("--expected-text-offset", type=lambda value: int(value, 0), required=True)
parser.add_argument("--expected-pe-section-alignment", type=lambda value: int(value, 0))
parser.add_argument("--expected-pe-size-of-headers", type=lambda value: int(value, 0))
parser.add_argument("--expected-pe-dll-characteristics", type=lambda value: int(value, 0))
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

if any(
    value is not None
    for value in (
        args.expected_pe_section_alignment,
        args.expected_pe_size_of_headers,
        args.expected_pe_dll_characteristics,
    )
):
    if image[:2] != b"MZ" or len(image) < 0x40:
        raise SystemExit("expected a raw PE Image beginning with MZ")
    pe_offset = struct.unpack_from("<I", image, 0x3C)[0]
    if pe_offset + 24 > len(image) or image[pe_offset : pe_offset + 4] != b"PE\0\0":
        raise SystemExit(f"invalid PE header offset or signature: {pe_offset:#x}")
    optional_offset = pe_offset + 24
    optional_size = struct.unpack_from("<H", image, pe_offset + 20)[0]
    if optional_offset + optional_size > len(image) or optional_size < 72:
        raise SystemExit(f"invalid PE optional header size: {optional_size}")
    section_alignment = struct.unpack_from("<I", image, optional_offset + 32)[0]
    size_of_headers = struct.unpack_from("<I", image, optional_offset + 60)[0]
    dll_characteristics = struct.unpack_from("<H", image, optional_offset + 70)[0]
    if (
        args.expected_pe_section_alignment is not None
        and section_alignment != args.expected_pe_section_alignment
    ):
        raise SystemExit(
            f"PE section_alignment={section_alignment:#x}, "
            f"expected {args.expected_pe_section_alignment:#x}"
        )
    if (
        args.expected_pe_size_of_headers is not None
        and size_of_headers != args.expected_pe_size_of_headers
    ):
        raise SystemExit(
            f"PE size_of_headers={size_of_headers:#x}, "
            f"expected {args.expected_pe_size_of_headers:#x}"
        )
    if (
        args.expected_pe_dll_characteristics is not None
        and dll_characteristics != args.expected_pe_dll_characteristics
    ):
        raise SystemExit(
            f"PE dll_characteristics={dll_characteristics:#x}, "
            f"expected {args.expected_pe_dll_characteristics:#x}"
        )
    print(
        f"pe_offset={pe_offset:#x} section_alignment={section_alignment:#x} "
        f"size_of_headers={size_of_headers:#x} "
        f"dll_characteristics={dll_characteristics:#x}"
    )

print(f"file_bytes={len(image)}")
print(f"sha256={hashlib.sha256(image).hexdigest()}")
print(f"code0={code0:#010x}")
print(f"code1={code1:#010x}")
print(f"text_offset={text_offset:#x}")
print(f"image_size={image_size:#x}")
print(f"flags={flags:#x}")
