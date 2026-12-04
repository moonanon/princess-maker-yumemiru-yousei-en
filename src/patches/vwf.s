# Variable-width English text for PM3.EXE (MIPS I, little endian; reference/FINDINGS.md "Text placement").
#
# The draw function (80058B78) renders one character into a cell buffer and returns 8 (one byte) or 16 (Shift-JIS);
# the dialogue caller (call at 80054A8C) uploads the cell at its cursor and advances by that width in 4-pixel VRAM
# words. The return value must stay 8/16 because the caller also advances the text pointer by it. So this replaces the
# single-byte path with one that draws the glyph at a sub-word pixel phase, merged with the pixels the previous letter
# left in the current word, and leaves the upload width, the cursor advance and the line-length step in globals that
# the three patched caller sites read instead of the returned width.
#
# Only calls from the dialogue caller (return address 80054A94) use the phase; the draw function's other two callers
# get the original fixed 8-pixel cell.

	.set noreorder
	.set noat

	FONT    = 0x801714F4        # 8x16 4bpp glyphs, 64 bytes each, ink nibble 0
	EPILOG  = 0x800590B4        # the draw function's return
	DIALOG  = 0x80054A94        # return address of the dialogue caller's call
	COLBG   = 0x8009C0F8        # low-nibble colour words: background,
	COLINK  = 0x8009C0FC        #                          ink
	HIRAFLG = 0x801173A4
	# state layout (see `state:` below)
	S_PHASE = 0
	S_UPL = 2
	S_ADV = 4
	S_PXA = 6
	S_EXPX = 8
	S_UPLPX = 10       # the cell's row in pixels (upload words * 4): the stride the caller's effect passes read
	S_WIDE = 1         # set by `kanji` for a full-width Latin letter drawn as a half-width one: added to the return, once
	S_TAIL = 12        # bit 2: single bytes >= A6 use the second kana set (+0x60), as the original

	.section .cave, "ax"
ascii:
	lw    $t0, 0x48($fp)            # text pointer
	lw    $s0, 0x4C($fp)            # cell buffer (already filled with FF)
	j     dte                       # a dictionary code becomes one of its letters
	lbu   $t1, 0($t0)               # the byte
ascii_raw:
	lui   $t2, %hi(HIRAFLG)
	lw    $t2, %lo(HIRAFLG)($t2)
	li    $t3, 8                    # glyph advance (default for anything outside the table)
	andi  $t2, $t2, 4
	beqz  $t2, 1f
	sltiu $t4, $t1, 0xA6
	bnez  $t4, 1f
	nop
	addiu $t1, $t1, 0x60
letter:
1:	addiu $t4, $t1, -0x20           # width table covers 0x20..0x7F
	sltiu $t5, $t4, 0x60
	beqz  $t5, 2f
	lui   $t6, %hi(widths)
	addu  $t6, $t6, $t4
	lbu   $t3, %lo(widths)($t6)
2:	sll   $t4, $t1, 6
	lui   $a2, %hi(FONT)
	addiu $a2, $a2, %lo(FONT)
	addu  $a2, $a2, $t4             # a2 = glyph
	lui   $a3, %hi(state)
	addiu $a3, $a3, %lo(state)      # a3 = state
	lw    $t4, 0x40($fp)            # our return address
	lui   $t5, %hi(DIALOG)
	addiu $t5, $t5, %lo(DIALOG)
	li    $t7, 0                    # phase
	li    $t9, 2                    # upload words
	bne   $t4, $t5, draw
	li    $t0, 0                    # t0 = dialogue mode (delay slot)

	lw    $t4, 0x3C($fp)            # the caller's frame pointer
	li    $t0, 1
	lw    $t4, 0x48($t4)            # its text struct
	lhu   $t6, S_EXPX($a3)
	lhu   $t4, 0x18($t4)            # cursor x (VRAM words)
	lbu   $t7, S_PHASE($a3)
	beq   $t4, $t6, 3f              # cursor where the last letter left it: keep the phase
	nop
	li    $t7, 0                    # new line or box: start clean
	sw    $zero, S_TAIL($a3)
	sw    $zero, S_TAIL+4($a3)
	sw    $zero, S_TAIL+8($a3)
	sw    $zero, S_TAIL+12($a3)
3:	addu  $t8, $t7, $t3             # pixels from the word start through this letter
	addiu $t9, $t8, 3
	srl   $t9, $t9, 2               # upload words = ceil
	srl   $v1, $t8, 2               # advance words = floor
	andi  $t8, $t8, 3
	sb    $t8, S_PHASE($a3)
	sh    $t9, S_UPL($a3)
	sll   $t6, $t9, 2
	sh    $t6, S_UPLPX($a3)
	sh    $v1, S_ADV($a3)
	sh    $t3, S_PXA($a3)
	addu  $t4, $t4, $v1
	sh    $t4, S_EXPX($a3)

draw:
	lui   $t2, %hi(COLBG)
	lw    $t2, %lo(COLBG)($t2)
	lui   $t3, %hi(COLINK)
	lw    $t3, %lo(COLINK)($t3)
	li    $t1, 0                    # row
row:
	lw    $t4, 0($a2)               # 8 pixels, nibble k = pixel k
	li    $t5, 0                    # ink bits, bit k = pixel k
	li    $t6, 1
4:	andi  $t8, $t4, 0xF
	bnez  $t8, 5f
	srl   $t4, $t4, 4
	or    $t5, $t5, $t6
5:	sll   $t6, $t6, 1
	andi  $t8, $t6, 0x100
	beqz  $t8, 4b
	nop
	sllv  $t5, $t5, $t7             # shift to the phase
	beqz  $t0, 6f
	addu  $t8, $a3, $t1
	lbu   $t8, S_TAIL($t8)
	nop
	or    $t5, $t5, $t8             # the previous letter's pixels in this word
6:	sll   $t6, $t9, 1               # bytes in this row of the cell
	move  $t8, $t5
7:	andi  $a0, $t8, 1
	bnez  $a0, 8f
	move  $a1, $t3
	move  $a1, $t2
8:	andi  $a0, $t8, 2
	bnez  $a0, 9f
	sll   $v0, $t3, 4
	sll   $v0, $t2, 4
9:	or    $a1, $a1, $v0
	sb    $a1, 0($s0)
	addiu $s0, $s0, 1
	addiu $t6, $t6, -1
	bnez  $t6, 7b
	srl   $t8, $t8, 2
	beqz  $t0, 10f
	sll   $a0, $v1, 2
	srlv  $a0, $t5, $a0             # pixels past the advance carry into the next letter
	addu  $a1, $a3, $t1
	sb    $a0, S_TAIL($a1)
10:	addiu $t1, $t1, 1
	slti  $a0, $t1, 16
	bnez  $a0, row
	addiu $a2, $a2, 4
	lbu   $t0, S_WIDE($a3)          # full-width letter: 16 (dialogue) or 9 (8 px, skip a byte) moves past both bytes
	sb    $zero, S_WIDE($a3)
	j     EPILOG
	addiu $v0, $t0, 8

	.p2align 2
state:
phase:	.byte 0
	.byte 0
upl:	.2byte 2
adv:	.2byte 2
pxa:	.2byte 8
expx:	.2byte 0xFFFF
uplpx:	.2byte 8
tail:	.space 16
widths:
	.include "vwf-widths.s"

	.section .khook, "ax"
	j     kanji
	ori   $v0, $zero, 0x10
	nop

	.section .wide, "ax"
kanji:
	lw    $t4, 0x40($fp)            # the dialogue caller advances by the return; the other two (main-screen name panel,
	lui   $t5, %hi(DIALOG)          # save list) read bit 0 of a return under 16 as "skip one more byte"
	addiu $t5, $t5, %lo(DIALOG)
	li    $t7, 8
	beq   $t4, $t5, 1f
	lw    $t0, 0x48($fp)
	li    $t7, 1
1:	nop
	lbu   $t1, 0($t0)
	li    $t2, 0x82
	bne   $t1, $t2, nope
	lbu   $t1, 1($t0)
	nop
	addiu $t2, $t1, -0x4F           # full-width 0-9 (8250..8259) -> 0-9
	sltiu $t3, $t2, 10
	bnez  $t3, found
	addiu $t6, $t2, 0x30
	addiu $t2, $t1, -0x60           # A-Z (8260..8279)
	sltiu $t3, $t2, 26
	bnez  $t3, found
	addiu $t6, $t2, 0x41
	addiu $t2, $t1, -0x81           # a-z (8281..829A)
	sltiu $t3, $t2, 26
	beqz  $t3, nope
	addiu $t6, $t2, 0x61
found:
	move  $t1, $t6
	lui   $t2, %hi(state)
	addiu $t2, $t2, %lo(state)
	sb    $t7, S_WIDE($t2)
	lw    $s0, 0x4C($fp)            # the cell buffer, rewritten whole by the half-width path
	j     letter
	li    $t3, 8
nope:
	j     plain
	nop

# Kanji: 16 px, whole words; the next English letter starts a fresh word.
	.section .plain, "ax"
plain:
	lui   $a3, %hi(state)
	addiu $a3, $a3, %lo(state)
	sb    $zero, S_PHASE($a3)
	li    $t0, 4
	sh    $t0, S_UPL($a3)
	sh    $t0, S_ADV($a3)
	li    $t0, 16
	sh    $t0, S_PXA($a3)
	sh    $t0, S_UPLPX($a3)
	li    $t0, -1
	j     EPILOG
	sh    $t0, S_EXPX($a3)

# The dialogue caller reads the globals instead of the returned width. Its two effect passes on the cell (flag 0x10 at
# 80055580, the card's drop shadow, flag 0x10000 at 800590CC) index pixels as y * width + x, so they get the cell's
# real row length, not the returned 8/16.
	.section .fx1, "ax"             # was: lw v1,0x30(fp) / nop / andi v0,v1,0xf8
	lui   $v0, %hi(uplpx)
	lhu   $v0, %lo(uplpx)($v0)
	nop
	.section .fx2, "ax"             # was: lw a2,0x30(fp) / jal 800590CC / nop
	lui   $a2, %hi(uplpx)
	jal   0x800590CC
	lhu   $a2, %lo(uplpx)($a2)
	.section .upload, "ax"          # was: lw v1,0x30(fp) / nop / sra v0,v1,2
	lui   $v0, %hi(upl)
	lhu   $v0, %lo(upl)($v0)
	nop
	.section .lsync, "ax"           # was: jal 80085D9C (LoadImage)
	jal   ldsync
	.section .ldsync, "ax"
# LoadImage starts the cell's DMA to VRAM and returns; the next letter is drawn into the same buffer straight away.
# Emulators that time DMA (Beetle PSX, PCSX ReARMed, SwanStation) then upload part of the next letter. Wait for DMA2.
ldsync:
	addiu $sp, $sp, -24
	sw    $ra, 16($sp)
	jal   0x80085D9C                # LoadImage(rect, cell)
	nop
	lui   $t0, 0x1F80
1:	lw    $t1, 0x10A8($t0)          # DMA2 (GPU) channel control: bit 24 = busy
	nop
	sll   $t1, $t1, 7
	bltz  $t1, 1b
	nop
	lw    $ra, 16($sp)
	nop                             # load delay
	jr    $ra
	addiu $sp, $sp, 24
	.section .adv, "ax"             # was: lw a1,0x30(fp) / nop / sra a0,a1,2
	lui   $a0, %hi(adv)
	lhu   $a0, %lo(adv)($a0)
	nop
	.section .line, "ax"            # was: lw v1,0x30(fp) / nop / sra v0,v1,1 / move v1,v0 / sll v0,v1,4 (w*8)
	lui   $v0, %hi(pxa)
	lhu   $v0, %lo(pxa)($v0)
	nop
	move  $v1, $v0
	sll   $v0, $v1, 3

# The text loop's top (13 instructions, rewritten in place; only 80054650 is jumped to). It stops typing for this
# frame when the character budget runs out, but not in the middle of a variable ({ESC %}name, window flag 0x100) or a
# dictionary code: the way back from a variable's text and the code's next letter are kept in globals, which another
# window typing at the same time would clobber. The variable or code finishes and the budget goes further below zero.
    .section .loop, "ax"            # was: the same budget test and decrement, without the flag
    lw    $v0, 0x34($fp)            # characters left this frame
    lw    $v1, 0x48($fp)            # the window
    bgez  $v0, 1f
    addiu $v0, $v0, -1              # (delay slot, both paths)
    lw    $t0, 0x2C($v1)            # window flags
    lui   $t1, %hi(didx)
    lbu   $t1, %lo(didx)($t1)       # letters of a dictionary code still to draw
    andi  $t0, $t0, 0x100           # printing a variable
    or    $t0, $t0, $t1
    beqz  $t0, loop_exit
1:  sw    $v0, 0x34($fp)            # (delay slot: the way out stores the spent budget too)
    lw    $v1, 0x20($v1)            # text pointer, for the code that follows
    nop

# Main-screen name panel (8004E9B8..8004EB44) centres each line and sizes its sprite from the name's byte count times
# 8 px. Names are all two-byte characters; a full-width Latin letter now draws 8 px wide, so count it as one.
	.section .nlen, "ax"
name_px8:                          # a0 = name -> its drawn width in 8 px units
	move  $v0, $zero
1:	lbu   $t0, 0($a0)
	lbu   $t1, 1($a0)
	beqz  $t0, 2f
	addiu $a0, $a0, 2
	xori  $t0, $t0, 0x82
	addiu $t1, $t1, -0x4F           # 824F..829A: full-width digits and letters (and the unused gaps)
	sltiu $t1, $t1, 0x4C
	sltiu $t0, $t0, 1
	and   $t1, $t1, $t0
	addiu $v0, $v0, 2
	j     1b
	subu  $v0, $v0, $t1
2:	jr    $ra
	nop
	.section .pan1, "ax"            # was: jal 80076938 (strlen), each
	jal   name_px8
	.section .pan2, "ax"
	jal   name_px8
	.section .pan3, "ax"
	jal   name_px8
	.section .pan4, "ax"
	jal   name_px8

# Name entry setup (8008134C) cleared the page (8010C374: 0 hiragana, 1 katakana, 2 ABC); open on ABC instead.
# Same stores as before, with the repeated lui $at dropped to make room.
	.section .page, "ax"
	lui   $at, 0x8011
	sw    $zero, -0x3c9c($at)
	ori   $v0, $zero, 0x4001
	sw    $v0, -0x3c98($at)
	ori   $v0, $zero, 2
	sw    $v0, -0x3c8c($at)
	sw    $zero, -0x3c80($at)
	nop
	nop

# Name check (80083688): the first loop (800836A4..80083737) refused a name containing one of 14 profanities. Skipping it
# leaves 800836AC..80083737 free, and the word table 800A1E08..800A1E3F and the words 80042A1C..80042A63 and
# 800A9348..800A9387 (nothing else reads them). The second loop (secret names) still runs.
	.section .names, "ax"           # was: sw zero,0x10(fp) / lw v0,0x10(fp)
	j     name_check_rest
	nop

# Dictionary codes (tools/text/dte.py): in dialogue, a byte 0xA0-0xDF (half-width kana, which the English script never
# uses) stands for 2-12 letters. Each call draws one letter; until the last one the window's text pointer is moved back
# a byte, so the caller's usual one-byte advance leaves it on the code. dptr/didx remember which code and which letter
# (the text loop doesn't yield while didx is set). This and the table live in PM.DT0's font, in RAM from start-up:
# glyphs 0xFA-0xFF (`.dte`, never drawn: FA-FC are Shift-JIS lead bytes, FD-FF never occur) and 0x7F (`.dtab`).
	.section .dte, "ax"
dptr:	.word 0                     # the code being expanded
didx:	.byte 0                     # its next letter (0: none in progress)
	.byte 0, 0, 0
dte:
	lw    $t6, 0x40($fp)            # our return address (t1 is still loading)
	addiu $t4, $t1, -0xA0
	sltiu $t5, $t4, 0x40
	beqz  $t5, 1f                   # not a code
	lui   $t5, %hi(DIALOG)
	addiu $t5, $t5, %lo(DIALOG)
	bne   $t6, $t5, 1f              # codes only occur in dialogue
	lui   $a3, %hi(dptr)
	lw    $t7, %lo(dptr)($a3)
	lbu   $t8, %lo(didx)($a3)
	beq   $t7, $t0, 2f              # the code we were on: its next letter
	sw    $t0, %lo(dptr)($a3)
	move  $t8, $zero                # another code: its first letter
2:	lui   $t6, %hi(dict)
	addu  $t6, $t6, $t4
	lbu   $t6, %lo(dict)($t6)       # where the code's letters start
	lui   $t5, %hi(letters)
	addu  $t6, $t6, $t8
	addu  $t6, $t6, $t5
	lbu   $t1, %lo(letters)($t6)    # this letter
	lbu   $t2, %lo(letters+1)($t6)  # the next (0: this is the last)
	addiu $t8, $t8, 1
	beqz  $t2, 3f
	move  $t9, $zero
	lw    $t5, 0x3C($fp)            # not the last: the caller's frame,
	move  $t9, $t8
	lw    $t5, 0x48($t5)            # its window,
	nop
	lw    $t7, 0x20($t5)            # whose text pointer goes back one byte
	nop
	addiu $t7, $t7, -1
	sw    $t7, 0x20($t5)
3:	sb    $t9, %lo(didx)($a3)
	j     letter
	li    $t3, 8
1:	j     ascii_raw
	nop
	.include "dte-table.s"

# Date strip: "Yr1 Feb early" for 1年02月上旬. The month digits' maths (8007B684..B7B4) becomes a lookup: part
# 8009E01C (the month's tens digit, now 16 px wide in tpage 960,256) shows the month's name cell, part 8009E074 shows
# early/late (u, v, w). The ones digit and 月 are hidden (w 0) and the parts re-spaced by EXE_BYTES in tools/build.py.
# Cells: block 024010 rows 216-239, 12 px tall (src/gfx/labels.tsv, u = 128 + x); rows 120-191 of that block are
# overwritten at run time, so nothing new goes there.
	.section .date, "ax"
	lw    $v0, 0x24($fp)            # month, 1-12
	lui   $at, %hi(months - 4)
	sll   $v0, $v0, 2
	addu  $at, $at, $v0
	lhu   $v1, %lo(months - 4)($at)
	lhu   $v0, %lo(months - 2)($at)
	lui   $at, 0x800A
	sw    $v1, -0x1FD4($at)         # 8009E02C: u
	sw    $v0, -0x1FD0($at)         # 8009E030: v
	lui   $v1, 0x8017
	lw    $v1, 0x6FF0($v1)          # phase count: bit 0 is early / late
	nop
	andi  $v1, $v1, 1
	sll   $v1, $v1, 3
	lui   $at, %hi(phases)
	addu  $at, $at, $v1
	lhu   $v0, %lo(phases)($at)
	lhu   $t0, %lo(phases + 2)($at)
	lhu   $t1, %lo(phases + 4)($at)
	lui   $at, 0x800A
	sw    $v0, -0x1F7C($at)         # 8009E084: u
	sw    $t0, -0x1F78($at)         # v
	j     date_done
	sw    $t1, -0x1F74($at)         # w
months:
	.2byte 128, 216
	.2byte 144, 216
	.2byte 160, 216
	.2byte 176, 216
	.2byte 192, 216
	.2byte 208, 216
	.2byte 224, 216
	.2byte 240, 216
	.2byte 128, 228
	.2byte 144, 228
	.2byte 160, 228
	.2byte 176, 228
phases:
	.2byte 192, 228, 32, 0           # early
	.2byte 224, 228, 32, 0           # late

# Menu choice highlight ({ESC ]} at 8005648C): the bar was the item's drawn width, which the narrower English leaves
# short of the window (sized by the old fixed widths). Make it run to the window's text edge (width at +0x08, the text
# loop's 32 px ASCII margin), or the drawn width if that is wider. $2 = this item's record, $4 = cursor x in words.
	.section .hlbar, "ax"
	sll   $3, $4, 2
	lhu   $6, 0x44($2)        # item x
	lw    $5, 0x34($fp)       # window
	subu  $3, $3, $6          # drawn width
	lhu   $7, 0x8($5)         # window width
	addiu $6, $6, 32
	subu  $7, $7, $6          # width - x - margin
	slt   $8, $3, $7
	beqz  $8, 1f
	nop
	move  $3, $7
1:	nop

# Report card stat panel ({ESC k}, handler 80055E50): each entry is its own string ending in {ESC k}. The Japanese filled
# the narrow window one entry per line; the narrower English let the next entry follow on the same line. The game joins
# the entries, so when an {ESC k} has anything but a space, {n} or another code after it (the opening one is followed by
# {ESC f}, the closing one by the next entry) (only the report entries, 07D;
# the lesson panels close with one of those), start a new line. Same flag toggle and
# exit as the original handler.
	.section .kjump, "ax"
	j     k_end_line
	nop
	.section .kline, "ax"
k_end_line:
	lw    $2, 0x34($fp)       # window
	lw    $4, 0x2c($2)
	lui   $3, 1
	xor   $4, $4, $3          # toggle flag 0x10000, as before
	sw    $4, 0x2c($2)
	lw    $5, 0x30($fp)       # string
	lw    $3, 0x10($fp)       # index of the k
	nop
	addu  $5, $5, $3
	lbu   $5, 1($5)
	ori   $6, $zero, 0x20
	beq   $5, $6, 1f          # a space follows (lesson panels): leave the line alone
	ori   $6, $zero, 0x0A
	beq   $5, $6, 1f          # {n} follows: it breaks the line itself
	ori   $6, $zero, 0x1B
	beq   $5, $6, 1f          # a code follows: the region's opening {ESC k}
	nop
	jal   0x80055198          # new line
	move  $4, $2
1:	lw    $3, 0x10($fp)
	nop
	addiu $3, $3, 1
	sw    $3, 0x10($fp)
	j     0x80057CA8
	nop

# Name entry: each typed key's grid entry (12 bytes: key, x, y, label) goes into a pointer list at 800AC0D8, count at
# 80177230, and its label is drawn into VRAM at 0x340 + count * 4 words (16 px slots), with the cursor box on screen at
# 0x90 + count * 16 (and 0xB0 + count * 32 in half pixels at 800802A4). Place each by the widths of the labels before
# it (a one-byte or full-width Latin label is 8 px), so English names type without gaps and kana keep their 16 px slots.
	.section .ne1, "ax"             # delete: was sll v0,v1,2 / addiu v1,v0,0x340
	jal   nx
	nop
	.section .ne2, "ax"             # type: was sll v1,a0,2 / addiu a1,v1,0x340
	jal   nx
	nop
	.section .ne3, "ax"             # delete (second path): the same
	jal   nx
	nop
	.section .ne4, "ax"             # the list at 0xB0 + count * 32 (half pixels): was sll v0,v1,5 / addiu v1,v0,0xB0
	jal   nxbox
	nop
	.section .ne5, "ax"             # cursor box after the name: was sll v0,v1,4 / addiu v1,v0,0x90
	jal   nxcur
	nop
	.section .nx, "ax"
nx:                                 # -> v1 = a1 = VRAM x (words) of the next slot; keeps v0
	lui   $t1, 0x8018
	lw    $t1, -0x4DD0($t1)         # count
	lui   $t2, 0x800B
	addiu $t2, $t2, -0x3F28         # 800AC0D8: the typed entries
	sll   $t1, $t1, 2
	addu  $t1, $t1, $t2             # end of the list
	li    $v1, 0x340
1:	beq   $t2, $t1, 2f
	lw    $t3, 0($t2)
	addiu $t2, $t2, 4
	lw    $t3, 4($t3)               # its label
	nop
	lbu   $t5, 0($t3)
	lbu   $t3, 1($t3)
	sltiu $t6, $t5, 0x80            # a one-byte letter,
	xori  $t5, $t5, 0x82
	sltiu $t5, $t5, 1
	sltiu $t3, $t3, 0x9B
	and   $t3, $t3, $t5             # or full-width 0-9 A-Z a-z (824F-829A), drawn 8 px by .wide:
	or    $t3, $t3, $t6
	addiu $v1, $v1, 4
	sll   $t3, $t3, 1               # 2 words, not 4
	b     1b
	subu  $v1, $v1, $t3
2:	jr    $ra
	move  $a1, $v1
nxcur:                              # -> v1 = cursor box x on screen (pixels)
	move  $t4, $ra
	jal   nx
	nop
	addiu $v1, $v1, -0x340
	sll   $v1, $v1, 2
	jr    $t4
	addiu $v1, $v1, 0x90
nxbox:                              # -> v1 = the same in half pixels, from 0xB0
	move  $t4, $ra
	jal   nx
	nop
	addiu $v1, $v1, -0x340
	sll   $v1, $v1, 3
	jr    $t4
	addiu $v1, $v1, 0xB0
