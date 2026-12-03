#!/usr/bin/env python3
"""Check a built PM.EVX against the original: every string still reads back through its references.

    python3 -I tools/text/check.py [original PM.EVX] [built PM.EVX]

tools/build.py runs it on every build. For each string in the dump: every push of it must read back the same bytes,
either its English (as insert.py wraps, encodes and compresses it), the original or, for Japanese with half-width kana, the
widened Japanese; a string with no push that can move must read
that way at its own offset. A menu or panel line that moved must start at or below 0x5000 (opcode 77 halts past it).
Outside the strings' own bytes, the push operands and the chunk's length, the original chunk must be unchanged, and
slots that hold no chunk must be untouched. A lesson stat panel's colour codes must sit at the Japanese's byte offsets.
"""

import json
import struct
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(Path(__file__).resolve().parent))
from dump_script import dump  # noqa: E402
from evx import SLOT, chunks  # noqa: E402
from insert import LAYOUT, STRSET_MAX, dictionary, line_bytes, widen  # noqa: E402

# Numbers that equal a string's offset in their chunk and were once rewritten as that string: (chunk, push, value).
# This guards evx.string_refs, which the rest of the check relies on to say what a reference is.
NUMBERS = [(0x024, 0x21C5, 300), (0x024, 0x2390, 300)]


def cstring(data: bytes, off: int) -> bytes | None:
    end = data.find(b'\0', off)
    return data[off:end] if end >= 0 else None


def colour_codes(line: bytes) -> list[int]:
    return [i for i in range(len(line) - 1) if line[i:i + 2] == b'\x1b#']


def check(original: bytes, built: bytes, english: dict, table: list[bytes]) -> tuple[list[str], int, int]:
    """(problems, strings checked, references followed)"""
    if len(original) != len(built):
        return [f'size changed: {len(original)} -> {len(built)}'], 0, 0
    jp = dump(original)
    starts: dict[int, set[int]] = {}
    for key in jp:
        starts.setdefault(int(key[:3], 16), set()).add(int(key[4:], 16))
    problems: list[str] = []
    n_strings = n_refs = 0
    seen = set()
    for ch in chunks(original):
        mine = starts.get(ch.index, set())
        base = ch.index * SLOT
        new = built[base:base + SLOT]
        old = original[base:base + SLOT]
        seen.add(ch.index)
        if not mine:
            if new != old:
                problems.append(f'chunk {ch.index:03X}: changed, but the dump has no strings in it')
            continue
        refs, unsafe = ch.string_refs(mine)
        may_change = set(range(4, 8))
        for off in mine:
            key = f'{ch.index:03X}:{off:04X}'
            room = jp[key]['bytes']
            may_change.update(range(off, off + room + 1))
            allowed = {cstring(old, off)}
            en = english.get(key)
            if en is not None:
                allowed.add(line_bytes(key, en, english, table))
            elif (w := widen(jp[key]['jp'])) is not None:
                allowed.add(w)
            n_strings += 1
            if en is not None and '{ESC k}' in en:
                # the game writes each stat's colour digit into the panel at a fixed byte offset
                was, now = (colour_codes(s) for s in (cstring(old, off), line_bytes(key, en, english, table)))
                if was != now:
                    problems.append(f'{key}: panel colour codes at {now}, the Japanese has them at {was}')
            if off not in refs or off in unsafe:
                if cstring(new, off) not in allowed:
                    problems.append(f'{key}: can\'t move, and its own bytes are neither English nor original')
            if off not in refs:
                continue
            targets = set()
            for p in refs[off]:
                may_change.update((p + 1, p + 2))
                target = struct.unpack_from('<H', new, p + 1)[0]
                targets.add(target)
                n_refs += 1
                if new[p] != old[p]:
                    problems.append(f'{key}: the push at {p:04X} is no longer a push')
                if cstring(new, target) not in allowed:
                    problems.append(f'{key}: the push at {p:04X} reads {cstring(new, target)!r:.60} at {target:04X}')
                if LAYOUT.search(en if en is not None else jp[key]['jp']) and target != off and target > STRSET_MAX:
                    problems.append(f'{key}: menu or panel line moved to {target:04X}, past {STRSET_MAX:04X}')
            if len(targets) > 1:
                problems.append(f'{key}: its pushes disagree: {sorted(f"{t:04X}" for t in targets)}')
        damaged = [i for i in range(len(ch.data)) if new[i] != old[i] and i not in may_change]
        if damaged:
            problems.append(f'chunk {ch.index:03X}: {len(damaged)} bytes changed outside strings and references, '
                            f'first at {damaged[0]:04X}')
    for index, push, value in NUMBERS:
        held = struct.unpack_from('<H', built, index * SLOT + push + 1)[0]
        if held != value:
            problems.append(f'chunk {index:03X}: the number {value} pushed at {push:04X} became {held}')
    for o in range(0, len(original), SLOT):
        if o // SLOT not in seen and original[o:o + SLOT] != built[o:o + SLOT]:
            problems.append(f'slot {o // SLOT:03X}: holds no chunk but changed')
    return problems, n_strings, n_refs


def main() -> None:
    sys.path.insert(0, str(REPO / 'tools' / 'disc'))
    from iso import BIN, Disc
    def from_disc(track: Path) -> bytes:
        disc = Disc(track)
        return disc.read(*next((l, s) for l, s, p in disc.walk() if p == 'PM.EVX'))
    original = Path(sys.argv[1]).read_bytes() if len(sys.argv) > 1 else from_disc(BIN)
    built = (Path(sys.argv[2]).read_bytes() if len(sys.argv) > 2 else
             from_disc(next((REPO / 'build').glob('*(Track 1).bin'))))
    english = json.loads((REPO / 'src' / 'text' / 'script-en.json').read_text())
    problems, n_strings, n_refs = check(original, built, english, dictionary(english))
    print('\n'.join(problems[:50]))
    print(f'{n_strings} strings, {n_refs} references checked, {len(problems)} problems')
    sys.exit(bool(problems))


if __name__ == '__main__':
    main()
