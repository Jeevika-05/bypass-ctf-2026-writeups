#!/usr/bin/env python3
"""Minimal 8051 recursive disassembler. Usage: python3 dis51.py code.bin [extra_entry_hex ...]"""
import sys

def table():
    T = {}
    def d(op, fmt): T[op] = fmt
    d(0,'NOP'); d(2,'LJMP {a16}'); d(3,'RR A'); d(0x10,'JBC {b},{r}'); d(0x12,'LCALL {a16}'); d(0x13,'RRC A')
    d(0x20,'JB {b},{r}'); d(0x22,'RET'); d(0x23,'RL A'); d(0x30,'JNB {b},{r}'); d(0x32,'RETI'); d(0x33,'RLC A')
    d(0x40,'JC {r}'); d(0x50,'JNC {r}'); d(0x60,'JZ {r}'); d(0x70,'JNZ {r}'); d(0x80,'SJMP {r}')
    for i in range(8):
        d(i*0x20+1,'AJMP {a11}'); d(i*0x20+0x11,'ACALL {a11}')
    for base,name in ((0x00,'INC'),(0x10,'DEC')):
        d(base+4,name+' A'); d(base+5,name+' {d}'); d(base+6,name+' @R0'); d(base+7,name+' @R1')
        for n in range(8): d(base+8+n,'%s R%d'%(name,n))
    for base,name in ((0x20,'ADD A,'),(0x30,'ADDC A,'),(0x40,'ORL A,'),(0x50,'ANL A,'),(0x60,'XRL A,'),(0x90,'SUBB A,')):
        d(base+4,name+'#{i}'); d(base+5,name+'{d}'); d(base+6,name+'@R0'); d(base+7,name+'@R1')
        for n in range(8): d(base+8+n,'%sR%d'%(name,n))
    for base,name in ((0x40,'ORL'),(0x50,'ANL'),(0x60,'XRL')):
        d(base+2,name+' {d},A'); d(base+3,name+' {d},#{i}')
    d(0x72,'ORL C,{b}'); d(0x73,'JMP @A+DPTR'); d(0x74,'MOV A,#{i}'); d(0x75,'MOV {d},#{i}'); d(0x76,'MOV @R0,#{i}'); d(0x77,'MOV @R1,#{i}')
    for n in range(8):
        d(0x78+n,'MOV R%d,#{i}'%n); d(0x88+n,'MOV {d},R%d'%n); d(0xA8+n,'MOV R%d,{d}'%n)
        d(0xB8+n,'CJNE R%d,#{i},{r}'%n); d(0xC8+n,'XCH A,R%d'%n); d(0xD8+n,'DJNZ R%d,{r}'%n)
        d(0xE8+n,'MOV A,R%d'%n); d(0xF8+n,'MOV R%d,A'%n)
    d(0x82,'ANL C,{b}'); d(0x83,'MOVC A,@A+PC'); d(0x84,'DIV AB'); d(0x85,'MOV {d2},{d1}'); d(0x86,'MOV {d},@R0'); d(0x87,'MOV {d},@R1')
    d(0x90,'MOV DPTR,#{a16}'); d(0x92,'MOV {b},C'); d(0x93,'MOVC A,@A+DPTR')
    d(0xA0,'ORL C,/{b}'); d(0xA2,'MOV C,{b}'); d(0xA3,'INC DPTR'); d(0xA4,'MUL AB'); d(0xA6,'MOV @R0,{d}'); d(0xA7,'MOV @R1,{d}')
    d(0xB0,'ANL C,/{b}'); d(0xB2,'CPL {b}'); d(0xB3,'CPL C'); d(0xB4,'CJNE A,#{i},{r}'); d(0xB5,'CJNE A,{d},{r}'); d(0xB6,'CJNE @R0,#{i},{r}'); d(0xB7,'CJNE @R1,#{i},{r}')
    d(0xC0,'PUSH {d}'); d(0xC2,'CLR {b}'); d(0xC3,'CLR C'); d(0xC4,'SWAP A'); d(0xC5,'XCH A,{d}'); d(0xC6,'XCH A,@R0'); d(0xC7,'XCH A,@R1')
    d(0xD0,'POP {d}'); d(0xD2,'SETB {b}'); d(0xD3,'SETB C'); d(0xD4,'DA A'); d(0xD5,'DJNZ {d},{r}'); d(0xD6,'XCHD A,@R0'); d(0xD7,'XCHD A,@R1')
    d(0xE0,'MOVX A,@DPTR'); d(0xE2,'MOVX A,@R0'); d(0xE3,'MOVX A,@R1'); d(0xE4,'CLR A'); d(0xE5,'MOV A,{d}'); d(0xE6,'MOV A,@R0'); d(0xE7,'MOV A,@R1')
    d(0xF0,'MOVX @DPTR,A'); d(0xF2,'MOVX @R0,A'); d(0xF3,'MOVX @R1,A'); d(0xF4,'CPL A'); d(0xF5,'MOV {d},A'); d(0xF6,'MOV @R0,A'); d(0xF7,'MOV @R1,A')
    return T

T = table()
SFR = {0x80:'P0',0x81:'SP',0x82:'DPL',0x83:'DPH',0x87:'PCON',0x88:'TCON',0x89:'TMOD',0x8A:'TL0',0x8B:'TL1',0x8C:'TH0',0x8D:'TH1',0x90:'P1',0x98:'SCON',0x99:'SBUF',0xA0:'P2',0xA8:'IE',0xB0:'P3',0xB8:'IP',0xD0:'PSW',0xE0:'ACC',0xF0:'B'}
def dn(a): return SFR.get(a,'%02Xh'%a)
def bn(a):
    if a < 0x80: return '%02Xh.%d'%(0x20+a//8, a%8)
    return '%s.%d'%(SFR.get(a&0xF8,'%02X'%(a&0xF8)), a&7)

def decode(c, pc):
    f = T.get(c[pc])
    if f is None: return 1, '??? %02X'%c[pc], []
    n = 1 + ('{a16}' in f)*2 + ('{a11}' in f) + ('{r}' in f) + ('{b}' in f) + ('{d}' in f) + ('{i}' in f) + ('{d1}' in f)*2
    args = list(c[pc+1:pc+n]); kw = {}; targets = []
    if '{d1}' in f: kw['d1'], kw['d2'] = dn(args[0]), dn(args[1])
    elif '{a16}' in f:
        v = args[0]<<8 | args[1]; kw['a16'] = '%04Xh'%v
        if not f.startswith('MOV'): targets.append(v)
    elif '{a11}' in f:
        v = ((pc+2)&0xF800) | ((c[pc]>>5)<<8) | args[0]; kw['a11'] = '%04Xh'%v; targets.append(v)
    else:
        k = 0
        for tok in sorted((t for t in ('{d}','{b}','{i}','{r}') if t in f), key=f.index):
            v = args[k]; k += 1
            if tok=='{d}': kw['d'] = dn(v)
            elif tok=='{b}': kw['b'] = bn(v)
            elif tok=='{i}': kw['i'] = '%02Xh'%v
            else:
                t = (pc+n+(v-256 if v>127 else v))&0xFFFF; kw['r'] = '%04Xh'%t; targets.append(t)
    return n, f.format(**kw), targets

def run(c, entries):
    seen = {}; work = list(entries); calls = set()
    while work:
        pc = work.pop()
        while pc < len(c) and pc not in seen:
            n, s, t = decode(c, pc); seen[pc] = (n, s)
            work += t
            if 'CALL' in s: calls.update(t)
            if s.split()[0] in ('LJMP','AJMP','SJMP','RET','RETI','JMP','???'): break
            pc += n
    return seen, calls

if __name__ == '__main__':
    c = open(sys.argv[1],'rb').read()
    vec = [0] + [v for v in (3,0x0B,0x13,0x1B,0x23) if c[v] != 0xFF]
    seen, calls = run(c, vec + [int(x,16) for x in sys.argv[2:]])
    last = None
    for pc in sorted(seen):
        n, s = seen[pc]
        if last is not None and pc != last: print()
        if pc in calls: print('; --- sub_%04X'%pc)
        print('%04X  %-10s %s'%(pc, c[pc:pc+n].hex(), s)); last = pc+n
