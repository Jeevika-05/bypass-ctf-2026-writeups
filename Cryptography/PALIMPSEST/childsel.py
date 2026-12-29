"""Seed walk hypothesis: which predicate picks the 1st vs 2nd child on the way from the root to the seed wheel?"""
import itertools
import numpy as np
from fresh import *
def sub(u):
    return [u]+[x for c in CH[u] for x in sub(c)]
seeds={'R1.0':7,'R2.0':9,'R3.0':3,'R4.0':8,'R5.0':6,'R6.0':1,'R8.0':6,'R10.0':8,'R11.0':1,'R11.1':9,'R11.2':7,'R12.0':3,'R12.1':3,'R12.2':4}
obs=[]
for rid,i,o,n,d,pt,ct in presses:
    k=f'{rid}.{i}'
    if k not in seeds: continue
    path=[seeds[k]]
    while PAR[path[0]]>=0: path.insert(0,PAR[path[0]])
    for u,c in zip(path,path[1:]):
        if len(CH[u])==2: obs.append((k,o,u,CH[u].index(c)))
print('decisions',len(obs))
def atoms(o,u):
    a,b=CH[u]
    vals={'u':o[u],'a':o[a],'b':o[b],'Sa':sum(o[x] for x in sub(a)),'Sb':sum(o[x] for x in sub(b)),'Su':sum(o[x] for x in sub(u)),
          'T':sum(o),'La':sum(o[x] for x in sub(a) if not CH[x]),'Lb':sum(o[x] for x in sub(b) if not CH[x])}
    A_={}
    names=list(vals)
    for x,y in itertools.combinations(names,2):
        A_[f'{x}<{y}']=vals[x]<vals[y]
        for m in (2,3,4,5,7,13,26):
            A_[f'({x}+{y})%{m}<{m//2}']=(vals[x]+vals[y])%m< m//2
            A_[f'({x}-{y})%{m}<{m//2}']=(vals[x]-vals[y])%m< m//2
    for x in names:
        for m in (2,3,4,5,7,11,13,26):
            A_[f'{x}%{m}<{m//2}']=vals[x]%m<m//2
            A_[f'{x}%{m}<{(m+1)//2}']=vals[x]%m<(m+1)//2
    who={'u':u,'a':a,'b':b}
    for x in who:
        for y in who:
            for k in range(26):
                A_[f'w{x}+{k} in E{y}']=(o[who[x]]+k)%26 in ENG[who[y]]
            for z in who:
                if x<z:
                    A_[f'w{x}+w{z} in E{y}']=(o[who[x]]+o[who[z]])%26 in ENG[who[y]]
                if x!=z:
                    A_[f'w{x}-w{z} in E{y}']=(o[who[x]]-o[who[z]])%26 in ENG[who[y]]
    tr=enc_letter(0,o)[1]
    for k in range(26):
        x_,tr=enc_letter(k,o)
        for y in who:
            A_[f'trace{k} in{y} < out']=tr[who[y]][0]<tr[who[y]][1]
            A_[f'trace{k} out{y} in E']=tr[who[y]][1] in ENG[who[y]]
        A_[f'enc{k} odd']=x_&1
    return A_
tabs=[atoms(o,u) for k,o,u,c in obs]
names=list(tabs[0]); M_=np.array([[bool(t[n]) for t in tabs] for n in names])
y=np.array([c for *_,c in obs],bool)
err=(M_^y).sum(1); err=np.minimum(err,len(y)-err)
o_=np.argsort(err)
print('atoms',len(names),'best single',[(names[i],int(err[i])) for i in o_[:8]])
# pairs: any 2-input boolean function
ones=M_.astype(np.int32); Y=y.astype(np.int32)
cnt={}
for p,q in ((1,1),(1,0),(0,1),(0,0)):
    X=(ones if p else 1-ones); Z=(ones if q else 1-ones)
    cnt[p,q]=(( X*Y)@Z.T, (X*(1-Y))@Z.T)
E=sum(np.minimum(a,b) for a,b in cnt.values())
print('best pair errors',E.min(),'count zero',int((E==0).sum())//2)
if E.min()==0:
    I,J=np.where(np.triu(E==0))
    for i,j in list(zip(I,J))[:40]: print(names[i],'|',names[j])
