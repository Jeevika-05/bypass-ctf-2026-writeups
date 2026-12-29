import os, sys; HERE = os.path.dirname(os.path.abspath(__file__));  sys.path.insert(0, HERE)
import pickle, itertools, hashlib, hmac, json
from jet_spec import K, P, key_for, seal
import challenge as ch
Z, O = K(0), K(1)
jets = pickle.load(open(os.path.join(HERE,'jets.pkl'),'rb')); A, Bq = jets['vellum'], jets['glass']
LP, conic_sets = pickle.load(open(os.path.join(HERE,'struct.pkl'),'rb'))

def rank_null(M, ncols):
    M=[r[:] for r in M]; piv=[]; r=0
    for c in range(ncols):
        p=next((i for i in range(r,len(M)) if M[i][c]),None)
        if p is None: continue
        M[r],M[p]=M[p],M[r]; iv=M[r][c].inverse(); M[r]=[x*iv for x in M[r]]
        for i in range(len(M)):
            if i!=r and M[i][c]:
                f=M[i][c]; M[i]=[x-f*y for x,y in zip(M[i],M[r])]
        piv.append(c); r+=1
        if r==len(M): break
    free=[c for c in range(ncols) if c not in piv]; basis=[]
    for f in free:
        v=[Z]*ncols; v[f]=O
        for i,c in enumerate(piv): v[c]=-M[i][f]
        basis.append(v)
    return basis, piv

conic_vecs = list(conic_sets.keys())
# net = row space of the 7 conic vectors
ns_rank = rank_null([list(v) for v in conic_vecs], 6)
print('nullity of conic matrix (6 - net dim):', len(ns_rank[0]), 'pivots', len(ns_rank[1]))
# pick 3 independent conic vectors as basis
basis=[]
for v in conic_vecs:
    if len(basis)==3: break
    trial = basis+[list(v)]
    if len(rank_null(trial,6)[1])==len(trial): basis=trial
import random
random.seed(1)
while True:
    Mx=[[K(random.randrange(P)) for _ in range(3)] for _ in range(3)]
    if ch.determinant(Mx): break
q=[[sum((Mx[i][k]*basis[k][c] for k in range(3)),Z) for c in range(6)] for i in range(3)]
def apply_quad(pt):
    x,y=pt[0],pt[1]; row=[x*x,x*y,y*y,x,y,O]
    r=[sum((a*b for a,b in zip(qi,row)),Z) for qi in q]
    return (r[0]/r[2], r[1]/r[2])
phiQ = [apply_quad(p) for p in Bq]
# lines in phiQ chart
linerow = lambda p: [p[0],p[1],O]
rows=[linerow(p) for p in phiQ]
lines={}
for sub in itertools.combinations(range(21),3):
    ns,_=rank_null([rows[i] for i in sub],3)
    if ns:
        v=ns[0]; sc=next(a for a in v if a).inverse(); v=tuple(a*sc for a in v)
        lines.setdefault(v,set()).update(sub)
print('lines in Phi(Q):', len(lines), sorted(len(s) for s in lines.values()))
LQ = list(lines.values()); LPl = list(LP.values())
def pair_map(Ls, n=21):
    pm={}
    for j in range(n):
        inc=tuple(i for i,s in enumerate(Ls) if j in s); assert len(inc)==2, inc
        pm[j]=inc
    return pm
pmP = pair_map(LPl); pmQ_inv = {v:k for k,v in pair_map(LQ).items()}
def collinear3(a,b,c):
    return not ch.determinant([[A[i][0],A[i][1],O] for i in (a,b,c)])
JS=next(q4 for q4 in itertools.combinations(range(21),4) if not any(collinear3(*t) for t in itertools.combinations(q4,3)))
print('anchor points',JS)
found=None
for sigma in itertools.permutations(range(7)):
    # point j of A (on lines i1,i2) -> point of Q on lines sigma(i1),sigma(i2)
    corr={}
    ok=True
    for j,(i1,i2) in pmP.items():
        key=tuple(sorted((sigma[i1],sigma[i2])))
        corr[j]=pmQ_inv[key]
    # homography from 4 points: choose generic subset
    js=JS
    eqs=[]
    for j in js:
        x,y=A[j][0],A[j][1]; X,Y=phiQ[corr[j]]
        eqs.append([x,y,O,Z,Z,Z,-X*x,-X*y,-X]); eqs.append([Z,Z,Z,x,y,O,-Y*x,-Y*y,-Y])
    ns,_=rank_null(eqs,9)
    if len(ns)!=1: continue
    H=ns[0]
    good=True
    for j in range(21):
        x,y=A[j][0],A[j][1]
        u=H[0]*x+H[1]*y+H[2]; v=H[3]*x+H[4]*y+H[5]; w=H[6]*x+H[7]*y+H[8]
        if not w or u/w!=phiQ[corr[j]][0] or v/w!=phiQ[corr[j]][1]: good=False;break
    if good:
        found=(sigma,corr,H); print('match sigma',sigma); break
assert found
sigma,corr,H=found
Hm=[H[0:3],H[3:6],H[6:9]]
# Psi = H^{-1} o Phi  -> pull back B jets
def inv3(m):
    c=[ch.cross(m[1],m[2]), ch.cross(m[2],m[0]), ch.cross(m[0],m[1])]
    det=ch.determinant(m); di=det.inverse()
    return [[c[j][i]*di for j in range(3)] for i in range(3)]
Hinv=inv3(Hm)
pulled=[ch.transform_jet(ch.transform_quadratic_jet(j,q),Hinv) for j in Bq]
Aidx={ (j[0],j[1]):j for j in A}
slope_ok=0; records=[]
for pj in pulled:
    a=Aidx[(pj[0],pj[1])]
    if pj[2]==a[2]: slope_ok+=1
    records.append((pj[0],pj[1],pj[3]-a[3]))
print('points matched, slope matches:', slope_ok, '/21')
key=key_for(records)
inst=json.load(open(os.path.join(HERE,'instance.json')))['seal']
ct=bytes.fromhex(inst['ciphertext'])
mac=hmac.digest(key,b'jet-switch/v1/mac/'+ct,'sha256')
print('mac ok', mac.hex()==inst['mac'])
pad=hashlib.shake_256(b'jet-switch/v1/pad/'+key).digest(len(ct))
print(bytes(a^b for a,b in zip(ct,pad)))
