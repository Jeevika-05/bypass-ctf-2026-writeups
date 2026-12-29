import csv,json,itertools,hashlib
rows=list(csv.reader(open('Seraphite_Headcount.csv')))
cen=[json.loads(r[2]) for r in rows if r[0]=='census']
# 1 Latin square
a=cen[0];n=a['size'];sums=a['sums'];sols=[]
for r in a['givens']: pass
def ok_partial(g):
    for r,c,r2,c2,s in sums:
        if g[r][c] and g[r2][c2] and g[r][c]+g[r2][c2]!=s: return False
    return True
g=[[0]*n for _ in range(n)]
for gv in a['givens']: g[gv[0]][gv[1]]=gv[2]
def rec(k):
    if k==n*n: sols.append([r[:] for r in g]);return
    r,c=divmod(k,n)
    if g[r][c]: return rec(k+1)
    for v in range(1,n+1):
        if v in g[r][:c] or any(g[i][c]==v for i in range(r)): continue
        g[r][c]=v
        if ok_partial(g): rec(k+1)
        g[r][c]=0
rec(0);print('latin sols',len(sols));A1=sols[0]
# 2 procession
b=cen[1];N=b['residents'];s2=[]
for p in itertools.permutations(range(N)):
    pos={x:i for i,x in enumerate(p)}
    if all(pos[y]-pos[x]==d for x,y,d in b['offsets']): s2.append(list(p))
print('line sols',len(s2),s2);A2=s2[0]
# 3 witnesses
c=cen[2];W=c['witnesses'];s3=[]
for m in range(1<<W):
    bits=[(m>>i)&1 for i in range(W)]
    if all(sum(bits[i] for i in grp)==k for grp,k in c['counts']) and all(bits[w]==v for w,v in c.get('anchors',[])): s3.append(bits)
print('wit sols',len(s3),s3);A3=s3[0]
ans=[A1,A2,A3]
js=json.dumps(ans,separators=(',',':'));print(js)
tok=hashlib.sha256(js.encode()).hexdigest();print(tok)
open('token.txt','w').write(tok)
