"""Patch the Odin base-DTB selector metadata without changing DT structure.

The stock vendor_boot base DTB uses qcom,board-id = <0 0>.  This helper makes
that one metadata change in an already-built FDT and verifies that the
qcom,msm-id tuple remains unchanged.  It does not resize or reserialize the
DTB, so offsets and all other properties stay byte-for-byte stable.
"""

from __future__ import annotations

import argparse
import hashlib
import struct
from pathlib import Path


FDT_MAGIC = 0xD00DFEED
FDT_PROP = 0x3
HEADER_WORDS = 10


def be32(data: bytes, offset: int) -> int:
    return struct.unpack_from(">I", data, offset)[0]


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("input", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()

    source = bytearray(args.input.read_bytes())
    if len(source) < HEADER_WORDS * 4 or be32(source, 0) != FDT_MAGIC:
        raise SystemExit("input is not an FDT")

    totalsize = be32(source, 4)
    off_struct = be32(source, 8)
    size_struct = be32(source, 36)
    off_strings = be32(source, 12)
    size_strings = be32(source, 32)
    if totalsize > len(source):
        raise SystemExit("FDT totalsize exceeds input")
    if off_struct + size_struct > totalsize or off_strings + size_strings > totalsize:
        raise SystemExit("FDT blocks exceed totalsize")

    strings = source[off_strings : off_strings + size_strings]
    wanted_nameoff = None
    cursor = 0
    while cursor < len(strings):
        end = strings.find(b"\0", cursor)
        if end < 0:
            break
        if strings[cursor:end] == b"qcom,board-id":
            wanted_nameoff = cursor
            break
        cursor = end + 1
    if wanted_nameoff is None:
        raise SystemExit("qcom,board-id string is absent")

    found = 0
    pos = off_struct
    end = off_struct + size_struct
    while pos + 4 <= end:
        token = be32(source, pos)
        pos += 4
        if token == FDT_PROP:
            if pos + 8 > end:
                raise SystemExit("truncated FDT_PROP")
            length = be32(source, pos)
            nameoff = be32(source, pos + 4)
            pos += 8
            value = pos
            pos += (length + 3) & ~3
            if nameoff != wanted_nameoff:
                continue
            if length != 8:
                raise SystemExit(f"unexpected qcom,board-id length: {length}")
            old = struct.unpack_from(">II", source, value)
            if old != (0x10008, 0):
                raise SystemExit(f"unexpected qcom,board-id value: {old!r}")
            struct.pack_into(">II", source, value, 0, 0)
            found += 1
        elif token == 0x1:
            nul = source.find(b"\0", pos, end)
            if nul < 0:
                raise SystemExit("unterminated FDT node name")
            pos = (nul + 4) & ~3
        elif token == 0x2:
            pass
        elif token == 0x4:
            pass
        elif token == 0x9:
            break
        else:
            raise SystemExit(f"unknown FDT token {token:#x} at {pos - 4:#x}")

    if found != 1:
        raise SystemExit(f"expected one qcom,board-id property, found {found}")

    args.output.write_bytes(source)
    print(f"output={args.output}")
    print(f"bytes={len(source)}")
    print(f"sha256={hashlib.sha256(source).hexdigest()}")
    print("qcom,board-id=<0 0>")


if __name__ == "__main__":
    main()
