import itertools,hashlib,numpy as np
sym=np.load('sym.npy'); S=sym[78:78+208,40:40+208]
P=list(itertools.permutations(range(4)))
inv=lambda p:tuple(sorted(range(4),key=lambda i:p[i]))
X=np.array([[hashlib.sha256(f"[{i},{j}]".encode()).digest()[0]%4 for j in range(16)] for i in range(16)])
dR={i:set(P) for i in range(16)}; dC={j:set(P) for j in range(16)}
dR[0]={(0,1,2,3)}
ch=True
while ch:
    ch=False
    for i in range(16):
        for j in range(16):
            x,y=X[i,j],S[i,j]
            nr={r for r in dR[i] if any(r[c[x]]==y for c in dC[j])}
            nc={c for c in dC[j] if any(r[c[x]]==y for r in dR[i])}
            if nr!=dR[i] or nc!=dC[j]: ch=True; dR[i]=nr; dC[j]=nc
print('R sizes',[len(dR[i]) for i in range(16)]); print('C sizes',[len(dC[j]) for j in range(16)])

R={i:next(iter(dR[i])) for i in range(16)}; C={j:next(iter(dC[j])) for j in range(16)}
for i in range(16,208):
    c=[r for r in P if all(r[C[j][j%4]]==S[i,j] for j in range(8))]
    if len(c)!=1: print('R amb',i,len(c))
    R[i]=c[0] if c else None
for j in range(16,208):
    c=[p for p in P if all(R[i][p[i%4]]==S[i,j] for i in range(8))]
    if len(c)!=1: print('C amb',j,len(c))
    C[j]=c[0] if c else None
Ri={i:inv(R[i]) for i in R}; Ci={j:inv(C[j]) for j in C}
Xd=np.zeros((208,208),int)
for i in range(208):
    for j in range(208): Xd[i,j]=Ci[j][Ri[i][S[i,j]]]
# check bands
def q2b(q): 
    v=0
    for a in q: v=v*4+int(a)
    return v
bad=0
for i in range(16,208):
    idx=Xd[i,8:12]; chk=Xd[i,12:16]
    exp=[sum(idx)%4, int(np.bitwise_xor.reduce(idx)),3,2]
    if list(chk)!=exp: bad+=1
print('left band check failures',bad,'sample idx',[q2b(Xd[i,8:12]) for i in range(16,26)])
bad=0
for j in range(16,208):
    idx=Xd[8:12,j]; chk=Xd[12:16,j]
    exp=[sum(idx)%4, int(np.bitwise_xor.reduce(idx)),3,2]
    if list(chk)!=exp: bad+=1
print('top band check failures',bad,'sample idx',[q2b(Xd[8:12,j]) for j in range(16,26)])
np.save('Xd.npy',Xd)
inner=Xd[16:,16:]
for name,seq in {'row':inner.flatten(),'col':inner.T.flatten()}.items():
    bs=bytes(q2b(seq[k:k+4]) for k in range(0,len(seq),4))
    print(name,bs[:40])
    open(f'inner_{name}.bin','wb').write(bs)
