import numpy as np, sys
from collections import Counter
exec(open("code.py").read().split("if __name__==")[0])
def bits(e): return sum((int(v)&1)<<i for i,v in enumerate(e))
def full(s): return [s[0,:], s[:,0], s[23,:], s[:,23]]
def badness(s):
    outside=sum(int((e!=0).sum()) for e in full(s))-sum(int((e[4:19]!=0).sum()) for e in full(s))
    return (outside, sum(int((e==3).sum()) for e in edges(s)))
S=[min((s for o,s in c), key=badness) for c in C]
E=np.array([[bits(e) for e in edges(s)] for s in S])          # N W S E
B=[W[d] for d in [0,3,5,6,8,11,13,14,17]]
cand=[[{i:bin(int(w)^B[i]).count('1') for i in range(9) if bin(int(w)^B[i]).count('1')<=2} for w in st] for st in E]
print('outer-only edges (only idx 0)',sum(list(c)==[0] for st in cand for c in st),
      'can be 0',sum(0 in c for st in cand for c in st),
      'no candidate',sum(not c for st in cand for c in st))
print('candidate count histogram',sorted(Counter(len(c) for st in cand for c in st).items()))

fixed=Counter(min(c,key=c.get) for st in cand for c in st)
print("index use",sorted(fixed.items()))
N_,W_,S_,E_=0,1,2,3
def place():
    grid=[None]*100; used=set(); cnt=set()
    def options(pos):
        r,c=divmod(pos,10); res=[]
        for k in range(100):
            if k in used: continue
            ok=True
            for side,border in ((N_,r==0),(W_,c==0),(S_,r==9),(E_,c==9)):
                cd=cand[k][side]
                if border: ok= 0 in cd
                else: ok= any(i for i in cd)
                if not ok: break
            if not ok: continue
            cost=0; ch=[]
            for side,nb,nbside in ((N_,pos-10 if r else None,S_),(W_,pos-1 if c else None,E_)):
                if nb is None: cost+=cand[k][side][0]; continue
                com=[(cand[k][side][i]+cand[grid[nb]][nbside][i],i) for i in cand[k][side] if i and i in cand[grid[nb]][nbside] and i not in cnt]
                if not com: ok=False; break
                d,i=min(com); cost+=d; ch.append(i)
            if ok and len(set(ch))==len(ch): res.append((cost,k,ch))
        return sorted(res)
    nodes=[0]
    def dfs(pos):
        if pos==100: return True
        nodes[0]+=1
        if nodes[0]>2_000_000: raise SystemExit('too many nodes, depth %d'%pos)
        for cost,k,ch in options(pos):
            grid[pos]=k; used.add(k); cnt.update(ch)
            if dfs(pos+1): return True
            used.discard(k); cnt.difference_update(ch)
        return False
    ok=dfs(0)
    print('placed',ok,'nodes',nodes[0])
    return grid


def data(s):
    core=s[4:20,4:20].ravel()
    return bytes(int(core[i])<<6|int(core[i+1])<<4|int(core[i+2])<<2|int(core[i+3]) for i in range(0,256,4))
D=[data(s) for s in S]
ser=[int.from_bytes(d[0:2],'big') for d in D]
cost=[[int.from_bytes(d[2+2*k:4+2*k],'big') for k in range(4)] for d in D]
print('serials',sorted(ser))
for k in range(6): print(k,'ser',ser[k],'cost',cost[k],D[k][10:].hex())
