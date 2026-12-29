import sys,itertools,hashlib,numpy as np
sym=np.load('sym.npy')
R0,C0,N=78,40,208
Q=sym[R0:R0+N,C0:C0+N]
assert (Q>=0).all()
def Xa(i,j): return hashlib.sha256(f"[{i},{j}]".encode()).digest()[0]%4
XA=np.array([[Xa(i,j) for j in range(16)] for i in range(16)])
laws={'add':(lambda a,b:(a+b)%4,lambda a,b:(a-b)%4),'xor':(lambda a,b:a^b,lambda a,b:a^b)}
for lawn,(op,inv) in laws.items():
  for perm in itertools.permutations(range(4)):
    V=np.array(perm)[Q]
    D=inv(V[:16,:16],XA)           # = R_i op C_j
    Ri=inv(D[:,0],D[0,0]*0)        # R_i op C_0 ; take C_0=0
    Cj=inv(D[0,:],D[0,0]) if lawn=='xor' else (D[0,:]-D[0,0])%4  # with R_0 = D00 (C0=0)
    # model: D_ij = Ri_i op Cj_j where Ri_i=D[i,0], Cj_j = D[0,j]-D[0,0]
    ok=all(op(D[i,0],Cj[j])==D[i,j] for i in range(16) for j in range(16))
    if ok: print('anchor consistent',lawn,perm)
