#!/usr/bin/env python3
"""English labels drawn over the Japanese ones in PM.DT0's 4bpp atlases (src/gfx/labels.tsv).

    python3 -I tools/gfx/labels.py [OUT_DIR]   # preview: every touched block before/after as PNGs (default build/gfx)

Each row names a cell in one block (block offset, x, y, w, h, as in the original file) and its English: `|` breaks a
line, `fit` caps the text width where the screen shows less than the cell, `scale` 2 doubles the letters (the big blood-type glyphs), `art` names a hand-drawn cell (src/gfx/art/NAME.png) for
glyphs too small for the font, `outline` rings the letters
with that palette index; a `jp` of `-` is a new cell in unused space, drawn at that place only (the cards: dark ink in a light ring reads on the half-transparent unselected cards too). The cell is filled with its background (the most
common index in it) and the text drawn centred in the ink index (the next most common), in the font shared with
*Legend of Another World* (src/font/en-vwf.png), in the row's `style`: bold (each stroke one pixel wider, as the game's
2 px kanji strokes), regular, or narrow (AW's label lower case, tools/gfx/narrow.py). One style per atlas; a label
that doesn't fit stops the build. The original cell is then replaced wherever it occurs, in any
block: the game keeps whole copies of some atlases (0x120000 = 0x60000) and clipped ones in others (0x128010), found
by the cell's top or bottom half in blocks without a whole copy; there only\nthe matched rows' pixels still equal to the original are changed.
"""

import csv
import json
import sys
from collections import Counter
from pathlib import Path

from PIL import Image

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / 'tools' / 'gfx'))
import buttons  # noqa: E402
import dt0  # noqa: E402
import narrow  # noqa: E402

TABLE = REPO / 'src' / 'gfx' / 'labels.tsv'


class Font:
    def __init__(self) -> None:
        meta = json.loads((REPO / 'src' / 'font' / 'en-vwf.json').read_text())
        self.img = Image.open(REPO / 'src' / 'font' / 'en-vwf.png').convert('L')
        self.first, (self.cw, self.ch), self.widths = meta['first'], meta['cell'], meta['widths']

    def glyph(self, c: str) -> list[list[bool]]:
        i = ord(c) - self.first
        cx, cy = (i % 16) * self.cw, (i // 16) * self.ch
        return [[self.img.getpixel((cx + x, cy + y)) < 128 for x in range(self.cw)] for y in range(self.ch)]

    def line(self, text: str, bold: int) -> list[list[bool]]:
        """One line as a bitmap, rows 0-15 of the font, trimmed to its ink columns. bold 0: regular; 1: each stroke
        a pixel wider, never closing a 1 px gap (m, w keep their counters), advance + 1; 2: the same, advance as is."""
        extra = 1 if bold == 1 else 0
        width = sum(self.widths.get(c, 8) + extra for c in text) + 2
        out = [[False] * width for _ in range(self.ch)]
        x = 0
        for c in text:
            g = self.glyph(c)
            for y in range(self.ch):
                row = g[y] + [False, False]
                for gx in range(self.cw):
                    if row[gx] and x + gx < width:
                        out[y][x + gx] = True
                        if bold and not row[gx + 1] and not row[gx + 2] and x + gx + 1 < width:
                            out[y][x + gx + 1] = True
            x += self.widths.get(c, 8) + extra
        cols = [x for x in range(width) if any(out[y][x] for y in range(self.ch))]
        return [row[cols[0]:cols[-1] + 1] for row in out] if cols else [[]] * self.ch


    def narrow_line(self, text: str) -> list[list[bool]]:
        """One line in Legend of Another World's narrow label style: its 4 px lower case (tools/gfx/narrow.py), the
        font's capitals and digits, regular weight, 1 px apart."""
        cells = []
        for c in text:
            if c in narrow.NARROW:
                rows, w = narrow.narrow_rows(c)
                cells.append(([[bool(r & 0x80 >> x) for x in range(8)] for r in rows], w + 1))
            else:
                cells.append((self.glyph(c), self.widths.get(c, 8)))
        width = sum(a for _, a in cells) + 8
        out = [[False] * width for _ in range(self.ch)]
        x = 0
        for g, adv in cells:
            for y in range(self.ch):
                for gx in range(self.cw):
                    if g[y][gx]:
                        out[y][x + gx] = True
            x += adv
        cols = [x for x in range(width) if any(out[y][x] for y in range(self.ch))]
        return [row[cols[0]:cols[-1] + 1] for row in out] if cols else [[]] * self.ch


def scale(bm: list[list[bool]], n: int) -> list[list[bool]]:
    return [[v for v in row for _ in range(n)] for row in bm for _ in range(n)]


def render(font: Font, en: str, w: int, h: int, n: int, fit: int = 0, style: str = 'bold') -> list[list[bool]]:
    """The text centred in a w x h cell (True = ink), at most `fit` px wide (default w). Lines are 16 px apart (x n).
    style: bold (strokes a pixel wider, as the game's 2 px kanji), regular, or narrow (AW's label lower case). One
    style per atlas, so a label that doesn't fit is an error, never a quiet switch to a thinner weight."""
    if style == 'narrow':
        lines = [scale(font.narrow_line(t), n) for t in en.split('|')]
    else:
        lines = [scale(font.line(t, 1 if style == 'bold' else 0), n) for t in en.split('|')]
    widest = max(len(l[0]) if l and l[0] else 0 for l in lines)
    if widest > (fit or w):
        raise SystemExit(f'{en!r} is {widest} px in {style}, the cell allows {fit or w}')
    top_ink = min(y for l in lines for y, row in enumerate(l) if any(row))
    bot_ink = max(y for y, row in enumerate(lines[-1]) if any(row))
    pitch = 16 * n
    text_h = pitch * (len(lines) - 1) + bot_ink - top_ink + 1
    if text_h > h:
        raise SystemExit(f'too tall for {h} px: {en!r}')
    oy = (h - text_h) // 2 - top_ink
    cell = [[False] * w for _ in range(h)]
    for i, l in enumerate(lines):
        lw = len(l[0]) if l[0] else 0
        ox = (w - lw) // 2
        for y, row in enumerate(l):
            for x, v in enumerate(row):
                if v and 0 <= oy + i * pitch + y < h:
                    cell[oy + i * pitch + y][ox + x] = True
    return cell


def rows() -> list[dict]:
    with TABLE.open() as f:
        return [r for r in csv.DictReader((l for l in f if not l.startswith('#')), delimiter='\t')]


def find_all(img: list[list[int]], pat: list[list[int]]) -> list[tuple[int, int]]:
    H, W, h, w = len(img), len(img[0]), len(pat), len(pat[0])
    first = bytes(pat[0])
    hits = []
    for y in range(H - h + 1):
        row = bytes(img[y])
        x = row.find(first)
        while x >= 0:
            if x + w <= W and all(img[y + j][x:x + w] == pat[j] for j in range(h)):
                hits.append((x, y))
            x = row.find(first, x + 1)
    return hits


def apply(data: bytearray) -> list[str]:
    """Draw every label into `data` (PM.DT0); returns a report line per label."""
    font = Font()
    pristine = bytes(data)
    blocks = {b['offset']: dt0.read(data, b['offset']) for b in dt0.blocks(bytes(data))}
    orig = {o: [r[:] for r in img] for o, img in blocks.items()}
    report = []
    # every labelled cell: a clipped-copy match (half a cell) never lands inside another row's own cell (the bottom half
    # of 動きやすい服 is the same 服 as すずしい服's)
    cells = [(int(q['block'], 16), int(q['x']), int(q['y']), int(q['w']), int(q['h'])) for q in rows()]

    def inside(o: int, hx: int, hy: int, w: int, h: int, me: tuple) -> bool:
        return any(c != me and c[0] == o and hx < c[1] + c[3] and c[1] < hx + w and hy < c[2] + c[4] and c[2] < hy + h
                   for c in cells)
    for r in rows():
        b, x, y, w, h = int(r['block'], 16), int(r['x']), int(r['y']), int(r['w']), int(r['h'])
        src = [row[x:x + w] for row in orig[b][y:y + h]]
        counts = Counter(v for row in src for v in row).most_common()
        if r['jp'] == '-':  # a new cell in unused space: drawn there only, background F, ink 0 unless given
            bg, ink = 0xF, int(r['ink'] or '0', 16)
        else:
            bg, ink = counts[0][0], int(r['ink'], 16) if r.get('ink') else counts[1][0]
        if r.get('art'):  # hand-drawn pixels (src/gfx/art/NAME.png, dark = ink) where no font fits
            art = Image.open(REPO / 'src' / 'gfx' / 'art' / f"{r['art']}.png").convert('L')
            assert art.size == (w, h), f"{r['art']}.png must be {w}x{h}"
            cell = [[art.getpixel((i, j)) < 128 for i in range(w)] for j in range(h)]
        else:
            cell = render(font, r['en'], w, h, int(r.get('scale') or 1), int(r.get('fit') or 0), r.get('style') or 'bold')
        new = [[ink if v else bg for v in row] for row in cell]
        if r.get('outline'):
            edge = int(r['outline'], 16)
            for j in range(h):
                for i in range(w):
                    if not cell[j][i] and any(cell[jj][ii] for jj in range(max(0, j - 1), min(h, j + 2))
                                              for ii in range(max(0, i - 1), min(w, i + 2))):
                        new[j][i] = edge
        half = h // 2
        origins = set()
        if r['jp'] == '-':
            img = blocks[b]
            for j in range(h):
                img[y + j][x:x + w] = new[j]
            report.append(f"new cell {x},{y} in {b:06X}: {r['en']}")
            continue
        for o, img in orig.items():
            full = {(o, hx, hy, 0, h) for hx, hy in find_all(img, src)}
            if not full:  # a clipped copy: only the rows that matched; never where the whole cell is (教室 recurs)
                me = (b, x, y, w, h)
                full |= {(o, hx, hy, 0, half) for hx, hy in find_all(img, src[:half])
                         if not inside(o, hx, hy, w, half, me)}
                full |= {(o, hx, hy - half, half, h) for hx, hy in find_all(img, src[half:])
                         if not inside(o, hx, hy, w, h - half, me)}
                # cut by the block's own edge: the cell's top rows at the bottom of the block, or its bottom rows at
                # the top (the food atlas copy at 16FE58 ends 8 rows into a row of dishes)
                H = len(img)
                for k in range(4, h):
                    if any(v != bg for row in src[:k] for v in row):
                        full |= {(o, hx, H - k, 0, k) for hx, _ in find_all(img[H - k:], src[:k])}
                    if any(v != bg for row in src[h - k:] for v in row):
                        full |= {(o, hx, k - h, h - k, h) for hx, _ in find_all(img[:k], src[h - k:])}
            origins |= full
        hits = len(origins)
        for o, hx, hy, j0, j1 in origins:
            img, old = blocks[o], orig[o]
            for j in range(j0, j1):
                if 0 <= hy + j < len(img):
                    for i in range(w):
                        if old[hy + j][hx + i] == src[j][i]:
                            img[hy + j][hx + i] = new[j][i]
        report.append(f"{r['jp']} -> {r['en']}: {hits} cop{'y' if hits == 1 else 'ies'}")
        if not hits:
            raise SystemExit(f'cell not found: {r}')
    for o, img in blocks.items():
        if img != orig[o]:
            dt0.write(data, o, img)
    return report + buttons.apply(data, pristine, font, render)


def main() -> None:
    out = Path(sys.argv[1]) if len(sys.argv) > 1 else REPO / 'build' / 'gfx'
    out.mkdir(parents=True, exist_ok=True)
    src = (REPO / 'build' / 'disc' / 'PM.DT0').read_bytes()
    data = bytearray(src)
    print('\n'.join(apply(data)))
    for b in dt0.blocks(src):
        before, after = dt0.read(src, b['offset']), dt0.read(bytes(data), b['offset'])
        if before != after:
            w, h = len(before[0]), len(before)
            im = Image.new('P', (w * 2 + 4, h))
            im.putpalette([v for i in range(16) for v in (255 - i * 17,) * 3])
            for yy in range(h):
                for xx in range(w):
                    im.putpixel((xx, yy), before[yy][xx])
                    im.putpixel((w + 4 + xx, yy), after[yy][xx])
            path = out / f"labels-{b['offset']:06X}.png"
            im.resize((im.width * 2, h * 2), Image.NEAREST).save(path)
            print('->', path.relative_to(REPO))


if __name__ == '__main__':
    main()
