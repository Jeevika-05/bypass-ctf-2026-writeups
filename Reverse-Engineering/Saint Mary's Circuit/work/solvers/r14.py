import json,zlib
# ---- part 1: clockwork labyrinth
d=json.loads(open('rec14_1.json','rb').read())[0]['json'];G=d['rows'];TL=d['time_limit'];H=len(G);W=len(G[0])
for r in range(H):
    for c in range(W):
        if G[r][c]=='S': S=(r,c)
        if G[r][c]=='X': X=(r,c)
MV=[('D',1,0),('L',0,-1),('R',0,1),('U',-1,0)]
def step(st,t,mv):
    r,c,kp,do,sw=st
    if mv=='W': return (st,t+1)
    _,dr,dc=[m for m in MV if m[0]==mv][0]
    nr,nc=r+dr,c+dc;ch=G[nr][nc]
    if ch=='#': return None
    nt=t+(3 if ch=='~' else 1)
    if nt>TL: return None
    if ch in 'ABC':
        b=1<<'ABC'.index(ch)
        if not do&b:
            if not kp&b: return None   # need key
            do|=b
    elif ch in 'abc': kp|=1<<'abc'.index(ch)
    elif ch in '1234': sw^=1<<'1234'.index(ch)
    elif ch=='!':
        if sw!=15: return None
    elif ch=='%':
        if not(sw&1 and sw&4): return None
    elif ch=='?':
        if nt%5 not in (0,1): return None
    elif ch=='X':
        if kp!=7 or do!=7 or sw!=15: return None
    return ((nr,nc,kp,do,sw),nt)
start=(S[0],S[1],0,0,0)
layers=[set() for _ in range(TL+1)];layers[0].add(start);goal_t=None
for t in range(TL+1):
    for st in layers[t]:
        if (st[0],st[1])==X: goal_t=t if goal_t is None else goal_t;continue
        for mv in 'DLRUW':
            res=step(st,t,mv)
            if res: layers[res[1]].add(res[0])
    if goal_t is not None and t>=goal_t: break
print('min time',goal_t)
# backward: states that can reach goal exactly at goal_t
import functools,sys
sys.setrecursionlimit(100000)
memo={}
def best(st,t):
    key=(st,t)
    if key in memo: return memo[key]
    if (st[0],st[1])==X: memo[key]='' if t==goal_t else None;return memo[key]
    res=None
    for mv in 'DLRUW':
        nx=step(st,t,mv)
        if not nx or nx[1]>goal_t: continue
        sub=best(nx[0],nx[1])
        if sub is not None: res=mv+sub;break   # first feasible char in D<L<R<U<W order gives lexicographic minimum
    memo[key]=res;return res
path=best(start,0);print(goal_t,path)
a1='%d|%s'%(goal_t,path)
# ---- part 2: GF(2) parity image
e=json.loads(open('rec14_2.json','rb').read())[0]['json'];N=e['width']**2
known={int(k):v for k,v in e['known'].items()};unk=[i for i in range(N) if i not in known];ix={c:j for j,c in enumerate(unk)}
rows=[]
for p in e['parities']:
    m=0;b=p['parity']
    for c in p['cells']:
        if c in known: b^=known[c]
        else: m|=1<<ix[c]
    rows.append((m,b))
piv={}
for m,b in rows:
    for c,(pm,pb) in piv.items():
        if m>>c&1: m^=pm;b^=pb
    if m==0: continue
    c=m.bit_length()-1;piv[c]=(m,b)
    for c2 in list(piv):
        if c2!=c and piv[c2][0]>>c&1: piv[c2]=(piv[c2][0]^m,piv[c2][1]^b)
assert len(piv)==len(unk)
img=[known.get(i) for i in range(N)]
for j,c in enumerate(unk): img[c]=piv[j][1]
a2=''.join(map(str,img));print(zlib.crc32(a2.encode())==e['checksum'])
open('ans/14.txt','w').write(a1+'\n'+a2)
