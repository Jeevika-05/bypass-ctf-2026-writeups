exec(open('work/parse.py').read().split("A, T, P")[0].split("for k,v")[0])
C = chunks()
A, T, P = C['ASMB'], C['TRCE'], C['PROG']
def dec(p): return (p[1]^0x9e, p[0]^0x75, p[2]^3)
def step(s, op, a, b):
    if op==0: s[a]^=b
    elif op==1: s[a]=(s[a]+b)&255
    elif op==2:
        r=b&7; s[a]=((s[a]<<r)|(s[a]>>(8-r)))&255
    elif op==3: s[a],s[b]=s[b],s[a]
    elif op==4: s[a]=(s[a]+s[b])&255
    elif op==5: s[a]=(s[a]*(2*b+1))&255
    elif op==6: s[a]^=s[b]
    else: raise ValueError((op,a,b))
def run(s, prog):
    s=list(s)
    for i in prog: step(s,*i)
    return s
def traces():
    o=0; ex=[]
    while o < len(T):
        n=T[o]; o+=1
        before=T[o:o+80]; o+=80
        ph=[T[o+3*i:o+3*i+3] for i in range(n)]; o+=3*n
        after=T[o:o+80]; o+=80
        ex.append((before,ph,after))
    return ex
