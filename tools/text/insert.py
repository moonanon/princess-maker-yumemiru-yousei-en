#!/usr/bin/env python3
"""Put the English script (src/text/script-en.json) into PM.EVX.

script-en.json maps "chunk:offset" (the dump's keys, reference/text/jp-script.json) to English in the dump's notation:
{ESC x} for an ESC code, {n} for a line break, anything else plain ASCII. A key whose value is null or missing keeps
the Japanese, with its half-width kana made full-width (widen).

Each line goes back where it was when it fits the Japanese bytes (the rest is NUL). A longer line moves to the free
space after the chunk's bytecode and every push of its offset is repointed (tools/text/evx.py decides which pushes are
the string); a line whose pushes can't all be identified must fit, else it stays Japanese and the report says so. Moved
lines are packed into the old copies' bytes as well as the chunk's free end; in a chunk that is full, prose that fits its
Japanese bytes is packed with them (so the rest of its bytes is room too); a line with no room left stays Japanese.
Plain sentences (no line break, menu, window or stat bar code in them) are word-wrapped to WRAP pixels with
{n} ("_wrap" in the script sets another width per key), measured with the font's widths (src/font/en-vwf.json); a variable ({ESC %}name) counts as VAR_PX.
Prose (every line but menus, windows and stat bars) is then compressed with the dictionary (tools/text/dte.py).
"""

import json
import re
import struct
import sys
import unicodedata
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(Path(__file__).resolve().parent))
from dump_script import dump  # noqa: E402
from evx import SLOT, chunks  # noqa: E402
import dte  # noqa: E402

WRAP = 151      # the bubble breaks the line itself once the cursor reaches 152 px; a line that long gets a blank one
VAR_PX = 48     # a name or number printed by {ESC %}var
# The VM's opcode 77 (handler 8006430C) takes menu and stat panel strings and halts with "STRsetch er" when one starts
# past 0x5000: LAYOUT lines are only moved below it (their own old bytes always are).
STRSET_MAX = 0x5000
TOKEN = re.compile(r'\{ESC (.)\}|\{ESC ([0-9A-F]{2})\}|\{n\}')
LAYOUT = re.compile(r'\{ESC (?:[\[ndfkb]\}|%\}B)')  # menus, windows, stat bars and sliders: never re-wrapped
SPACE = re.compile(r' (?![^{}]*\})')  # a space between words, not the one inside {ESC x}
WIDTHS = json.loads((REPO / 'src' / 'font' / 'en-vwf.json').read_text())['widths']


def chars(text: str) -> bytes:
    """Plain text as the game's bytes: ASCII, and the two-byte dot the brightness slider is drawn with."""
    return b'\x81\x45'.join(part.encode('ascii') for part in text.split('\u30fb'))


def encode(text: str) -> bytes:
    out, i = bytearray(), 0
    for m in TOKEN.finditer(text):
        out += chars(text[i:m.start()])
        if m.group(1):
            out += b'\x1b' + m.group(1).encode('ascii')
        elif m.group(2):
            out += bytes([0x1B, int(m.group(2), 16)])
        else:
            out += b'\n'
        i = m.end()
    out += chars(text[i:])
    return bytes(out)


def width(word: str) -> int:
    px = 0
    for part in re.split(r'(\{ESC %\}[a-z_0-9]+)', word):
        if part.startswith('{ESC %}'):
            px += VAR_PX
        else:
            px += sum(WIDTHS.get(ch, 8) for ch in TOKEN.sub('', part))
    return px


def wrap(text: str, limit: int = WRAP, indent: int = 0) -> str:
    """Greedy word wrap of a plain sentence; a leading {ESC c} (new page) stays in front. indent: pixels already on
    the first line (text the game prints just before this string, like the father's occupation)."""
    if '{n}' in text or LAYOUT.search(text):
        return text
    lead = ''
    if text.startswith('{ESC c}'):
        lead, text = '{ESC c}', text[len('{ESC c}'):]
    lines, cur = [], ''
    for word in SPACE.split(text):
        cand = f'{cur} {word}' if cur else word
        if cur and width(cand) + (indent if not lines else 0) > limit:
            lines.append(cur)
            cur = word
        else:
            cur = cand
    lines.append(cur)
    return lead + '{n}'.join(lines)


def dictionary(english: dict) -> list[bytes]:
    """The dictionary for this script (dte.choose over its prose)."""
    widths, indents = english.get('_wrap', {}), english.get('_indent', {})
    return dte.choose([encode(wrap(v, widths.get(k, WRAP), indents.get(k, 0))) for k, v in english.items()
                       if not k.startswith('_') and v is not None and not LAYOUT.search(v)])


HALF_KANA = re.compile('[｡-ﾟ]+')


def widen(jp: str) -> bytes | None:
    """A Japanese line (dump notation) with its half-width kana made full-width, as bytes; None when it has none. The
    one-byte path draws 0xA0-0xDF as dictionary letters (dte), so a line left in Japanese can't keep them."""
    if not HALF_KANA.search(jp) or '{ESC k}' in jp:  # a stat panel label keeps its byte length: translate it
        return None
    text = HALF_KANA.sub(lambda m: unicodedata.normalize('NFKC', m.group()), jp)
    out, i = bytearray(), 0
    for m in TOKEN.finditer(text):
        out += text[i:m.start()].encode('cp932')
        out += encode(m.group())
        i = m.end()
    out += text[i:].encode('cp932')
    return bytes(out)


def line_bytes(key: str, en: str, english: dict, table: list[bytes]) -> bytes:
    """A line as it goes into the chunk: wrapped, encoded and, unless it is a menu, window or stat bar, compressed."""
    b = encode(wrap(en, english.get('_wrap', {}).get(key, WRAP), english.get('_indent', {}).get(key, 0)))
    return b if LAYOUT.search(en) else dte.compress(b, table)


def pack(movers: list[tuple], end: int, limits: dict[int, int]) -> tuple[list[int], tuple | None]:
    """Where each moved line (key, offset, bytes it had, new bytes) goes, in the bytes the movers leave (terminators
    included, neighbours joined) and the chunk's free end: the offsets, or the first line with no room. Prose lines
    (no limit) with the same bytes share one copy; menus and panels never do (the game writes into stat panels)."""
    gaps: list[list[int]] = []
    for start, size in sorted([(off, room + 1) for _, off, room, _ in movers] + [(end, SLOT - end)]):
        if gaps and gaps[-1][0] + gaps[-1][1] == start:
            gaps[-1][1] += size
        else:
            gaps.append([start, size])
    placed = []
    copies: dict[bytes, int] = {}
    for m in movers:
        if m[1] not in limits and m[3] in copies:
            placed.append(copies[m[3]])
            continue
        need = len(m[3]) + 1
        gap = min((g for g in gaps if g[1] >= need and g[0] <= limits.get(m[1], SLOT)), key=lambda g: g[1], default=None)
        if gap is None:
            return placed, m
        placed.append(gap[0])
        if m[1] not in limits:
            copies[m[3]] = gap[0]
        gap[0] += need
        gap[1] -= need
    return placed, None


def insert(evx: bytes, english: dict[str, str | None], table: list[bytes]) -> tuple[bytes, list[str]]:
    jp = dump(evx)
    out = bytearray(evx)
    report = []
    by: dict[int, dict[int, str]] = {}
    for key, en in english.items():
        if en is None or key.startswith('_'):
            continue
        by.setdefault(int(key[:3], 16), {})[int(key[4:], 16)] = en
    wide = {}
    for key, v in jp.items():
        if english.get(key) is None and (b := widen(v['jp'])) is not None:
            wide[key] = b
            by.setdefault(int(key[:3], 16), {})[int(key[4:], 16)] = v['jp']
    for ch in chunks(evx):
        lines = by.get(ch.index)
        if not lines:
            continue
        starts = {int(k[4:], 16) for k in jp if int(k[:3], 16) == ch.index}
        refs, unsafe = ch.string_refs(starts)
        data = bytearray(ch.data)
        end = len(data)
        moved = 0
        movers, fits = [], []
        for off, en in sorted(lines.items()):
            key = f'{ch.index:03X}:{off:04X}'
            if off not in starts:
                raise SystemExit(f'{key}: not a string start in the dump')
            room = jp[key]['bytes']
            b = wide[key] if key in wide else line_bytes(key, en, english, table)
            if len(b) <= room:
                data[off:off + room] = b + bytes(room - len(b))
                if off in refs and off not in unsafe and not LAYOUT.search(en) and len(b) < room:
                    fits.append((key, off, room, b))
            elif off not in refs or off in unsafe:
                report.append(f'{key}: kept Japanese: {len(b)} bytes, room for {room}, and it can\'t move: shorten it')
            else:
                movers.append((key, off, room, b))
        # Moved lines leave their old bytes (and terminator) free: pack every mover, longest first, into the first gap
        # that holds it (old copies, then the chunk's free end). Menus and stat panels go first, so a full chunk
        # keeps prose in Japanese rather than the interface.
        movers.sort(key=lambda m: (not LAYOUT.search(lines[m[1]]), -len(m[3])))
        limits = {m[1]: STRSET_MAX for m in movers if LAYOUT.search(lines[m[1]])}
        while True:
            placed, loser = pack(movers, end, limits)
            if loser is None:
                break
            if fits:
                # Full: prose that fits its Japanese bytes moves too, so the NULs it would leave become room
                movers += fits
                fits = []
                movers.sort(key=lambda m: (not LAYOUT.search(lines[m[1]]), -len(m[3])))
                continue
            # Give up the line that grows most (prose before interface), which keeps the most lines in English. It
            # keeps its Japanese bytes, which are then nobody's gap: pack the rest again without it.
            loser = max(movers, key=lambda m: (not LAYOUT.search(lines[m[1]]), len(m[3]) - m[2]))
            report.append(f'{loser[0]}: kept Japanese: chunk {ch.index:03X} is full')
            movers.remove(loser)
        for _, off, room, _ in movers:
            data[off:off + room] = bytes(room)
        if len(data) < SLOT:
            data.extend(bytes(SLOT - len(data)))
        for (_, off, _, b), new in zip(movers, placed):
            data[new:new + len(b) + 1] = b + b'\0'
            for p in refs[off]:
                struct.pack_into('<H', data, p + 1, new)
            moved += 1
            end = max(end, new + len(b) + 1)
        del data[max(end, len(ch.data)):]
        struct.pack_into('<I', data, 4, len(data) - 16)
        base = ch.index * SLOT
        out[base:base + len(data)] = data
        report.append(f'chunk {ch.index:03X}: {len(lines)} lines, {moved} moved, {SLOT - len(data)} bytes free')
    return bytes(out), report


def main() -> None:
    src = Path(sys.argv[1]) if len(sys.argv) > 1 else REPO / 'build' / 'disc' / 'PM.EVX'
    english = json.loads((REPO / 'src' / 'text' / 'script-en.json').read_text())
    _, report = insert(src.read_bytes(), english, dictionary(english))
    print('\n'.join(report))


if __name__ == '__main__':
    main()
