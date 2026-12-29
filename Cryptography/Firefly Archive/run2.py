import os, sys; HERE = os.path.dirname(os.path.abspath(__file__));  sys.path.insert(0, HERE)
import pickle, itertools, time
from jet_spec import K, P
import challenge as ch
Z, O = K(0), K(1)
jets = pickle.load(open(os.path.join(HERE,'jets.pkl'),'rb'))
A, Bq = jets['vellum'], jets['glass']

def rank_null(M, ncols):
    M = [r[:] for r in M]; piv=[]; r=0
    for c in range(ncols):
        p = next((i for i in range(r,len(M)) if M[i][c]), None)
        if p is None: continue
        M[r],M[p]=M[p],M[r]
        iv=M[r][c].inverse(); M[r]=[x*iv for x in M[r]]
        for i in range(len(M)):
            if i!=r and M[i][c]:
                f=M[i][c]; M[i]=[x-f*y for x,y in zip(M[i],M[r])]
        piv.append(c); r+=1
        if r==len(M): break
    free=[c for c in range(ncols) if c not in piv]
    basis=[]
    for f in free:
        v=[Z]*ncols; v[f]=O
        for i,c in enumerate(piv): v[c]=-M[i][f]
        basis.append(v)
    return basis

def conic_row(pt):
    x,y = pt[0],pt[1]
    return [x*x, x*y, y*y, x, y, O]

def find_curves(pts, nterms_row, size):
    """find size-subsets lying on a curve (null space nonempty)"""
    found = []
    rows = [nterms_row(p) for p in pts]
    ncols = len(rows[0])
    for sub in itertools.combinations(range(len(pts)), size):
        ns = rank_null([rows[i] for i in sub], ncols)
        if ns: found.append((sub, ns))
    return found

t=time.time()
# lines in P chart (A jets): sets of 6 collinear
linerow = lambda p: [p[0], p[1], O]
linesP = find_curves(A, linerow, 3)  # 3-subsets collinear -> merge
# merge collinear triples into lines
def merge(found, n):
    sets=[]
    for sub,ns in found:
        for s in sets:
            if set(sub) <= s: break
        else:
            # compute full set on this curve
            sets.append(set(sub))
    return sets
print('triples collinear in P', len(linesP), time.time()-t)

def lines_from(pts):
    fnd = find_curves(pts, linerow, 3)
    # lines: group triples by null vector (normalized)
    lines = {}
    for sub, ns in fnd:
        v = ns[0]; sc = next(a for a in v if a).inverse(); v = tuple(a*sc for a in v)
        lines.setdefault(v, set()).update(sub)
    return lines
LP = lines_from(A)
print('P lines', len(LP), sorted(len(s) for s in LP.values()))

t=time.time()
conics = find_curves(Bq, conic_row, 6)
print('6-subsets on conics', len(conics), time.time()-t)
conic_sets = {}
for sub, ns in conics:
    assert len(ns)==1
    v = ns[0]; sc = next(a for a in v if a).inverse(); v = tuple(a*sc for a in v)
    conic_sets.setdefault(v, set()).update(sub)
print('distinct conics', len(conic_sets), [len(s) for s in conic_sets.values()])
pickle.dump((LP, conic_sets), open(os.path.join(HERE,'struct.pkl'),'wb'))
