#!/usr/bin/env python3
"""4bpp texture blocks in PM.DT0.

A block is a VRAM upload: u32 0x80000014, u32 size (pixel bytes + 8), u16 VRAM x (halfwords), u16 y, u16 width in
pixels, u16 height, then width*height/2 bytes of 4bpp pixels (low nibble first). Offsets are 4-aligned (most are 16-aligned; the report
card's second and third atlases, 14603C and 14C078, follow a palette and are not).

    python3 -I tools/gfx/dt0.py list [PM.DT0]
    python3 -I tools/gfx/dt0.py export OFFSET OUT.png [PM.DT0]   # indexed PNG, index = the 4-bit value, grey palette
"""

import struct
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
TAG = b'\x14\x00\x00\x80'


def blocks(data: bytes) -> list[dict]:
    out = []
    for o in range(0, len(data) - 16, 4):
        if data[o:o + 4] == TAG:
            size, x, y, w, h = struct.unpack_from('<IHHHH', data, o + 4)
            if size == w * h // 2 + 8:
                out.append({'offset': o, 'x': x, 'y': y, 'w': w, 'h': h})
    return out


def read(data: bytes, off: int) -> list[list[int]]:
    _, _, _, w, h = struct.unpack_from('<IHHHH', data, off + 4)
    px = data[off + 16:off + 16 + w * h // 2]
    return [[(px[(y * w + x) // 2] >> (4 * (x & 1))) & 15 for x in range(w)] for y in range(h)]


def write(data: bytearray, off: int, img: list[list[int]]) -> None:
    _, _, _, w, h = struct.unpack_from('<IHHHH', data, off + 4)
    assert len(img) == h and all(len(r) == w for r in img)
    out = bytearray(w * h // 2)
    for y in range(h):
        for x in range(0, w, 2):
            out[(y * w + x) // 2] = img[y][x] | img[y][x + 1] << 4
    data[off + 16:off + 16 + len(out)] = out


def to_png(img: list[list[int]], path: Path) -> None:
    from PIL import Image
    im = Image.new('P', (len(img[0]), len(img)))
    im.putpalette([v for i in range(16) for v in (255 - i * 17,) * 3])
    im.putdata([v for row in img for v in row])
    im.save(path)


def main() -> None:
    cmd, *args = sys.argv[1:]
    default = REPO / 'build' / 'disc' / 'PM.DT0'
    if cmd == 'list':
        data = Path(args[0] if args else default).read_bytes()
        for b in blocks(data):
            print(f"{b['offset']:06X}  vram {b['x']},{b['y']}  {b['w']}x{b['h']}")
    elif cmd == 'export':
        data = Path(args[2] if len(args) > 2 else default).read_bytes()
        to_png(read(data, int(args[0], 16)), Path(args[1]))


if __name__ == '__main__':
    main()
