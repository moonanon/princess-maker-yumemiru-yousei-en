#!/usr/bin/env python3
"""Readable pseudo-code for a PM.EVX chunk, one statement per line.

    python3 -I tools/text/evx_decomp.py 2E [build/disc/PM.EVX]

Semantics (measured on EN000, 2026-12-02): binary operators 20-33 pop b (top) then a and leave the result in the
result register, which 04 pushes; 12 jumps when the result is 0, 11 when it is not; 06 pops into the result; 0B
returns. 03/09 n read/write local Ln, 05/07 n the function's argument An (A0 = the last argument
pushed: func_0180(mask, value) in INTDAYS reads the mask as A1). Native calls (18-1F, 40+) take their arguments from the stack and 0A n drops them. 57 v = variable v,
56 (value, v) sets it. 0C rel calls the script function at the next instruction + rel.
"""
import struct
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from evx import LEN, chunks  # noqa: E402

STATS = 'st intel pow kiryoku pride moral kihin kidate sence charm stls buyu trust'.split()
BINOP = {0x20: '{a} + {b}', 0x21: '{b} - {a}', 0x22: '{a} * {b}', 0x23: '{b} / {a}', 0x24: '{a} & {b}',
         0x25: '{a} | {b}', 0x2C: '{a} == {b}', 0x2D: '{a} != {b}', 0x2E: '{a} <= {b}', 0x2F: '{a} >= {b}',
         0x30: '({a}) && ({b})', 0x31: '({a}) || ({b})', 0x32: '{a} < {b}', 0x33: '{a} > {b}'}


def var(n: int) -> str:
    return f'v{n:03X}'


STRING_NATIVES = {0x71, 0x1D, 0x4D, 0x90, 0x4A, 0x8A, 0x50, 0x1B, 0x68}


def num(x: str) -> int | None:
    return int(x) if x.lstrip('-').isdigit() else None


def call(op: int, args: list[str], target: int | None, text) -> tuple[str, bool]:
    """(expression, pure): pure reads set R without a statement."""
    if op == 0x57 and len(args) == 1:
        v = num(args[0])
        return (var(v) if v is not None else f'var[{args[0]}]'), True
    if op == 0x86 and len(args) == 1:
        v = num(args[0])
        if v is not None and 0x10 <= v < 0x1C:
            return f'{STATS[v - 0x10]}*10', True
        return f'get86({var(v) if v is not None else args[0]})', True
    if op == 0x56 and len(args) == 2:
        v = num(args[1])
        return f'{var(v) if v is not None else "var[" + args[1] + "]"} = {args[0]}', False
    if op in STRING_NATIVES:
        args = [text(num(a)) or a if num(a) is not None else a for a in args]
    name = f'func_{target:04X}' if op == 0x0C else f'native_{op:02X}'
    return f'{name}({", ".join(args)})', False


def decompile(d: bytes, start: int) -> list[str]:
    out, stack, pc, r, pending = [], [], start, 'R', None

    def text(o):
        if o is not None and 16 <= o < start and d[o - 1] == 0:
            e = d.find(b'\0', o)
            try:
                return '"' + d[o:e].decode('cp932')[:40].replace('\n', ' ') + '"'
            except UnicodeDecodeError:
                pass
        return None

    def emit(at, line):
        out.append(f'{at:04X}:   {line}')

    def settle(args):
        nonlocal r, pending
        at, op, target = pending
        pending = None
        expr, pure = call(op, args, target, text)
        if not pure:
            emit(at, expr if op == 0x56 else ('R = ' + expr if op == 0x0C else expr))
            r = 'R' if op != 0x0C else expr
        else:
            r = expr

    while pc < len(d):
        op = d[pc]
        n = LEN.get(op, 1)
        a = struct.unpack_from('<H', d, pc + 1)[0] if n == 3 else d[pc + 1] if n == 2 else None
        nxt = pc + n
        if pending and op != 0x0A:
            settle([])
        if op == 0x0F:
            if stack:
                emit(pc, f'; stack left: {stack}')
            stack, r = [], 'R'
            if d[pc - 1] != 0x0F and d[pc + 1] != 0x0F:
                out.append('')
                out.append(f'func_{pc + 1:04X}:')
            elif d[pc - 1] == 0x0F and d[pc + 1] != 0x0F:
                out.append('')
                out.append(f'func_{pc + 1:04X}:')
        elif op == 0x01:
            stack.append(str(a - 0x10000 if a >= 0x8000 else a))
        elif op == 0x03:
            stack.append(f'L{a}')
        elif op == 0x05:
            stack.append(f'A{a}')
        elif op == 0x07:
            emit(pc, f'A{a} = {stack.pop() if stack else "?"}')
        elif op == 0x09:
            emit(pc, f'L{a} = {stack.pop() if stack else "?"}')
        elif op == 0x04:
            stack.append(r)
        elif op == 0x06:
            r = stack.pop() if stack else '?'
        elif op == 0x0B:
            emit(pc, f'return {r}')
        elif op in BINOP:
            b = stack.pop() if stack else '?'
            x = stack.pop() if stack else '?'
            r = '(' + BINOP[op].format(a=x, b=b) + ')'
        elif op == 0x0A:
            args = [stack.pop() for _ in range(min(a, len(stack)))][::-1]
            if pending:
                settle(args)
        elif op == 0x0C:
            pending = (pc, op, nxt + a + 1 & 0xFFFF)
        elif op == 0x10:
            emit(pc, f'goto {nxt + a & 0xFFFF:04X}')
        elif op == 0x11:
            emit(pc, f'if {r} goto {nxt + a & 0xFFFF:04X}')
        elif op == 0x12:
            emit(pc, f'if !{r} goto {nxt + a & 0xFFFF:04X}')
        elif op == 0xFF:
            break
        else:
            pending = (pc, op, None)
        pc = nxt
    return out


def main() -> None:
    evx = Path(sys.argv[2] if len(sys.argv) > 2 else 'build/disc/PM.EVX').read_bytes()
    want = int(sys.argv[1], 16)
    ch = next(c for c in chunks(evx) if c.index == want)
    print('\n'.join(decompile(ch.data, ch.code[0])))


if __name__ == '__main__':
    main()
