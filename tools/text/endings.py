#!/usr/bin/env python3
"""List what decides each ending, in the order EN000 tries them, from the bytecode (tools/text/evx_decomp.py).

    python3 -I tools/text/endings.py [build/disc/PM.EVX] > build/endings.txt
    python3 -I tools/text/endings.py --md                > build/endings.md   (the lists in ENDINGS.md)

EN000's selector (02FF) calls group functions in order; each returns the first non-zero ending number of its own
list. A group's guards (`if cond: return 0`) apply to everything in it. A leaf returns its number when all its tests
pass. The number is the EN script played (EN024 for 24). `_AFTER` can still replace it with the Prince (EN001).
"""
import bisect
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from evx import chunks  # noqa: E402
from evx_decomp import decompile  # noqa: E402

SELECTOR = 0x02FF
NAMES = {
    'st': 'Stamina', 'intel': 'Intellect', 'pow': 'Power', 'kiryoku': 'Willpower', 'pride': 'Pride',
    'moral': 'Morality', 'kihin': 'Grace', 'kidate': 'Temperament', 'sence': 'Taste', 'charm': 'Charm',
    'stls': 'Stress', 'buyu': 'Valor',
}
CLASSES = ['Studies', 'Martial Arts', 'Dance', 'Cooking', 'Music', 'Painting', 'Etiquette', 'Church', 'Fasting']
JOBS = ['Farm', 'Market', 'Maid', 'Mine', 'Carpenter', 'Tutor', 'Babysitter', 'Palace', 'Bodyguard', 'Housework',
        'Waitress', 'Hostess']
FLAGS = {1: 'met the Prince', 2: 'faery-land proposal (vacation)', 4: "the rabbit's proposal (vacation)",
         8: "the mine's proposal", 16: 'the demon scout (vacation)', 32: "the Faery Queen's invitation",
         64: 'the Prince (second meeting)', 128: 'invited to work at the palace', 256: 'kept the kitten'}


def label(v: str) -> str:
    m = re.fullmatch(r'v([0-9A-F]{3})', v)
    if not m:
        return v
    n = int(m.group(1), 16)
    if 0x111 <= n < 0x111 + 27 and (n - 0x111) % 3 == 0:
        return f'times {CLASSES[(n - 0x111) // 3]}'
    if 0x12D <= n < 0x12D + 48 and (n - 0x12D) % 4 == 0:
        return f'times {JOBS[(n - 0x12D) // 4]}'
    if 0x257 <= n < 0x257 + 9:
        return f'rank of {CLASSES[n - 0x257]}'
    if 0x24B <= n < 0x24B + 12:
        return f'job rank of {JOBS[n - 0x24B]}'
    return {'v020': 'trust', 'v02C': 'money', 'v00E': 'v00E'}.get(v, v)


def readable(cond: str) -> str:
    cond = re.sub(r'(\d+) (<=|>=|<|>) (\w+)\*10', lambda m: f'{m.group(1)} {m.group(2)} {m.group(3)}*10', cond)
    cond = re.sub(r'\b(\w+)\*10\b', lambda m: NAMES.get(m.group(1), m.group(1)), cond)
    cond = re.sub(r'\b(\d{3,5})\b(?= (?:<=|>=|<|>) [A-Z])', lambda m: str(int(m.group(1)) // 10)
                  if int(m.group(1)) % 10 == 0 else f'{int(m.group(1)) / 10:g}', cond)
    cond = re.sub(r'get86\((v\w+)\)', lambda m: label(m.group(1)), cond)
    cond = re.sub(r'\(?(\d+) & v239\)?', lambda m: f'[{FLAGS.get(int(m.group(1)), m.group(1))}]', cond)
    cond = re.sub(r'\bv[0-9A-F]{3}\b', lambda m: label(m.group(0)), cond)
    return cond.strip()


def negate(cond: str) -> str:
    m = re.fullmatch(r'\((.+?) (!=|==|<=|>=|<|>) (.+)\)', cond)
    if not m:
        return 'NOT ' + cond
    flip = {'!=': '==', '==': '!=', '<=': '>', '>=': '<', '<': '>=', '>': '<='}
    return f'({m.group(1)} {flip[m.group(2)]} {m.group(3)})'


def main() -> None:
    evx = Path(sys.argv[1] if len(sys.argv) > 1 else 'build/disc/PM.EVX').read_bytes()
    ch = next(c for c in chunks(evx) if c.index == 0x2E)
    rows = []
    for line in decompile(ch.data, ch.code[0]):
        m = re.match(r'([0-9A-F]{4}):\s+(.*)', line)
        if m:
            rows.append((int(m.group(1), 16), m.group(2)))
    starts = sorted({int(x, 16) for _, t in rows for x in re.findall(r'func_([0-9A-F]{4})\(', t)})

    def body(f):
        i = bisect.bisect_right(starts, f)
        end = starts[i] if i < len(starts) else 1 << 20
        return [(a, t) for a, t in rows if f <= a < end]

    def walk(f, guards, depth):
        b = body(f)
        calls = [int(re.search(r'L0 = func_(\w+)\(', t).group(1), 16) for _, t in b if 'L0 = func_' in t]
        if calls:
            mine = list(guards)
            for i, (_, t) in enumerate(b):
                g = re.fullmatch(r'if !(.*) goto \w+', t)
                if g and i + 1 < len(b) and b[i + 1][1] == 'return 0':
                    mine.append(negate(readable(g.group(1))))
            for c in calls:
                walk(c, mine, depth + 1)
            return
        cut = next((i for i, (_, t) in enumerate(b) if re.fullmatch(r'return [1-9]\d*', t)), None)
        if cut is None:
            return
        b = b[:cut + 1]
        conds = [readable(re.fullmatch(r'if !(.*) goto \w+', t).group(1)) for _, t in b if t.startswith('if !')]
        rets = [t.split()[1] for _, t in b if re.fullmatch(r'return \d+', t) and t != 'return 0']
        if not rets:
            return
        print(f'EN{int(rets[0]):03d}  (func_{f:04X})')
        for g in guards:
            print(f'    group: {g}')
        for c in conds:
            print(f'    {c}')
        if len(set(rets)) > 1 or any(t.startswith('L') or 'native' in t for _, t in b):
            print('    (more than a list of tests: read the decompiled function)')

    walk(SELECTOR, [], 0)




TITLES = {
    1: 'Princess (the Prince\'s bride)', 2: 'Princess of the southern faery kingdom', 3: "The Rabbit Prince's bride",
    4: "The Mole Prince's bride", 11: "The demon's familiar (courted)", 12: "The demon's familiar (taken)",
    13: 'Gang boss', 14: 'Bandit', 21: 'Queen of the fairies', 22: 'Angel', 23: 'Home to Faery Land',
    24: 'In love with Father', 31: 'Farmhand', 32: 'Market clerk', 33: 'Maid', 34: 'Miner', 35: 'Carpenter',
    41: 'Nursery nurse', 42: 'Tutor', 43: 'Tavern waitress', 44: 'Palace servant', 45: 'Bodyguard', 51: 'Hostess',
    61: "The King's queen", 62: "The King's consort", 63: "A rich man's wife", 64: "A rich man's mistress",
    71: 'Queen regnant', 72: 'Chancellor', 73: 'Lady of a manor', 81: 'Consul', 82: 'Judge', 83: 'Civil servant',
    91: 'Wandering swordswoman', 92: 'General', 93: 'Knight', 94: 'Soldier', 101: 'Royal scholar',
    102: 'Inventor', 103: 'Teacher', 104: 'Philosopher', 111: 'Architect', 112: 'Blacksmith', 121: 'Mine owner',
    122: 'Plantation owner', 123: 'Financier', 124: 'Moneylender', 131: 'Singer', 132: 'Dancer', 133: 'Actress',
    134: 'Off to see the world', 135: 'Street performer', 141: 'Painter', 142: 'Composer', 143: 'Cookery expert',
    144: 'Novelist', 151: 'Archbishop', 152: 'Cult leader', 153: 'Sister of the church',
}
# leaves that are more than a list of tests (native 6E compares two suitors' standing, 1072/11)
NOTES = {
    2: ['event: faery-land proposal (vacation)', "if she also had the rabbit's proposal, the fairy prince is liked at least"
        ' as well as the rabbit'],
    3: ["event: the rabbit's proposal (vacation)", 'if she also had the faery-land proposal, the rabbit is liked more'],
}
OPS = {'<=': '≥', '>=': '≤', '<': '>', '>': '<'}  # "a OP b" read as "b OP' a"


def plain(cond: str) -> str:
    """One test from the listing as a reader's phrase."""
    c = cond.strip()
    while c.startswith('(') and c.endswith(')') and c.count('(') == c.count(')'):
        inner = c[1:-1]
        if inner.count('(') != inner.count(')'):
            break
        c = inner
    if c.startswith('['):
        return 'event: ' + c.strip('[]')
    if 'L0' in c:
        return 'her attitude is ordinary or flirtatious (see README, "Her attitude")'
    m = re.fullmatch(r'(\d+) (<=|>=|<|>|==) (.+)', c)
    if m:
        n, op, what = int(m.group(1)), m.group(2), m.group(3)
        if what.startswith('times '):
            act = what[6:]
            if op == '==' and n == 0:
                return f'never {act}'
            if op == '<=' and n == 1:
                return f'{act} at least once'
            return f'{act} {OPS.get(op, op)} {n} times'
        if what.startswith('rank of '):
            return f'{what[8:]} is her most-taken class'
        if what.startswith('job rank of '):
            return f'{what[12:]} is her most-worked job'
        return f'{what[0].upper() + what[1:]} {OPS.get(op, op)} {n}'
    m = re.fullmatch(r'(.+) (<|>) (.+)', c)
    if m:
        a, op, b = m.groups()
        if a.startswith('times ') and b.startswith('times '):
            a, b = a[6:] + ' (times)', b[6:] + ' (times)'
        return f'{b} > {a}' if op == '<' else f'{a} > {b}'
    return c


def markdown(listing: str) -> str:
    groups, cur = [], None
    for block in re.split(r'\n(?=EN\d)', listing.strip()):
        lines = block.split('\n')
        n = int(lines[0][2:5])
        guard = [l.strip()[7:] for l in lines[1:] if l.strip().startswith('group:')]
        tests = [l.strip() for l in lines[1:] if not l.strip().startswith(('group:', '(more'))]
        key = next((re.search(r'rank of (.+)\)', g).group(1) for g in guard if 'rank of' in g),
                   'events' if not groups else 'rest')
        if cur is None or cur[0] != key:
            cur = (key, [])
            groups.append(cur)
        cur[1].append((n, NOTES.get(n) or [plain(t) for t in tests]))
    out = []
    for key, items in groups:
        out.append('## ' + {'events': 'Events come first', 'rest': 'Everyone else'}.get(key, f'Most-taken class: {key}'))
        out.append('')
        if key == 'rest':
            out.append('No class was taken 20 times or more, or her top class\'s list had nothing for her.')
            out.append('')
        elif key != 'events':
            out.append(f'She took {key} more often than any other class, and at least 20 times.')
            out.append('')
        for i, (n, tests) in enumerate(items, 1):
            out.append(f'{i}. **{TITLES.get(n, "?")}** (EN{n:03d}): ' + ('; '.join(tests) or 'always') + '.')
        out.append('')
    return '\n'.join(out)


if __name__ == '__main__':
    if '--md' in sys.argv:
        import contextlib
        import io
        sys.argv.remove('--md')
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            main()
        print(markdown(buf.getvalue()))
    else:
        main()
