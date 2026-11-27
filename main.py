#!/usr/bin/env python3
"""news-image-20261127 entry: copy the day's front page to /output/entry.png.

The image shipped beside this file sums up Friday 27 November 2026 in one
front page: a lead story on the Gulf war widening (drone attack in Kuwait,
tankers burning in the Strait of Hormuz), plus five more stories from
around the world. Standard library only, no network, and the copy is
byte-for-byte identical on every run.

Before copying, the program validates the shipped file: it must be a whole
PNG (correct signature, every chunk's CRC intact, ending with IEND), at
most 1 MiB, and at most 1024 by 1024 pixels.
"""
import os
import shutil
import struct
import zlib
from pathlib import Path

HERE = Path(__file__).resolve().parent
OUT = Path(os.environ.get("MAKEFUN_OUTPUT_DIR", "/output"))

MAX_BYTES = 1_048_576
MAX_SIDE = 1024
PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"


def validate_png(data):
    """Check the bytes are a whole PNG within the competition's limits."""
    if len(data) > MAX_BYTES:
        raise SystemExit(f"entry.png is {len(data)} bytes, over the 1 MiB limit")
    if data[:8] != PNG_SIGNATURE:
        raise SystemExit("entry.png is not a PNG file")
    pos = 8
    width = height = None
    seen_iend = False
    while pos + 8 <= len(data):
        length, ctype = struct.unpack(">I4s", data[pos:pos + 8])
        end = pos + 8 + length + 4
        if end > len(data):
            raise SystemExit(f"entry.png is truncated at chunk {ctype!r}")
        body = data[pos + 8:pos + 8 + length]
        crc_stored, = struct.unpack(">I", data[pos + 8 + length:end])
        crc_actual = zlib.crc32(ctype + body) & 0xFFFFFFFF
        if crc_stored != crc_actual:
            raise SystemExit(f"entry.png chunk {ctype!r} has a bad CRC")
        if ctype == b"IHDR":
            width, height = struct.unpack(">II", body[:8])
            if width > MAX_SIDE or height > MAX_SIDE:
                raise SystemExit(
                    f"entry.png is {width}x{height}, over the 1024x1024 limit")
        if ctype == b"IEND":
            seen_iend = True
            break
        pos = end
    if width is None:
        raise SystemExit("entry.png has no IHDR chunk")
    if not seen_iend:
        raise SystemExit("entry.png has no IEND chunk")
    return width, height


OUT.mkdir(parents=True, exist_ok=True)
source = HERE / "entry.png"
if not source.is_file():
    raise SystemExit("entry.png is missing beside main.py")
data = source.read_bytes()
width, height = validate_png(data)
target = OUT / "entry.png"
shutil.copyfile(source, target)
if target.stat().st_size != len(data):
    raise SystemExit("entry.png did not copy completely")
if target.read_bytes() != data:
    raise SystemExit("entry.png copy differs from the shipped image")
print(f"wrote {target} {len(data)} bytes ({width}x{height})")
