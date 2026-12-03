#!/usr/bin/env python3
"""Dump the Japanese script from PM.EVX (the event scripts) to reference/text/jp-script.json.

    python3 -I tools/disc/iso.py get PM.EVX build/disc/PM.EVX
    python3 -I tools/text/dump_script.py [build/disc/PM.EVX] [--tsv]

PM.EVX is 131 chunks, one per 32 KiB slot: "EVX0", u32 length, u32 (0x10xxxx, meaning unknown), u32 0, then the
chunk's bytecode with its strings inline: NUL-terminated Shift-JIS with ESC (1B) control codes. This first pass does
not parse the bytecode: it keeps every NUL-bounded run that holds at least one full-width character and nothing that
isn't Shift-JIS, ASCII or an ESC code. Keys are "chunk:offset" (hex, offset from the chunk start), the address the
insertion will use. Bytes outside text are written {XX}; ESC codes {ESC x}.
"""

import json
import struct
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
SLOT = 0x8000


def lead(b: int) -> bool:
    return 0x81 <= b <= 0x9F or 0xE0 <= b <= 0xFC


def decode(run: bytes) -> tuple[str, int] | None:
    """Text form of a run and its count of full-width characters, or None when it isn't text."""
    out, wide, i = [], 0, 0
    while i < len(run):
        b = run[i]
        if b == 0x1B and i + 1 < len(run):
            out.append('{ESC ' + chr(run[i + 1]) + '}' if 0x20 <= run[i + 1] < 0x7F else '{ESC %02X}' % run[i + 1])
            i += 2
        elif lead(b) and i + 1 < len(run):
            try:
                out.append(run[i:i + 2].decode('cp932'))
            except UnicodeDecodeError:
                return None
            wide += 1
            i += 2
        elif 0x20 <= b < 0x7F:
            out.append(chr(b))
            i += 1
        elif b == 0x0A:
            out.append('{n}')
            i += 1
        elif 0xA1 <= b <= 0xDF:
            out.append(bytes([b]).decode('cp932'))
            wide += 1
            i += 1
        else:
            return None
    return ''.join(out), wide


def chunks(data: bytes):
    for n, o in enumerate(range(0, len(data), SLOT)):
        if data[o:o + 4] != b'EVX0':
            continue
        size = struct.unpack_from('<I', data, o + 4)[0]
        yield n, o, data[o:o + 16 + size]


def dump(data: bytes) -> dict[str, dict]:
    script = {}
    for n, base, chunk in chunks(data):
        i = 16
        while i < len(chunk):
            j = chunk.find(b'\0', i)
            j = len(chunk) if j < 0 else j
            got = decode(chunk[i:j]) if j > i else None
            if got and got[1] >= 1:
                script[f'{n:03X}:{i:04X}'] = {'jp': got[0], 'bytes': j - i}
            i = j + 1
    return script


def main() -> None:
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    src = Path(args[0]) if args else REPO / 'build' / 'disc' / 'PM.EVX'
    script = dump(src.read_bytes())
    out = REPO / 'reference' / 'text' / 'jp-script.json'
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(script, ensure_ascii=False, indent=1))
    if '--tsv' in sys.argv:
        out.with_suffix('.tsv').write_text(''.join(f"{k}\t{v['jp']}\n" for k, v in script.items()))
    total = sum(v['bytes'] for v in script.values())
    print(f'{len(script)} strings, {total} bytes, {len({k[:3] for k in script})} chunks -> {out.relative_to(REPO)}')


if __name__ == '__main__':
    main()
