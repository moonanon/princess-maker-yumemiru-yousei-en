#!/usr/bin/env python3
"""PM.EVX, the event scripts: chunks, the bytecode, and which pushes point at text.

A chunk sits in its own 32 KiB slot: "EVX0", u32 length (from offset 16), u32 0x10xxxx (low bits: the entry point),
u32 0, then a data area (NUL-terminated Shift-JIS and ASCII strings) and the bytecode up to the length, padded with FF
and 00. The VM (PM3.EXE, pc at 8010B1B8, handlers at 8009D058) is a stack machine: `01 lo hi` pushes a 16-bit value,
`0C lo hi` calls a script function at a relative offset (arguments on the stack), `10/11/12 lo hi` jump to a chunk offset, `03/05/07/09 x` and `0A n` (drop n arguments after a
call) take one byte, every other opcode is one byte; opcodes 40+ are calls that read their arguments off the stack.
Strings are passed as the chunk offset of their first byte, pushed with `01`.

    python3 -I tools/text/evx.py [build/disc/PM.EVX]     # check: every chunk parses, every string is referenced
"""

import bisect
import struct
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(Path(__file__).resolve().parent))
SLOT = 0x8000
LEN = {0x01: 3, 0x0C: 3, 0x10: 3, 0x11: 3, 0x12: 3, 0x03: 2, 0x05: 2, 0x07: 2, 0x09: 2, 0x0A: 2}
VALUE_PUSHES = {0x03, 0x05, 0x07, 0x04}
# native calls' string arguments (opcode, argument count, position): message, choice and window text. An argument that
# is mostly given values no string could start at (screen positions, counts) is a number, however often one of its values
# equals a string's offset.
STRING_ARGS = {(0x90, 2, 0), (0x71, 1, 0), (0x1D, 2, 0)}
# script-function parameters (chunk, function, argument count, position) known to be numbers although every constant
# they get happens to be a string's offset: 028:0294 repeats something its second argument's number of times
NUMBER_PARAMS = {(0x028, 0x294, 3, 1)}
# arguments that take strings and numbers alike (none known yet)
MIXED_ARGS: set[tuple[int, int, int]] = set()
# opcodes without a handler (the VM's error routine 8005A644), read from PM3.EXE's table
INVALID = {0x02, 0x08, 0x0E, 0x13, 0x14, 0x15, 0x16, 0x17, 0x2A, 0x2B, *range(0x34, 0x3D), *range(0x97, 0x100)}


def invalid_ops(exe: bytes) -> set[int]:
    tab = [struct.unpack_from('<I', exe, 0x8009D058 - 0x80040000 + 0x800 + 4 * i)[0] for i in range(256)]
    return {i for i in range(256) if tab[i] == 0x8005A644}


class Chunk:
    def __init__(self, index: int, raw: bytes):
        self.index = index
        self.size = struct.unpack_from('<I', raw, 4)[0]
        self.raw = bytearray(raw[:SLOT])
        self.data = self.raw[:16 + self.size]
        self.code = self.find_code()

    def parse(self, pc: int, bad: set[int]) -> list[int] | None:
        c, ops = self.data, []
        while pc < len(c):
            op = c[pc]
            if op == 0xFF and not c[pc:].strip(b'\xff\x00'):
                return ops
            if op in bad:
                return None
            ops.append(pc)
            pc += LEN.get(op, 1)
        return ops if pc == len(c) else None

    def strings_end(self) -> int:
        """End of the last string the dump keeps (dump_script.decode: Shift-JIS, ASCII and ESC codes only, at least one
        wide character): the code starts after it, past any ASCII strings."""
        from dump_script import decode
        last, i = 16, 16
        while i < len(self.data):
            j = self.data.find(b'\0', i)
            if j < 0:
                break
            got = decode(bytes(self.data[i:j])) if j > i else None
            if got and got[1] >= 1:
                last = j + 1
            i = j + 1
        return last

    def find_code(self) -> tuple[int, list[int]] | None:
        pc = self.strings_end()
        for _ in range(100):
            ops = self.parse(pc, INVALID)
            if ops is not None:
                return pc, ops
            nz = self.data.find(b'\0', pc)
            if nz < 0:
                break
            pc = nz + 1
        return None  # (three chunks hold no text and data the string scan misreads; nothing to insert there)

    def consumers(self) -> list[tuple[tuple, int, int]]:
        """What takes each constant push: (slot, value, push offset). A slot is ('func', target, argc, position) for a
        script function's parameter, ('native', opcode, argc, position), or ('store', function, local)."""
        if self.code is None:
            raise ValueError(f'chunk {self.index:03X}: the bytecode did not parse')
        c, ops = self.data, self.code[1]
        target = {pc: (pc + 3 + struct.unpack_from('<h', c, pc + 1)[0]) & 0xFFFF for pc in ops if c[pc] == 0x0C}
        funcs = sorted(set(target.values()) | {ops[0]})
        out = []
        stack: list[tuple[int | None, int]] = []
        for i, pc in enumerate(ops):
            op = c[pc]
            if op == 0x01:
                stack.append((struct.unpack_from('<H', c, pc + 1)[0], pc))
            elif op == 0x09:  # store into a local: strings are kept in locals and passed on later
                if stack:
                    v, p = stack.pop()
                    if v is not None:
                        func = funcs[max(0, bisect.bisect_right(funcs, pc) - 1)]
                        out.append((('store', func, c[pc + 1]), v, p))
            elif op in VALUE_PUSHES:
                stack.append((None, pc))
            elif (op >= 0x18 or op == 0x0C) and i + 1 < len(ops) and c[ops[i + 1]] == 0x0A:
                n = c[ops[i + 1] + 1]
                if 0 < n <= len(stack):
                    for pos, (v, p) in enumerate(stack[-n:]):
                        if v is not None:
                            slot = ('func', target[pc], n, pos) if op == 0x0C else ('native', op, n, pos)
                            out.append((slot, v, p))
                    del stack[-n:]
            elif 0x20 <= op < 0x34:  # binary operators
                stack[-2:] = [(None, pc)]
        return out

    def could_be_text(self, v: int, starts: set[int]) -> bool:
        """v is a dumped string, or could start one the dump leaves out (ASCII or empty): after a NUL, before the code."""
        return v in starts or 16 <= v < self.code[0] and (v == 16 or self.data[v - 1] == 0)

    def string_refs(self, starts: set[int]) -> tuple[dict[int, list[int]], set[int]]:
        """Pushes of each string: (string offset -> offsets of its `01` pushes, strings with a push that may be a
        number). A push counts as a string when a native call's string argument takes it (STRING_ARGS), or a script
        function's parameter or a local that only ever gets values that could be text (0, no string, aside). A
        parameter or local that also gets any other constant holds numbers (the shop's prices share a local's slot with
        nothing else: 300 gold is not the string at offset 300). Other pushes are numbers that happen to equal a
        string's offset and are left alone. A string kept in a local below offset 0x100, where a stored constant is as
        likely a number, is unsafe to move."""
        uses = self.consumers()
        numeric = {slot for slot, v, _ in uses if v != 0 and not self.could_be_text(v, starts)}
        numeric |= {('func', f, n, pos) for chunk, f, n, pos in NUMBER_PARAMS if chunk == self.index}
        refs: dict[int, list[int]] = {}
        unsafe: set[int] = set()
        for slot, v, p in uses:
            if v not in starts:
                continue
            if slot[0] == 'native':
                if slot[1:] in STRING_ARGS:
                    refs.setdefault(v, []).append(p)
            elif slot not in numeric:
                if slot[0] == 'store' and v < 0x100:
                    unsafe.add(v)
                else:
                    refs.setdefault(v, []).append(p)
        return refs, unsafe


def chunks(evx: bytes):
    for o in range(0, len(evx), SLOT):
        if evx[o:o + 4] == b'EVX0':
            yield Chunk(o // SLOT, evx[o:o + SLOT])


def main() -> None:
    import json
    src = Path(sys.argv[1]) if len(sys.argv) > 1 else REPO / 'build' / 'disc' / 'PM.EVX'
    script = json.loads((REPO / 'reference' / 'text' / 'jp-script.json').read_text())
    by: dict[int, set[int]] = {}
    for k in script:
        by.setdefault(int(k[:3], 16), set()).add(int(k[4:], 16))
    n = movable = total = 0
    for ch in chunks(src.read_bytes()):
        starts = by.get(ch.index, set())
        if not starts:
            continue
        n += 1
        refs, unsafe = ch.string_refs(starts)
        total += len(starts)
        movable += sum(1 for v in starts if v in refs and v not in unsafe)
    print(f'{n} chunks parsed; {movable}/{total} strings can move (the rest must fit their own bytes)')


if __name__ == '__main__':
    main()
