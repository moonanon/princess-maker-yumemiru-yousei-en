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

## Known issues

- This is the first release: the text is still being play-tested. Please report overflowing boxes, leftover Japanese
  and awkward lines in the issues.
- The "Stat changes" panel on the seasonal report card runs its entries together (the labels are narrower in English
  than the Japanese layout expects). The numbers are all there; the full stats are on the Status screen.
- Rarely, a speech bubble drops or garbles its last letter (seen once on "Is that the Queen's voice?").
- The developers' debug menu (not reachable in normal play) is only partly in English.
