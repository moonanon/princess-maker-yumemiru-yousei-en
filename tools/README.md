# tools/

Scripts run by hand with `python3 -I` (stdlib only). Each file's first comment says what it does and how to run it.

- `disc/iso.py`: list and extract files from the raw MODE2/2352 disc image (`roms/`, not included).
- `text/dump_script.py`: dump the Japanese script from PM.EVX to `reference/text/jp-script.json`.
- `text/insert.py`, `text/evx.py`: put the English into PM.EVX; parse the script bytecode.
- `text/check.py`: check that every string in a built PM.EVX still reads back through its references.
- `gfx/`: the English picture labels and command buttons.
- `exe/disasm.py`: MIPS disassembly of PM3.EXE by RAM address (capstone; run without `-I`).
- `build.py`: the patched disc: English letters and labels into PM.DT0, `src/patches/vwf.s` assembled into PM3.EXE,
  the script into PM.EVX (stopping if `check.py` fails), all written back into a copy of the bin (`disc/sector.py`
  recomputes EDC/ECC). Needs Pillow and clang/ld.lld.
