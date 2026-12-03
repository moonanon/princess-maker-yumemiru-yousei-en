#!/usr/bin/env python3
"""Dump the Japanese strings in the executables (PM3.EXE, STFR.EXE) to reference/text/jp-exe.json.

    python3 -I tools/disc/iso.py get PM3.EXE build/disc/PM3.EXE   (and STFR.EXE)
    python3 -I tools/text/dump_exe.py [--tsv]

A string is a NUL-terminated run that decodes as Shift-JIS/ASCII/ESC codes (as in dump_script.py) with at least one
full-width character, starting 4-byte aligned right after a NUL, and
that looks like text (see plausible()). Keys are "EXE:address" / "STFR:address" (the RAM address, from the
PS-X EXE header's load address), so a pointer search for the string is a search for that word.
"""

import json
import re
import struct
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / 'tools/text'))
from dump_script import decode  # noqa: E402

FILES = {'EXE': 'PM3.EXE', 'STFR': 'STFR.EXE'}


JP = re.compile(r'[\u3040-\u30ff\u4e00-\u9fff\uff10-\uff5a\u3000-\u303f\uff01-\uff0f]')
HALF = re.compile(r'[\uff66-\uff9f]{2,}')


def plausible(text: str) -> bool:
    """Text, not code bytes that happen to decode: two full-width characters, or a half-width kana word."""
    bare = re.sub(r'\{[^}]*\}', '', text)
    wide = len(JP.findall(bare))
    if wide >= 2:
        return wide * 2 >= len(re.sub(r'[ -~]', '', bare)) and not re.search(r'[\u2500-\u257f]', bare)
    return bool(HALF.fullmatch(bare.strip(' %sd0123456789:')))


def dump(tag: str, data: bytes) -> dict[str, dict]:
    load = struct.unpack_from('<I', data, 0x18)[0]
    body = data[0x800:]
    out = {}
    i = 0
    while i < len(body):
        j = body.find(b'\0', i)
        j = len(body) if j < 0 else j
        got = decode(body[i:j]) if j > i else None
        if got and i % 4 == 0 and plausible(got[0]):
            out[f'{tag}:{load + i:08X}'] = {'jp': got[0], 'bytes': j - i}
        i = j + 1
    return out


def main() -> None:
    script = {}
    for tag, name in FILES.items():
        src = REPO / 'build' / 'disc' / name
        if src.exists():
            script.update(dump(tag, src.read_bytes()))
    out = REPO / 'reference' / 'text' / 'jp-exe.json'
    out.write_text(json.dumps(script, ensure_ascii=False, indent=1))
    if '--tsv' in sys.argv:
        out.with_suffix('.tsv').write_text(''.join(f"{k}\t{v['jp']}\n" for k, v in script.items()))
    print(f'{len(script)} strings -> {out.relative_to(REPO)}')


if __name__ == '__main__':
    main()
