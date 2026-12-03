"""The main screen's six command buttons (PM.DT0 block 0x20000), redrawn in English.

Two sets of 72x24 ovals, plain and highlighted, in two columns. The block is 128 px wide, so the right column's last
16 px are stored apart (PIECES). Each button is rebuilt from the Talk button's clean ends and a text-free middle,
then lettered; the right column's English has to fit left of the cut (40 px, centred on the oval). Every block that
holds a copy of the buttons is rewritten. Called by labels.apply.
"""

import dt0

BLOCK = 0x20000
W, H = 72, 24
CUT = 128 - W           # columns of a right-hand button inside the block
ENDS = (14, 12)          # columns of the left and right rounded ends taken from the Talk button
TALK_Y = {'plain': 80, 'lit': 152}
INK = {'plain': 5, 'lit': 14}
FILL = 7                # the plain oval's middle
# the lit oval's middle, by row (rows 0-1 and 22-23 are transparent in the ends too)
GLOW = [15, 15, 14, 12, 8, 2, 1] + [5] * 10 + [1, 2, 3, 10, 14, 15, 15]
BUTTONS = [('Schedule', 0, 0), ('Start', 1, 0), ('Shop', 0, 1), ('Outfit', 1, 1), ('Talk', 0, 2), ('Status', 1, 2)]
ROW_Y = {'plain': 32, 'lit': 104}
# (set, row) -> where the right column's last 16 px of that button are
PIECES = {('plain', 0): (16, 176), ('plain', 1): (0, 200), ('plain', 2): (0, 176),
          ('lit', 0): (32, 176), ('lit', 1): (16, 200), ('lit', 2): (32, 200)}


def blank(img: list[list[int]], kind: str) -> list[list[int]]:
    """A button without text."""
    talk = [row[:W] for row in img[TALK_Y[kind]:TALK_Y[kind] + H]]
    out = [r[:] for r in talk]
    for y in range(H):
        middle = (FILL if 2 <= y <= 21 else None) if kind == 'plain' else GLOW[y]
        if middle is not None:
            out[y][ENDS[0]:W - ENDS[1]] = [middle] * (W - sum(ENDS))
    return out


def draw(img: list[list[int]], font, render) -> list[list[int]]:
    out = [r[:] for r in img]
    for kind in ('plain', 'lit'):
        base = blank(img, kind)
        for text, col, row in BUTTONS:
            cell = render(font, text, W, H, 1, 40 if col else 56, 'bold')
            new = [[INK[kind] if cell[y][x] else base[y][x] for x in range(W)] for y in range(H)]
            y0 = ROW_Y[kind] + row * H
            seen = CUT if col else W
            for y in range(H):
                out[y0 + y][col * W:col * W + seen] = new[y][:seen]
            if col:
                px, py = PIECES[kind, row]
                for y in range(H):
                    out[py + y][px:px + W - CUT] = new[y][CUT:]
    return out


def apply(data: bytearray, orig: bytes, font, render) -> list[str]:
    source = dt0.read(orig, BLOCK)
    new = draw(source, font, render)
    n = 0
    for b in dt0.blocks(orig):
        old = dt0.read(orig, b['offset'])
        if len(old) != len(source) or len(old[0]) != len(source[0]) or old[32:176] != source[32:176]:
            continue
        img = dt0.read(bytes(data), b['offset'])
        for y in range(32, 224):
            for x in range(len(img[0])):
                if new[y][x] != source[y][x]:
                    img[y][x] = new[y][x]
        dt0.write(data, b['offset'], img)
        n += 1
    if not n:
        raise SystemExit('command buttons: block not found')
    return [f'command buttons: {n} cop{"y" if n == 1 else "ies"}']
