# Princess Maker: Yumemiru Yousei, English Patch

An English translation patch for *Princess Maker: Yumemiru Yousei* (*Faery Tales Come True*), the 1997 PlayStation
game in the Princess Maker series.

*Princess Maker 3* tends to get written off as a step down after *Princess Maker 2*. PM3 infamously drops 
PM2's RPG adventure mode, and its heroine, with her generous forehead, reads as added insult to injury.

That reputation is unfair. Lisa, the daughter this time around, has a presence that the earlier girls don't. 
She has moods where she can become conceited, stingy with money, flirtatious, delinquent, etc. She goes through
phases as she grows from a little girl into a young woman, she is snarky one day and endearing the next, and the
game is full of small moments that endear you to her: fishing for compliments, or sulking when you won't buy her a teddy bear. 
The game puts raising her front and centre, and the actual "daughter simulation" of PM3 is surprisingly well done. 
Because she is a faery who was only given a few years in the human world, the story is quietly heading somewhere bittersweet 
the whole time. More than any other Princess Maker, this one makes you feel like a father raising a daughter as 
opposed to just managing stats.

Born from the morning dew, a young faery wished for one thing: to become a human princess. The Faery Queen granted it,
in her own way. She made the girl a human child of ten and gave her to you, an ordinary father with a modest house and
a thin purse, with a fussy little faery named Flutter to help. For eight years, from ten to eighteen, you choose her
lessons, her jobs and her free time, half a month at a time. How you raise her decides who she becomes: a princess,
a queen, a knight, a painter, a demon's bride, a faery again, or one of dozens of other endings.

This repository holds the patch and its source: the patch code, the English script, the English font and the tools to
build it. It does not contain the game.

**This is a work in progress.** The whole script is in English and the game plays through in English, but the text is
still being polished and play-tested, and a few screens may still show Japanese text or layout glitches. Bug reports
and awkward lines are welcome in the issues.

## Screenshots

| | |
| --- | --- |
| ![Flutter asks whether to run the schedule](docs/screenshots/execute-schedule.png) | ![The class grid](docs/screenshots/classes.png) |
| ![Mrs. Rose, who hires a tutor](docs/screenshots/mrs-rose.png) | ![A visit from the imp](docs/screenshots/imp.png) |
| ![The King, in a princess ending](docs/screenshots/the-king.png) | ![The Faery Queen, in the opening dream](docs/screenshots/faery-queen.png) |

### A few lines

> **Flutter:** Nice to meet you! I'm Flutter, a faery. I've come at the Faery Queen's command.

> **Kirkland, the dojo master:** Welcome to my dojo. I am Kirkland, master of this hall.

> **Torayan, the imp:** Why would a faery go and become a human? Beats me.

> **The Rabbit Prince:** Thank you, thank you! I'll make you so hoppy!\
> **Your daughter:** You mean "happy." Maybe I'm a little worried after all...

> **Your daughter, at the farm:** Princess dream in ruins, I polish the hoe and stare at my hands...

> **Your daughter:** Father, we're an old family. Won't we have some rare paintings and sculptures?

> **The Faery Queen:** I now grant you a child. She is a girl who dreams, born of the morning dew, a maiden whose
> dreams are pure. Make this child's dreams come true with your own strength. And dream them alongside her.

### Flutter/Uzu

The faery who keeps your house (this game's Cube) is named Uzu (ウズ), from *uzu-uzu*, a Japanese mimetic word (like
*kira-kira* for sparkling) for an itchy, can't-sit-still eagerness to get going. In this patch she is **Flutter**,
as in a heart all aflutter. She refers to herself in the third person by name ("Flutter's so worried!") and calls
you Master.

## How to play (Spoilers!)

Underneath the cute art this is a stat-raising game, and it rewards focus over doing a little of everything.

**The loop.** Each half-month you set her **Schedule**: a class (Studies, Martial Arts, Dance, Cooking, Music,
Painting, Etiquette, Church, Fasting), a job (more unlock as she grows), or rest. **Start** runs it. Classes cost
Gold and raise stats; jobs earn the Gold that pays for classes. **Shop**, **Outfit**, **Talk** and **Status** sit on
the same menu, and **Status** is also where you save.

**Watch her mood.** After every activity the game rechecks her attitude from her stats, and it changes how she talks
and works:

- **Sick** when Stress catches up with both Stamina and Willpower. Her schedule turns into a hospital stay (costs Gold)
  or rest at home until she recovers. Give her free time and vacations before it gets that far.
- **Delinquent** when Valor and Stamina far outweigh her Morality and Grace.
- **Conceited** when Grace and Pride outweigh Morality and Temperance.
- **Money-minded** when the family is broke and her Pride is low.
- **Flirtatious** when her Charm outruns her Morality and Pride.

**The ending** looks mostly at the class she took most, the jobs she did most, her stats and a few events along the
way. **[ENDINGS.md](ENDINGS.md)** lists every ending and what leads to it, read from the game's own code. Be warned:
finding out what she becomes without the rules is half the fun, so consider saving it for after your first
playthrough.

**You will get it wrong**, and that's part of it. Save often and try again.

## The patch

Download the xdelta patch from the [latest release](https://github.com/moonanon/princess-maker-yumemiru-yousei-en/releases/latest)
and apply it to **Track 1** of your own dump of *Princess Maker - Yumemiru Yousei (Japan)*, with xdelta3 or a patcher
such as Delta Patcher or Rom Patcher JS:
*Princess Maker - Yumemiru Yousei (Japan) (Track 1).bin*, 435,703,296 bytes, md5 `50a5a6ee60075e34ae02744db3de085b`.

Track 2 (the audio track) is unchanged: keep it next to the patched Track 1 and point the `.cue` sheet at both.

## The translation

The script is localized rather than translated word for word, in the same house style as my
[*Legend of Another World* patch](https://github.com/moonanon/princess-maker-another-world-en): natural dialogue, each
character's own voice, warm and full sentences rather than clipped ones, and short menu words, while keeping the
meaning, the jokes and the tone of the Japanese. The fairy-tale parts (the Faery Queen, the endings) keep a storybook
diction; Torayan the imp speaks in a slangy drawl for his Kansai dialect; your daughter calls you Father. The text is
drawn in a new variable-width font, and the lesson and job cards, menus and other text drawn as pictures are redrawn
in English.

### AI disclosure

AI was used to make this translation. Local machine-translation models produced first drafts, and Claude (Anthropic)
translated and reviewed every line against the Japanese so it reads naturally and fits the game's text boxes, tone and
characters. Claude also helped with the reverse engineering: tracing the game's code, writing the patch code and the
build tools.

## Building

Python 3.10+ with Pillow, LLVM (for the MIPS patch code) and xdelta3. Put the original disc image (the `.cue` and both
tracks) in `roms/`, then:

    python3 -I tools/build.py                   # -> build/Princess Maker - Yumemiru Yousei (English).cue
    python3 -I tools/release.py --patch-only    # -> dist/princess-maker-yumemiru-yousei-en.xdelta

To publish a release (the patch, with `docs/release-notes.md` as its text; needs the GitHub CLI, `gh`):

    python3 -I tools/release.py v1.0 [--draft]

| Path | What |
| --- | --- |
| `src/patches/` | The code patched into PM3.EXE (`vwf.s`): variable-width text, word wrap and the dictionary decoder. |
| `src/text/script-en.json` | The English script, keyed by each line's place in the game's script file. |
| `src/font/`, `src/gfx/` | The English font and the redrawn picture labels. |
| `tools/` | Disc, script, executable and graphics tools (see [`tools/README.md`](tools/README.md)). |

## Credits

*Princess Maker: Yumemiru Yousei* © 1997 Sony Computer Entertainment, Gainax, Ninelives. This is an unofficial fan
translation, not affiliated with or endorsed by the rights holders. Distribute the patch only, never
the disc image.
