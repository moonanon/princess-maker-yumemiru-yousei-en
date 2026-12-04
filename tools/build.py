#!/usr/bin/env python3
"""Build the patched disc: build/Princess Maker - Yumemiru Yousei (English).cue + its Track 1 bin.

    /usr/bin/python3 -I tools/build.py

Steps: extract PM3.EXE, PM.DT0 and PM.EVX from the original Track 1 (roms/), put the English letters (src/font/en-vwf.png, the
font shared with Legend of Another World) into PM.DT0's 8x16 font, the English picture labels into its atlases
(tools/gfx/labels.py), assemble src/patches/vwf.s with clang/ld.lld
(each section is one patch site, sized by the bytes it replaces), put the English script into PM.EVX
(tools/text/insert.py; prose compressed with tools/text/dte.py's dictionary, whose decoder and table go into
PM.DT0's font), check that every string still reads back through its references (tools/text/check.py), write the files back into a copy of the bin at
their own sectors (they keep their size) with EDC/ECC recomputed. Needs Pillow, clang and ld.lld (LLVM).
"""

import os
import json
import shutil
import struct
import subprocess
import sys
from pathlib import Path

from PIL import Image

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / 'tools' / 'disc'))
from iso import BIN, Disc  # noqa: E402
from sector import fix_mode2_form1  # noqa: E402
sys.path.insert(0, str(REPO / 'tools' / 'text'))
from insert import dictionary, encode, insert, wrap  # noqa: E402
import exe_text  # noqa: E402
import dte  # noqa: E402
from check import check  # noqa: E402
sys.path.insert(0, str(REPO / 'tools' / 'gfx'))
import labels  # noqa: E402

BUILD = REPO / 'build'
NAME = 'Princess Maker - Yumemiru Yousei (English)'
TRACK2 = REPO / 'roms' / 'Princess Maker - Yumemiru Yousei (Japan) (Track 2).bin'
# clang, ld.lld, llvm-objcopy, llvm-readelf: from $LLVM_BIN, else wherever ld.lld is on the PATH
LLVM = Path(os.environ.get('LLVM_BIN') or Path(shutil.which('ld.lld') or 'ld.lld').parent)
EXE_BASE = 0x80040000 - 0x800
# Name-entry buttons: RAM address -> (Japanese, English). The English plus its NUL must fit the Japanese's 4-byte slot.
EXE_STRINGS = {
    0x800A8954: ('決定', 'OK'),
    0x800A895C: ('もどる', 'Back'),
    0x800A8964: ('\uff76\uff80\uff76\uff85', 'Kana'),
    0x800A896C: ('英', 'ABC'),
    0x800A8D4C: ('\x1b:\uff8b\uff97\uff76\uff9e\uff85', 'Hira'),
    # money header: cash / profit / balance, one per line
    # the intro's birthday picker: the digits are drawn over the spaces, 月 and 日 are two bytes each
    0x80042A64: ('  月  日', '  /     '),
    0x80042A70: ('%2d月%2d', '%2d/%2d'),  # the picker's digits, printed over the line above
    # save list row: age, phase count, blood type
    0x80040350: ('%2d歳(%3d) %s', '%2dy(%3d) %s'),
    # save screen: the free slot's menu line (slot number printed by %1d)
    0x80040384: (' \x1b[1%1d新規に保存\x1b]\n', ' \x1b[1%1dNew save\x1b]\n'),
    # memory card title (sprintf at 80044894 into 800FFF68, copied to 8016CDCC); full-width, as the BIOS shows it
    0x800401DC: ('プリンセスメーカー「%s（%sフェーズ）」の記憶', 'ＰＲＩＮＣＥＳＳ　ＭＡＫＥＲ「%s（%s）」'),
    # the kitten's name ({ESC %}neko), copied into the game's variables at a new game (800743BC)
    0x80041D74: ('ホワイト', 'Snowy'),
    # blood type: {ESC %}blood prints the letters (800A8024..) through this format
    0x800A83E8: ('%s型', '%s'),
    0x800424A4: ('持金\n\x1b:\uff93\uff73\uff79 \x1b:\n残高', 'Cash\nProfit\nBalance'),
}
# Strings that move: (region start, region end, [(pointer word, Japanese address, Japanese, English)]). The region is
# the old strings' bytes (and padding nobody points into); the English is packed into it and each pointer repointed.
# Occupations (the father's job, printed by {ESC %}mibun), pointer table 8009C110.
EXE_PACKED = [
    (0x80040715, 0x8004073C, [(0x8009C11C, 0x80040724, '没落貴族', 'Fallen Noble'),
                              (0x8009C124, 0x800A8038, '風来坊', 'Free Spirit'),
                              (0x8009C120, 0x80040718, '引退騎士', 'Knight'),
                              (0x8009C118, 0x80040730, '旅の僧侶', 'Priest')]),
    (0x800A8038, 0x800A8050, [(0x8009C110, 0x800A8048, '商人', 'Merchant'),
                              (0x8009C114, 0x800A8040, '旅芸人', 'Performer')]),
    exe_text.ACTIVITIES, exe_text.ITEMS, exe_text.PLACES,
]
EXE_STRINGS.update(exe_text.REASON_FORMATS)


def exe_bytes(en: str) -> bytes:
    """A moved string as the game's bytes: a help text (a sentence) word-wrapped to the help window, at most 2 lines."""
    if ' ' in en and len(en) > 24:
        en = wrap(en, exe_text.DESC_PX)
        assert en.count('{n}') <= 1, ('more than 2 lines', en)
    return encode(en)
# single bytes: name-entry button x (8 px columns); "ABC" is wider than 英, so the button after it moves right as on
# the ABC page
EXE_BYTES = {0x800A1286: (0x0E, 0x10), 0x800A16B2: (0x0E, 0x10),
             # text loop: room kept at a line's end before a single-byte letter (32 px, for a 16 px kanji); ours are <= 8
             0x80054C64: (0x20, 0x08),
             # date strip parts (x; tpage y high byte; w), see .date in vwf.s: Yr 120, year 136, month 148, phase 168
             0x8009E0CC: (136, 120), 0x8009DFF0: (128, 136),
             0x8009E01C: (152, 148), 0x8009E029: (0, 1), 0x8009E034: (8, 16),
             0x8009E060: (8, 0), 0x8009E0B8: (16, 0),
             0x8009E074: (182, 168), 0x8009E081: (0, 1),
             # both 12 px tall, 2 px lower
             0x8009E020: (5, 7), 0x8009E038: (16, 12), 0x8009E078: (5, 7), 0x8009E090: (16, 12),
             # age line (Select on the schedule screen): "mo" sits centred in the old 24 px ヶ月 cell
             0x8009E1D4: (176, 172)}

# patch site -> bytes it may use (the code it replaces)
SITES = {'.loop': 0x80054684 - 0x80054650, '.cave': 0x80058EC8 - 0x80058C78, '.khook': 12, '.hlbar': 48, '.fx1': 12, '.fx2': 12, '.upload': 12, '.lsync': 4, '.adv': 12, '.ldsync': 56, '.line': 20, '.page': 36, '.names': 8, '.wide': 0x8C, '.plain': 72, '.nlen': 64, '.pan1': 4, '.pan2': 4, '.pan3': 4, '.pan4': 4,
         '.date': 160, '.kline': 0x8007B7B8 - 0x8007B724, '.kjump': 8, '.dtab': 64, '.dte': 384,
         '.ne1': 8, '.ne2': 8, '.ne3': 8, '.ne4': 8, '.ne5': 8, '.nx': 192}
# sections that go into PM.DT0's font (in RAM from 801714F4, glyph 0x20 at file offset 0x10) instead of PM3.EXE
FONT_RAM = 0x801714F4
DT0_SECTIONS = {'.dtab', '.dte', '.nx'}


def font(dt0: bytearray) -> None:
    """English letters 0x20-0x7F into PM.DT0 (glyph 0x20 at offset 0x10, 64 bytes each, nibble per pixel, low nibble
    first, ink 0, background F); writes the width table for vwf.s."""
    meta = json.loads((REPO / 'src' / 'font' / 'en-vwf.json').read_text())
    img = Image.open(REPO / 'src' / 'font' / 'en-vwf.png').convert('L')
    cw, ch = meta['cell']
    widths = []
    for c in range(0x20, 0x80):
        i = c - meta['first']
        cx, cy = (i % 16) * cw, (i // 16) * ch
        glyph = bytearray()
        for y in range(16):
            for x in range(0, 8, 2):
                lo = 0 if img.getpixel((cx + x, cy + y)) < 128 else 15
                hi = 0 if img.getpixel((cx + x + 1, cy + y)) < 128 else 15
                glyph.append(lo | hi << 4)
        off = 0x10 + (c - 0x20) * 64
        dt0[off:off + 64] = glyph
        widths.append(meta['widths'].get(chr(c), 8))
    (BUILD / 'vwf-widths.s').write_text(''.join(f'\t.byte {w}\n' for w in widths))


def assemble() -> dict[str, tuple[int, bytes]]:
    obj, elf = BUILD / 'vwf.o', BUILD / 'vwf.elf'
    subprocess.run([LLVM / 'clang', '--target=mipsel-unknown-elf', '-march=mips1', '-mno-abicalls', '-fno-pic',
                    '-c', REPO / 'src' / 'patches' / 'vwf.s', '-I', BUILD, '-o', obj], check=True)
    subprocess.run([LLVM / 'ld.lld', '-T', REPO / 'src' / 'patches' / 'vwf.ld', obj, '-o', elf], check=True)
    out = {}
    for sect, limit in SITES.items():
        b = BUILD / f'vwf{sect}.bin'
        subprocess.run([LLVM / 'llvm-objcopy', '-O', 'binary', f'--only-section={sect}', elf, b], check=True)
        data = b.read_bytes()
        addr = int(subprocess.run([LLVM / 'llvm-readelf', '-S', '-W', elf], capture_output=True, text=True,
                                  check=True).stdout.split(f' {sect} ')[1].split()[1], 16)
        if len(data) > limit:
            raise SystemExit(f'{sect}: {len(data)} bytes, room for {limit}')
        out[sect] = (addr, data)
        print(f'{sect:8s} {addr:08X} {len(data):4d}/{limit} bytes')
    return out


def write_files(disc: Disc, bin_path: Path, files: dict[str, bytes]) -> None:
    where = {path: (lba, size) for lba, size, path in disc.walk()}
    with open(bin_path, 'r+b') as f:
        for path, data in files.items():
            lba, size = where[path]
            if len(data) != size:
                raise SystemExit(f'{path}: {len(data)} bytes, the disc has room for {size}')
            for n in range(0, size, 2048):
                f.seek((lba + n // 2048) * 2352)
                s = bytearray(f.read(2352))
                chunk = data[n:n + 2048]
                s[24:24 + len(chunk)] = chunk
                fix_mode2_form1(s)
                f.seek((lba + n // 2048) * 2352)
                f.write(s)


def main() -> None:
    BUILD.mkdir(exist_ok=True)
    disc = Disc(BIN)
    exe = bytearray(disc.read(*next((l, s) for l, s, p in disc.walk() if p == 'PM3.EXE')))
    dt0 = bytearray(disc.read(*next((l, s) for l, s, p in disc.walk() if p == 'PM.DT0')))
    font(dt0)
    labels.apply(dt0)
    evx = disc.read(*next((l, s) for l, s, p in disc.walk() if p == 'PM.EVX'))
    english = json.loads((REPO / 'src' / 'text' / 'script-en.json').read_text())
    original_evx = evx
    table = dictionary(english)
    (BUILD / 'dte-table.s').write_text(dte.asm(table))
    evx, report = insert(evx, english, table)
    print('\n'.join(report))
    print(f'dictionary: {len(table)} codes, {sum(len(t) + 1 for t in table)} bytes of letters')
    problems, n_strings, n_refs = check(original_evx, evx, english, table)
    if problems:
        raise SystemExit('script check failed:\n' + '\n'.join(problems[:50]) + f'\n{len(problems)} problems')
    print(f'script check: {n_strings} strings, {n_refs} references, no problems')
    for sect, (addr, data) in assemble().items():
        if sect in DT0_SECTIONS:
            off = 0x10 + addr - (FONT_RAM + 0x20 * 64)
            dt0[off:off + len(data)] = data
            continue
        off = addr - EXE_BASE
        exe[off:off + len(data)] = data
    for addr, (jp, en) in EXE_STRINGS.items():
        off = addr - EXE_BASE
        assert exe[off:off + len(jp.encode('cp932'))] == jp.encode('cp932'), hex(addr)
        room = (len(jp.encode('cp932')) + 4) & ~3  # the string and its NULs, to the next word
        data = en.encode('ascii' if en.isascii() else 'cp932')  # full-width English (the card title) is Shift-JIS
        assert len(data) < room, (en, room)
        exe[off:off + room] = data.ljust(room, b'\0')
    for _, _, strings in EXE_PACKED:  # check every Japanese string first: regions may hold each other's old strings
        for ptr, at, jp, _ in strings:
            assert exe[at - EXE_BASE:at - EXE_BASE + len(jp.encode('cp932')) + 1] == jp.encode('cp932') + b'\0', jp
            assert struct.unpack_from('<I', exe, ptr - EXE_BASE)[0] == at, hex(ptr)
    for start, end, strings in EXE_PACKED:
        blob = b''.join(exe_bytes(en) + b'\0' for *_, en in strings)
        assert len(blob) <= end - start, (hex(start), len(blob), end - start)
        exe[start - EXE_BASE:end - EXE_BASE] = blob.ljust(end - start, b'\0')
        at = start
        for ptr, old, _, en in strings:
            struct.pack_into('<I', exe, ptr - EXE_BASE, at)
            for extra, target in exe_text.EXTRA_POINTERS.items():
                if target == old:
                    struct.pack_into('<I', exe, extra - EXE_BASE, at)
            at += len(exe_bytes(en)) + 1
    for addr, (jp, en) in EXE_BYTES.items():
        assert exe[addr - EXE_BASE] == jp, hex(addr)
        exe[addr - EXE_BASE] = en
    out = BUILD / f'{NAME} (Track 1).bin'
    new = BUILD / 'track1.new'  # swapped in whole, so an emulator holding the old disc keeps reading it
    shutil.copyfile(BIN, new)
    write_files(disc, new, {'PM3.EXE': bytes(exe), 'PM.DT0': bytes(dt0), 'PM.EVX': evx})
    new.replace(out)
    track2 = BUILD / f'{NAME} (Track 2).bin'
    if not track2.exists():
        track2.symlink_to(TRACK2)
    (BUILD / f'{NAME}.cue').write_text(
        f'FILE "{out.name}" BINARY\n  TRACK 01 MODE2/2352\n    INDEX 01 00:00:00\n'
        f'FILE "{track2.name}" BINARY\n  TRACK 02 AUDIO\n    INDEX 00 00:00:00\n    INDEX 01 00:02:00\n')
    print(f'-> build/{NAME}.cue')


if __name__ == '__main__':
    main()
