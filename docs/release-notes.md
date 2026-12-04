# Princess Maker: Yumemiru Yousei, English patch

One xdelta patch. Apply it to **Track 1** of your own dump of *Princess Maker - Yumemiru Yousei (Japan)*:
*Princess Maker - Yumemiru Yousei (Japan) (Track 1).bin*, 435,703,296 bytes, md5 `50a5a6ee60075e34ae02744db3de085b`.
Use xdelta3 (`xdelta3 -d -s original.bin princess-maker-yumemiru-yousei-en.xdelta patched.bin`) or a patcher such as
Delta Patcher or Rom Patcher JS. Keep the original Track 2 (audio) and point the `.cue` sheet at the patched Track 1.

## What's in it

- The whole script in English: the opening, every lesson and job, the events, your daughter's talks, the report card
  and all of the endings.
- A variable-width English font with word wrap, and the menus, lesson and job cards and other picture text redrawn in
  English. Menu highlight bars stretch to fit the English menus.

## What's new in v1.2

- Letters no longer get garbled in PCSX ReARMed, Beetle PSX and SwanStation (RetroArch). Each letter's upload to
  video memory now finishes before the next one is drawn (issue #2).
- English lines use the full width of the speech bubbles, the Faery Queen's dream and the save screen instead of
  stopping well short of the right edge.
- English names type without gaps on the name-entry screen (kana keep their full-width spacing).

## What's new in v1.1

- The seasonal report card's "Stat changes" panel shows one stat per line instead of running them together.
- A speech bubble could lose its last letter ("Is that the Queen's voice?").

## Known issues

- This is the first release: the text is still being play-tested. Please report overflowing boxes, leftover Japanese
  and awkward lines in the issues.
- The developers' debug menu (not reachable in normal play) is only partly in English.
