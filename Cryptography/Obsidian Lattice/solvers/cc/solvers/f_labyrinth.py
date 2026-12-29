# Clockwork Labyrinth (from Emergency Interlock r02)
import json,sys
d=json.load(open(sys.argv[1])); j=d['observations'][0]['json']; g=j['rows']; L=j['time_limit']
S=X=None; need=0
for r,row in enumerate(g):
    for c,ch in enumerate(row):
        if ch=='S': S=(r,c)
        if ch=='X': X=(r,c)
        if ch in 'abc': need|=1<<'abc'.index(ch)
DIRS={'D':(1,0),'L':(0,-1),'R':(0,1),'U':(-1,0)}
def succ(s,t):
    r,c,k,o,b,used=s
    for m in 'DLRUW':
        if m=='W': yield m,s,t+1; continue
        dr,dc=DIRS[m]; y,x=r+dr,c+dc
        if not(0<=y<len(g) and 0<=x<len(g[y])) or g[y][x]=='#': continue
        ch=g[y][x]; t2=t+(3 if ch=='~' else 1); k2,o2,b2,u2=k,o,b,used
        if ch in 'abc':
            i='abc'.index(ch)
            if not used>>i&1: u2|=1<<i; k2|=1<<i
        if ch in 'ABC':
            i='ABC'.index(ch)
            if not o>>i&1:
                if not k>>i&1: continue
                k2&=~(1<<i); o2|=1<<i
        if ch in '1234': b2^=1<<(int(ch)-1)
        if ch=='!' and b!=15: continue
        if ch=='%' and b&5!=5: continue
        if ch=='?' and t2%5 not in (0,1): continue
        if ch=='X' and not(u2==need and o2==need and b2==15): continue
        yield m,(y,x,k2,o2,b2,u2),t2
start=(S[0],S[1],0,0,0,0)
layers=[set() for _ in range(L+1)]; layers[0].add(start); T=None
for t in range(L+1):
    if any((s[0],s[1])==X for s in layers[t]): T=t; break
    for s in layers[t]:
        for m,s2,t2 in succ(s,t):
            if t2<=L: layers[t2].add(s2)
assert T is not None
good=[set() for _ in range(T+1)]; good[T]={s for s in layers[T] if (s[0],s[1])==X}
for t in range(T-1,-1,-1):
    good[t]={s for s in layers[t] if any(t2<=T and s2 in good[t2] for m,s2,t2 in succ(s,t))}
s,t,path=start,0,''
while t<T:
    for m,s2,t2 in succ(s,t):
        if t2<=T and s2 in good[t2]: s,t,path=s2,t2,path+m; break
ans='%d|%s'%(T,path); print(ans); open(sys.argv[2],'w').write(ans)
