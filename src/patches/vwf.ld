/* Each output section is one patch site in PM3.EXE (RAM addresses; file offset = addr - 0x80040000 + 0x800), in
   address order, except .dtab and .dte, which go into PM.DT0's font (loaded at 801714F4, glyph 0 = 64 bytes each). tools/build.py checks every section against the bytes it replaces. */
name_check_rest = 0x8008373C;        /* the name check's second list (secret names) */
loop_exit = 0x80054E2C;
date_done = 0x8007B7B8;             /* the date strip routine after its month and phase parts */              /* the text loop's way out for this frame */
SECTIONS
{
  .plain  0x80042A1C : { *(.plain) }   /* kanji path (the old profanity words, 72 bytes) */
  .pan1   0x8004EA34 : { *(.pan1) }    /* name panel: line 1 centring */
  .pan2   0x8004EA6C : { *(.pan2) }    /* line 1 sprite width */
  .pan3   0x8004EAFC : { *(.pan3) }    /* line 2 centring */
  .pan4   0x8004EB34 : { *(.pan4) }    /* line 2 sprite width */
  .loop   0x80054650 : { *(.loop) }    /* the text loop's budget test (13) */
  .fx1    0x80054A98 : { *(.fx1) }     /* caller: width for the flag 0x10 pass (3) */
  .fx2    0x80054AC0 : { *(.fx2) }     /* caller: width for the drop shadow pass (3) */
  .upload 0x80054B18 : { *(.upload) }  /* caller: LoadImage width (3 instructions) */
  .lsync  0x80054B3C : { *(.lsync) }   /* caller: its LoadImage call, to .ldsync (1) */
  .adv    0x80054B4C : { *(.adv) }     /* caller: cursor advance (3) */
  .line   0x80054B8C : { *(.line) }    /* caller: line-length counter (5) */
  .kjump  0x80055E50 : { *(.kjump) }   /* {ESC k} handler: to .kline (2) */
  .hlbar  0x800564D0 : { *(.hlbar) }   /* {ESC ]}: menu highlight width (12) */
  .cave   0x80058C78 : { *(.cave) }    /* the draw function's single-byte path, up to 80058EC8 */
  .khook  0x800590A8 : { *(.khook) }   /* the kanji path's return (3) */
  .date   0x8007B684 : { *(.date) }    /* date strip: month and phase cells by table (77 instructions) */
  .kline  0x8007B724 : { *(.kline) }   /* report panel line break (the date routine's freed tail) */
  .ne4    0x800802A4 : { *(.ne4) }     /* name entry: cursor box x (2) */
  .page   0x800813C4 : { *(.page) }    /* name entry opens on the ABC page (9) */
  .ne5    0x80081914 : { *(.ne5) }     /* name entry: cursor box x (2) */
  .ne1    0x80082278 : { *(.ne1) }     /* name entry: delete, slot x (2) */
  .ne2    0x80082360 : { *(.ne2) }     /* name entry: type, slot x (2) */
  .ne3    0x8008245C : { *(.ne3) }     /* name entry: delete (second path), slot x (2) */
  .names  0x800836A4 : { *(.names) }   /* name check: skips the profanity loop (2) */
  .wide   0x800836AC : { *(.wide) }    /* kanji hook: full-width Latin drawn half-width (the old profanity loop, 140 bytes) */
  .ldsync 0x800A1E08 : { *(.ldsync) }  /* LoadImage, then wait for its DMA (freed profanity words, 56 bytes) */
  .nlen   0x800A9348 : { *(.nlen) }    /* name width for the panel (freed profanity words, 64 bytes) */
  .dtab   0x801734B4 : { *(.dtab) }    /* PM.DT0 font, glyph 0x7F: dictionary offsets (64 bytes) */
  .nx     0x801752B4 : { *(.nx) }      /* PM.DT0 font, glyphs 0xF7-0xF9: name entry slot x (192 bytes) */
  .dte    0x80175374 : { *(.dte) }     /* PM.DT0 font, glyphs 0xFA-0xFF: dictionary decoder and letters (384 bytes) */
  /DISCARD/ : { *(.text) *(.data) *(.bss) *(.MIPS.abiflags) *(.reginfo) *(.pdr) }
}
