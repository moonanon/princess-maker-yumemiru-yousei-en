#!/usr/bin/env python3
"""Dictionary compression for the English script: a byte 0xA0-0xDF in a dialogue line stands for 2-12 letters.

The game draws 0xA0-0xDF through its one-byte path (half-width kana); `dte` in src/patches/vwf.s turns such a byte into
its letters there, one letter per call, keeping the window's text pointer on the code until its last letter. The
dictionary is chosen from the script at build time (greedy: most bytes saved first) and lives in PM.DT0's blank glyphs
0xFA-0xFF with the decoder (`.dte` section), so it changes with the script.

Only prose is compressed: lines with a menu, window or stat bar code (insert.LAYOUT) keep plain bytes, and so do the
arguments of ESC codes ({ESC %}name, {ESC [}NN, {ESC #}NN).

    python3 -I tools/text/dte.py      # the dictionary for the current script and what it saves
"""

import heapq
import json
import re
from collections import Counter
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
FIRST, CODES = 0xA0, 64
# bytes the decoder's table may use for letters and their terminators (u8 offsets; the rest of the 384 bytes of
# glyphs FA-FF hold the decoder, its state and the offset table: build.py checks the total)
LETTERS = 220
# what is never compressed: ESC codes with their arguments, line breaks
KEEP = re.compile(rb'\x1b%[A-Za-z0-9_]*|\x1b[\[#][0-9A-Fa-f]{0,2}|\x1b.|\n')


def runs(line: bytes) -> list[tuple[bool, bytes]]:
    """The line cut into (compressible, bytes) pieces."""
    out, i = [], 0
    for m in KEEP.finditer(line):
        if m.start() > i:
            out.append((True, line[i:m.start()]))
        out.append((False, m.group()))
        i = m.end()
    if i < len(line):
        out.append((True, line[i:]))
    return out


def choose(lines: list[bytes], codes: int = CODES, budget: int = LETTERS) -> list[bytes]:
    """Greedy dictionary: each step takes the string that saves the most bytes in the text as it is after the steps
    before (counted again before taking it), while the table has room."""
    text = '\0'.join(r.decode('ascii') for line in lines for ok, r in runs(line) if ok)
    count: Counter[str] = Counter()
    for n in range(2, 13):
        for i in range(len(text) - n + 1):
            s = text[i:i + n]
            if '\0' not in s:
                count[s] += 1
    heap = [(-(v * (len(s) - 1)), s) for s, v in count.items()]
    heapq.heapify(heap)
    picked: list[str] = []
    used = 0
    while heap and len(picked) < codes and budget - used >= 3:
        _, s = heapq.heappop(heap)
        if used + len(s) + 1 > budget:
            continue
        gain = text.count(s) * (len(s) - 1)
        if heap and gain < -heap[0][0]:
            heapq.heappush(heap, (-gain, s))
            continue
        if gain <= 0:
            break
        text = text.replace(s, chr(0xE000 + len(picked)))
        picked.append(s)
        used += len(s) + 1
    return [s.encode('ascii') for s in picked]


def compress(line: bytes, table: list[bytes]) -> bytes:
    """Greedy longest match at each position, inside compressible pieces only."""
    by_first: dict[int, list[tuple[bytes, int]]] = {}
    for i, s in enumerate(table):
        by_first.setdefault(s[0], []).append((s, FIRST + i))
    for v in by_first.values():
        v.sort(key=lambda e: -len(e[0]))
    out = bytearray()
    # A code that ends right before the line's last letter can lose that letter on screen (the text loop's end of string
    # after a code), so the last two bytes of a line stay plain.
    stop = len(line) - 2
    pos = 0
    for ok, r in runs(line):
        base, pos = pos, pos + len(r)
        if not ok:
            out += r
            continue
        i = 0
        while i < len(r):
            for s, code in by_first.get(r[i], ()):
                if r.startswith(s, i) and base + i + len(s) <= stop:
                    out.append(code)
                    i += len(s)
                    break
            else:
                out.append(r[i])
                i += 1
    return bytes(out)


def expand(data: bytes, table: list[bytes]) -> bytes:
    return b''.join(table[b - FIRST] if FIRST <= b < FIRST + len(table) else bytes([b]) for b in data)


def asm(table: list[bytes]) -> str:
    """The table for vwf.s: `dict` (.dtab: where each entry's letters start) and `letters` (.dte, after the decoder:
    the entries, each NUL-terminated)."""
    offs, pos = [], 0
    for s in table:
        offs.append(pos)
        pos += len(s) + 1
    if pos > 256:
        raise SystemExit(f'dictionary letters: {pos} bytes, u8 offsets reach 256')
    offs += [0] * (CODES - len(table))  # unused codes are never emitted
    return ('\t.section .dtab, "a"\ndict:\n' + ''.join(f'\t.byte {o}\n' for o in offs) +
            '\t.section .dte, "ax"\nletters:\n' +
            ''.join(f'\t.byte {", ".join(str(c) for c in s)}, 0\n' for s in table))


def main() -> None:
    import sys
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from insert import LAYOUT, dictionary, line_bytes
    english = json.loads((REPO / 'src' / 'text' / 'script-en.json').read_text())
    table = dictionary(english)
    prose = {k: v for k, v in english.items() if not k.startswith('_') and v is not None and not LAYOUT.search(v)}
    before = sum(len(line_bytes(k, v, english, [])) for k, v in prose.items())
    after = sum(len(line_bytes(k, v, english, table)) for k, v in prose.items())
    print(f'{len(table)} entries, {sum(len(s) + 1 for s in table)} table bytes; prose {before} -> {after} bytes '
          f'({100 * (before - after) / before:.1f}% saved)')
    print(' '.join(repr(s.decode()) for s in table))


if __name__ == '__main__':
    main()
