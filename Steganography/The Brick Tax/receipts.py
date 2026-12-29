import io,contextlib
with contextlib.redirect_stdout(io.StringIO()): exec(open("jigsaw.py").read())
P=[]
for k,d in enumerate(D):
    r=d[10:]; frac=sum(32<=b<127 or b in (10,13) for b in r)/len(r)
    if frac>0.9: print(k,ser[k],cost[k],[min(c,key=c.get) for c in cand[k]],repr(r))
    else: P.append(k)
print('nonprintable',len(P))
for k in range(100):
    if D[k][10:12]!=b'' and int.from_bytes(D[k][10:12],'big')<5400: print('len?',k,int.from_bytes(D[k][10:12],'big'),ser[k],[min(c,key=c.get) for c in cand[k]])
