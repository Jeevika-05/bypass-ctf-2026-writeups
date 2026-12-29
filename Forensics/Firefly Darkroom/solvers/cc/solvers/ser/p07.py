import json,heapq,itertools,sys
o=json.load(open('page07.json'))['evidence'];g=o[0]['json'];net=o[1]['json']
lo,hi=g['period_range'];sched={}
for gt in g['gates']:
    sols=[]
    for p in range(lo,hi+1):
        for a in range(p):
            for s in range(1,p):
                bad=sum(((t-a)%p<s)!=bool(b) for t,b in gt['observations'])
                if bad==gt['faults']: sols.append((p,a,s))
    print(gt['gate'],gt['faults'],sols)
    sched[gt['gate']]=sols
sched1={k:v[0] for k,v in sched.items()}
assert all(len(v)==1 for v in sched.values())
gates=';'.join('%s:%d,%d,%d'%(k,*sched1[k]) for k in sorted(sched1))
print(gates)
nodes=net['nodes'];E=net['edges'];start,end=nodes[0],nodes[-1]
cp1,cp2=net['checkpoints'];maxE,maxR,dl=net['energy'],net['risk'],net['deadline']
pc,pd,fee=net['permit_color'],net['permit_discount'],net['change_fee']
out={}
for e in E: out.setdefault(e[1],[]).append(e)
def depart(t,gate):
    p,a,s=sched1[gate]
    while (t-a)%p>=s: t+=1
    return t
# state: (node,t,en,rk,mask,last,f1,f2,vu)
import collections
init=(start,0,0,0,0,-1,int(start==cp1),int(start==cp2),0)
dist={init:0};pq=[(0,init)];
def nxt(st,e):
    node,t,en,rk,mask,last,f1,f2,vu=st
    _,o_,d_,toll,dur,ene,rsk,col,gate=e
    dep=depart(t,gate);arr=dep+dur
    if arr>dl or en+ene>maxE or rk+rsk>maxR: return []
    res=[]
    base=toll+(fee if (last!=-1 and last!=col) else 0)
    nf1=f1 or int(d_==cp1);nf2=f2 or int(d_==cp2)
    # voucher usable if f1 already (checkpoint reached before this edge departs)
    opts=[(base,vu,None)]
    if f1 and not vu and col==pc:
        opts.append((base-toll+max(toll-pd,0),1,e[0]))
    for c,v2,vid in opts:
        res.append((c,(d_,arr,en+ene,rk+rsk,mask|(1<<col),col,nf1,nf2,v2),vid))
    return res
while pq:
    c,st=heapq.heappop(pq)
    if c>dist[st]: continue
    for e in out.get(st[0],[]):
        for dc,ns,vid in nxt(st,e):
            if c+dc<dist.get(ns,10**9): dist[ns]=c+dc;heapq.heappush(pq,(c+dc,ns))
fin=[(c,s) for s,c in dist.items() if s[0]==end and s[4]==15 and s[6] and s[7] and s[8]]
best=min(c for c,s in fin);print('min cost',best,len(dist))
# enumerate all optimal paths: DFS with exact DP pruning via dist
# compute set of states that can reach an optimal final along tight edges (reverse BFS)
rev=collections.defaultdict(list)
for st,c in dist.items():
    for e in out.get(st[0],[]):
        for dc,ns,vid in nxt(st,e):
            if dist.get(ns)==c+dc: rev[ns].append((st,e,vid))
goals=[s for c,s in fin if c==best]
paths=[]
def back(st,acc):
    if st==init: paths.append(acc[::-1]);return
    for pst,e,vid in rev[st]: back(pst,acc+[(e,vid,st)])
for gst in goals: back(gst,[])
print('optimal paths',len(paths))
cands=[]
for p in paths:
    nodesq=[start]+[e[2] for e,_,_ in p];arr=p[-1][2][1];vid=[v for _,v,_ in p if v][0]
    cands.append((arr,nodesq,vid))
cands.sort();arr,ns,vid=cands[0];print(cands[0])
ans='%s|%s|%s|%d|%d'%(gates,'>'.join(ns),vid,best,arr)
print(ans);open('ans/7.txt','w').write(ans)
