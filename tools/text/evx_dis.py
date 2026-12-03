#!/usr/bin/env python3
"""List a PM.EVX chunk's bytecode: offset, opcode, argument; pushed strings quoted.

    python3 -I tools/text/evx_dis.py 2E [build/disc/PM.EVX]
"""
import sys,struct
sys.path.insert(0, str(__import__('pathlib').Path(__file__).resolve().parent))
from evx import chunks, LEN
evx=open(sys.argv[2] if len(sys.argv) > 2 else 'build/disc/PM.EVX','rb').read()
want=int(sys.argv[1],16)
ch=next(c for c in chunks(evx) if c.index==want)
start,_=ch.code
d=ch.data; pc=start
def s(o):
    e=d.find(b'\0',o); 
    try: return d[o:e].decode('cp932')[:30]
    except: return '?'
out=[]
while pc<len(d):
    op=d[pc]; n=LEN.get(op,1)
    arg=''
    if n==3: v=struct.unpack_from('<H',d,pc+1)[0]; arg=f'{v:04X}'+( f' "{s(v)}"' if op==1 and 16<=v<start and d[v-1]==0 else '')
    elif n==2: arg=f'{d[pc+1]:02X}'
    out.append(f'{pc:04X}: {op:02X} {arg}')
    if op==0xFF: break
    pc+=n
print('\n'.join(out))
