import pickle,itertools,numpy as np
from collections import Counter,defaultdict,deque
tiles,members=pickle.load(open('tiles.pkl','rb'))
n=288
Y0,Y1,X0,X1=32,288,0,288   # skip title band
M=defaultdict(lambda: np.zeros((4,4),int))
for y in range(Y0,Y1):
    for x in range(X0,X1):
        d=tiles[y][x]
        for g,h in itertools.permutations(sorted(d),2):
            M[(g,h)][d[g],d[h]]+=1
def fmap(g,h):
    m=M[(g,h)]
    f=[int(m[i].argmax()) if m[i].sum() else -1 for i in range(4)]
    purity=m.max(axis=1).sum()/max(1,m.sum())
    return f,purity,m.sum()
groups=sorted(members)
adj=defaultdict(list)
for (g,h),m in list(M.items()):
    if m.sum()>=200: adj[g].append((m.sum(),h))
ref=29
# BFS by strongest edges
f2ref={ref:[0,1,2,3]}   # f2ref[g][r_g] = symbol in ref labeling
q=deque([ref]); 
while q:
    g=q.popleft()
    for _,h in sorted(adj[g],reverse=True):
        if h in f2ref: continue
        f,p,c=fmap(h,g)   # r_g given r_h  (map from h label to g label)
        if p<0.97 or -1 in f: continue
        f2ref[h]=[f2ref[g][f[i]] for i in range(4)]
        q.append(h)
print('aligned groups',len(f2ref),'of',len(groups), 'missing',[g for g in groups if g not in f2ref])
pickle.dump(f2ref,open('f2ref.pkl','wb'))
# consistency per tile
cons=Counter(); sym=np.full((n,n),-1,int)
for y in range(n):
    for x in range(n):
        d=tiles[y][x]
        s=[f2ref[g][r] for g,r in d.items() if g in f2ref]
        if not s: continue
        c=Counter(s).most_common(1)[0]
        sym[y,x]=c[0]; cons[(y>=Y0, c[1]==len(s))]+=1
print(cons)
np.save('sym.npy',sym)
print(np.bincount(sym[sym>=0]))
