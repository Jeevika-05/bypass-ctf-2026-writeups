"""One solver per puzzle type: fn(obs: {name: json}, puzzle) -> canonical answer string."""
import itertools, random, json
import numpy as np
REG={}
def reg(name):
    def f(fn): REG[name]=fn; return fn
    return f

@reg('Polyform Foundry')
def polyform(obs,q):
    d=obs['foundry.json']; W,H=d['width'],d['height']
    free={(x,y) for x in range(W) for y in range(H)}-{tuple(h) for h in d['holes']}
    place={}
    for pid,cells in d['pieces'].items():
        ax,ay=d['anchors'][pid]; out=set()
        for sw,sx,sy in itertools.product((0,1),(1,-1),(1,-1)):
            t=[((y if sw else x)*sx,(x if sw else y)*sy) for x,y in cells]
            for tx,ty in t:                       # this cell sits on the anchor
                s=frozenset((x-tx+ax,y-ty+ay) for x,y in t)
                if s<=free and not any(tuple(d['anchors'][o])in s for o in d['anchors'] if o!=pid): out.add(s)
        place[pid]=list(out)
    cols={('p',p) for p in place}|{('c',c) for c in free}
    rows={(p,i):[('p',p)]+[('c',c) for c in s] for p,l in place.items() for i,s in enumerate(l)}
    X={c:set() for c in cols}
    for r,l in rows.items():
        for c in l: X[c].add(r)
    sols=[]
    def search(sol):
        if len(sols)>1: return
        if not X: sols.append(list(sol)); return
        c=min(X,key=lambda c:len(X[c]))
        for r in list(X[c]):
            removed=[]
            for j in rows[r]:
                for i in X[j]:
                    for k in rows[i]:
                        if k!=j: X[k].remove(i)
                removed.append(X.pop(j))
            sol.append(r); search(sol); sol.pop()
            for j in reversed(rows[r]):
                X[j]=removed.pop()
                for i in X[j]:
                    for k in rows[i]:
                        if k!=j: X[k].add(i)
    search([])
    assert len(sols)==1,len(sols)
    got={p:place[p][i] for p,i in sols[0]}
    return '|'.join(p+':'+','.join('%d.%d'%c for c in sorted(got[p],key=lambda c:(c[1],c[0]))) for p in sorted(got))

@reg('Interaction Ghost')
def ghost(obs,q):
    d=obs['samples.json']; rows=d['rows']; F=d['features']; need=len(rows)-d['corrupt_rows']
    X=np.array([r['features'] for r in rows],float); y=np.array([r['output'] for r in rows],float)
    rng=random.Random(1); found={}
    As={(i,j):np.column_stack([np.ones(len(rows)),X,X[:,i]*X[:,j]]) for i,j in itertools.combinations(range(F),2)}
    for trial in range(1500):
        for (i,j),A in As.items():
            s=rng.sample(range(len(rows)),F+2)
            try: c=np.linalg.solve(A[s],y[s])
            except np.linalg.LinAlgError: continue
            cr=np.round(c)
            if np.abs(c-cr).max()>1e-6 or np.abs(cr).max()>d['bound'] or cr[-1]==0: continue
            ok=np.abs(A@cr-y)<0.5
            if ok.sum()>=need: found[(i,j,tuple(int(v) for v in cr))]=[rows[k]['id'] for k in range(len(rows)) if not ok[k]]
        if found and trial>300: break
    assert len(found)==1,found
    (i,j,c),bad=next(iter(found.items()))
    return '%d,%d|%s|%s'%(i,j,','.join(map(str,c)),','.join(sorted(bad)))

# ---- modular linear algebra / polynomials (coefficients constant-first) ----
def solve_mod(A,b,p):
    """Return (particular solution, nullspace basis) of A x = b mod p, or None."""
    n=len(A[0]); M=[[v%p for v in r]+[c%p] for r,c in zip(A,b)]; piv=[]; r=0
    for c in range(n):
        k=next((i for i in range(r,len(M)) if M[i][c]),None)
        if k is None: continue
        M[r],M[k]=M[k],M[r]; inv=pow(M[r][c],-1,p); M[r]=[v*inv%p for v in M[r]]
        for i in range(len(M)):
            if i!=r and M[i][c]:
                f=M[i][c]; M[i]=[(a-f*z)%p for a,z in zip(M[i],M[r])]
        piv.append(c); r+=1
        if r==len(M): break
    if any(M[i][n] for i in range(r,len(M))): return None
    x=[0]*n
    for i,c in enumerate(piv): x[c]=M[i][n]
    null=[]
    for fc in sorted(set(range(n))-set(piv)):
        v=[0]*n; v[fc]=1
        for i,c in enumerate(piv): v[c]=-M[i][fc]%p
        null.append(v)
    return x,null
def trim(a):
    while a and a[-1]==0: a=a[:-1]
    return a
def pdivmod(a,b,p):
    a=trim([v%p for v in a]); b=trim(b); q=[0]*max(0,len(a)-len(b)+1); inv=pow(b[-1],-1,p)
    while len(a)>=len(b):
        f=a[-1]*inv%p; s=len(a)-len(b); q[s]=f
        for i,v in enumerate(b): a[s+i]=(a[s+i]-f*v)%p
        a=trim(a)
    return q,a
def pgcd(a,b,p):
    a,b=trim(a),trim(b)
    while b: a,b=b,pdivmod(a,b,p)[1]
    inv=pow(a[-1],-1,p); return [v*inv%p for v in a]
def peval(c,x,p):
    r=0
    for v in reversed(c): r=(r*x+v)%p
    return r
csv=lambda v:','.join(map(str,v))

@reg('Numbered Shares')
def shares(obs,q):
    d=obs['observations.json']; p=d['p']; deg,e=11,9
    table={((x*x+17*x+9)%p,(x**3+3*x)%p):x for x in range(1,101)}
    pts=[(table[(a,b)],y) for a,b,y in d['shares']]
    A=[[pow(x,i,p) for i in range(deg+e+1)]+[-y*pow(x,i,p) for i in range(e)] for x,y in pts]
    s=solve_mod(A,[y*pow(x,e,p) for x,y in pts],p)[0]
    Q,E=s[:deg+e+1],s[deg+e+1:]+[1]
    f,rem=pdivmod(Q,E,p); assert not rem
    f=(f+[0]*12)[:deg+1]; ans=csv(f)
    import hashlib
    if 'answer_sha256' in d: assert hashlib.sha256(ans.encode()).hexdigest()==d['answer_sha256']
    return ans

@reg('Rational Refraction')
def rational(obs,q):
    d=obs['fractional.json']; p=d['prime']; dn,dd,e=d['numerator_degree'],d['denominator_degree'],d['faults']
    A=[[pow(x,i,p) for i in range(dn+e+1)]+[-y*pow(x,i,p) for i in range(dd+e)] for x,y in d['rows']]
    s=solve_mod(A,[y*pow(x,dd+e,p) for x,y in d['rows']],p)[0]
    N,D=s[:dn+e+1],s[dn+e+1:]+[1]
    g=pgcd(N,D,p); N,r1=pdivmod(N,g,p); D,r2=pdivmod(D,g,p); assert not r1 and not r2
    inv=pow(D[-1],-1,p); N=[v*inv%p for v in trim(N)]; D=[v*inv%p for v in trim(D)]
    N=(N+[0]*(dn+1))[:dn+1]; assert len(D)==dd+1
    bad=sorted(x for x,y in d['rows'] if peval(D,x,p)==0 or peval(N,x,p)*pow(peval(D,x,p),-1,p)%p!=y)
    assert len(bad)==e
    return csv(N)+'|'+csv(D)+'|'+csv(bad)

@reg('Serial Operators')
def serial(obs,q):
    d=obs['observations.json']; p=d['p']; F={}
    for l in set(d['program']):
        pts=[(x,y) for k,x,y in d['probes'] if k==l]
        best=None
        for (x1,y1),(x2,y2) in itertools.combinations(pts,2):
            if x1==x2: continue
            a=(y1-y2)*pow(x1-x2,-1,p)%p; b=(y1-a*x1)%p
            n=sum((a*x+b)%p==y for x,y in pts)
            if not best or n>best[0]: best=(n,a,b)
        F[l]=best[1:]
    v=d['terminal']
    for l in reversed(d['program']):
        a,b=F[l]; v=(v-b)*pow(a,-1,p)%p
    ans=str(v)
    check_sha(d,ans); return ans

def check_sha(d,ans):
    import hashlib
    if isinstance(d,dict) and 'answer_sha256' in d: assert hashlib.sha256(ans.encode()).hexdigest()==d['answer_sha256'],'sha mismatch '+ans[:80]

def ppm(o):
    import base64
    b=base64.b64decode(o['base64']) if isinstance(o,dict) else o
    parts=b.split(b'\n',3); w,h=map(int,parts[1].split())
    return np.frombuffer(parts[3],np.uint8).reshape(h,w,3).astype(int)

@reg('Mosaic of Salt: Damaged Tesserae')
def mosaic(obs,q):
    d=obs['mural-card.json']; n=d['size']; thr=d['threshold']
    tiles={k.split('/')[1][:-4]:ppm({'base64':v['base64']} if isinstance(v,dict) else v) for k,v in obs.items() if k.startswith('tiles/')}
    ids=sorted(tiles); E={}; dark={}
    for t in ids:
        for k in range(4):
            im=np.rot90(tiles[t],-k)
            e=[im[0,1:-1],im[1:-1,-1],im[-1,::-1][1:-1],im[::-1,0][1:-1]]   # N E S W, clockwise
            E[t,k]=e; dark[t,k]=[bool(x.max()<=6) for x in e]
    opts=[(t,k) for t in ids for k in range(4)]
    border=lambda r,c:[r==0,c==n-1,r==n-1,c==0]
    dom={(r,c):{o for o in opts if dark[o]==border(r,c)} for r in range(n) for c in range(n)}
    dom[0,0]={o for o in dom[0,0] if o[0]==d['anchor']}
    idx={o:i for i,o in enumerate(opts)}
    M={s:np.array([E[o][s] for o in opts]).reshape(len(opts),-1,3) for s in range(4)}
    compat={}
    for s,t in ((1,3),(2,0)):
        C=np.array([np.abs(M[s][i][None]-M[t][:,::-1]).sum((1,2)) for i in range(len(opts))])<=thr
        compat[s]=C
        compat[t]=C.T
    nb=((-1,0,0),(0,1,1),(1,0,2),(0,-1,3))
    def search(dom,done):
        if len(done)==n*n: return done
        cell=min((c for c in dom if c not in done),key=lambda c:len(dom[c]))
        for o in sorted(dom[cell]):
            new=dict(dom); new[cell]={o}; ok=True
            for c in new:
                if c!=cell: new[c]={x for x in new[c] if x[0]!=o[0]}
            for dr,dc,s in nb:
                c=(cell[0]+dr,cell[1]+dc)
                if c in new and c not in done:
                    new[c]={x for x in new[c] if compat[s][idx[o],idx[x]]}
            if all(new[c] for c in new):
                res=search(new,{**done,cell:o})
                if res: return res
        return None
    sol=search(dom,{})
    return ','.join('%s:%d'%sol[r,c] for r in range(n) for c in range(n))

try:
    from ortools.sat.python import cp_model
except ImportError:
    cp_model = None
def cpsolve(m,vars_,unique=True,limit=300):
    s=cp_model.CpSolver(); s.parameters.max_time_in_seconds=limit; s.parameters.num_workers=8
    st=s.solve(m); assert st in (cp_model.OPTIMAL,cp_model.FEASIBLE),s.status_name(st)
    return [s.value(v) for v in vars_]

@reg('Cipher Cages')
def cages(obs,q):
    d=obs['cages.json']; n=d['size']; m=cp_model.CpModel()
    v=[m.new_int_var(1,n,'') for _ in range(n*n)]
    for i in range(n):
        m.add_all_different(v[i*n:i*n+n]); m.add_all_different(v[i::n])
    for c in d['cages']: m.add(sum(v[i] for i in c['cells'])==c['sum'])
    for i,x in d['givens']: m.add(v[i]==x)
    ans=''.join(map(str,cpsolve(m,v))); check_sha(d,ans); return ans

@reg('Broken Telegraph: Lost Codebook')
def telegraph(obs,q):
    import zlib
    d=obs['telegraph.json']; L=d['partial_lengths']; miss=sorted(k for k in L if L[k] is None)
    bits=[int(b) for b in d['transmitted_bits']]; n=len(bits); nl=d['lanes']
    order=[i for r in range(nl) for i in range(r,n,nl)]
    bursts=[[(s,l) for l in d['burst_lengths'] for s in range(a,b-l+1)] for a,b in d['burst_windows']]
    res=set()
    for perm in set(itertools.permutations(d['erased_length_multiset'])):
        T={**L,**dict(zip(miss,perm))}
        code=0; prev=0; tab={}
        for ch,l in sorted(T.items(),key=lambda kv:(kv[1],kv[0])):
            code<<=l-prev; prev=l; tab[format(code,'0%db'%l)]=ch; code+=1
        for b1,b2 in itertools.product(*bursts):
            t=bits[:]
            for s,l in (b1,b2):
                for i in range(s,s+l): t[i]^=1
            o=[0]*n
            for k,i in enumerate(order): o[i]=t[k]
            out=[]; cur=''
            for b in o:
                cur+='01'[b]
                if cur in tab:
                    out.append(tab[cur]); cur=''
                    if len(out)>d['plaintext_length']: break
                elif len(cur)>16: break
            txt=''.join(out)
            if not cur and len(txt)==d['plaintext_length'] and zlib.crc32(txt.encode())==d['crc32']:
                res.add(txt+'|%d:%d,%d:%d|'%(b1+b2)+','.join('%s:%d'%(c,T[c]) for c in miss))
    assert len(res)==1,res
    ans=res.pop(); check_sha(d,ans); return ans

@reg('Serpentine Film')
def film(obs,q):
    d=obs['observations.json']; W=d['width']; A=d['alphabet']
    rows={y:(px,mk^17) for y,px,mk in d['rows']}
    cands=[]
    for mode in itertools.product((0,1),(0,1),(0,1)):
        rev,mm,when=mode
        flat=[]
        for y in range(len(rows)):
            px,mk=rows[y]
            if y%2 and rev: px=px[::-1]
            flat+=[(v^mk) if mm==0 else (v-mk)%32 for v in px]
        s=''.join(A[flat[i]] for i in d['indices'])
        cands.append(s)
    for s in cands:
        import hashlib
        if hashlib.sha256(s.encode()).hexdigest()==d['answer_sha256']: return s
    raise AssertionError(cands)

@reg('Column Cipher')
def column(obs,q):
    d=obs['observations.json']; P=d['probes']; N=7
    pairs=[(p[i:i+N],c[i:i+N]) for p,c in P for i in range(0,len(p),N)]
    opts=[]
    for j in range(N):          # cipher position j <- plaintext position i
        o=[]
        for i in range(N):
            m={}
            if all(m.setdefault(p[i],c[j])==c[j] for p,c in pairs): o.append(i)
        opts.append(o)
    res=set()
    for perm in itertools.product(*opts):
        if len(set(perm))<N: continue
        m={}
        if not all(m.setdefault(p[perm[j]],c[j])==c[j] for p,c in pairs for j in range(N)): continue
        if len(set(m.values()))!=len(m): continue
        inv={v:k for k,v in m.items()}
        ct=d.get('ciphertext') or d.get('target'); out=''
        for b in range(0,len(ct),N):
            blk=['?']*N
            for j in range(N): blk[perm[j]]=inv[ct[b+j]]
            out+=''.join(blk)
        res.add(out)
    assert len(res)==1,res
    ans=res.pop()[:d['length']]; check_sha(d,ans); return ans

def bw(pts,deg,e,p):
    """Berlekamp-Welch: polynomial of degree<=deg agreeing with all but <=e points."""
    A=[[pow(x,i,p) for i in range(deg+e+1)]+[-y*pow(x,i,p) for i in range(e)] for x,y in pts]
    r=solve_mod(A,[y*pow(x,e,p) for x,y in pts],p)
    assert r
    s=r[0]; Q,E=s[:deg+e+1],s[deg+e+1:]+[1]
    f,rem=pdivmod(Q,E,p); assert not rem
    return (f+[0]*(deg+1))[:deg+1]

@reg('Field of Mirrors')
def mirrors(obs,q):
    from sympy import primerange
    b=obs['bench.json']; d=obs['mirrors.json']; deg=d['degree']
    lo,hi=b['prime_interval']
    good=[p for p in primerange(lo,hi+1) if sum((a*bb+c)%p==r for a,bb,c,r in b['register_tests'])>=len(b['register_tests'])-b['register_faults']]
    assert len(good)==1; p=good[0]
    T=b['tag_calibration']; sols=set()
    for (x1,t1),(x2,t2) in itertools.combinations(T,2):
        if (x1-x2)%p==0: continue
        g=(t1-t2)*pow(x1-x2,-1,p)%p; o=(t1-g*x1)%p
        if sum((g*x+o)%p==t for x,t in T)>=len(T)-b['tag_faults']: sols.add((g,o))
    assert len(sols)==1; g,o=sols.pop()
    ts=[r['tag'] for r in d['rows']]; xs=[(t-o)*pow(g,-1,p)%p for t in ts]
    e=d['corrupted_pairs']
    import hashlib
    cands=[]
    for pts in (ts,xs):
        try:
            S=bw([(t,sum(r['pair'])%p) for t,r in zip(pts,d['rows'])],deg,e,p)
            P=bw([(t,r['pair'][0]*r['pair'][1]%p) for t,r in zip(pts,d['rows'])],2*deg,e,p)
        except AssertionError: continue
        # D=(f-g)^2 = S^2-4P is a perfect square polynomial
        D=[0]*(2*deg+1)
        for i,a in enumerate(S):
            for j,c in enumerate(S): D[i+j]=(D[i+j]+a*c)%p
        D=trim([(u-4*v)%p for u,v in zip(D,P)])
        from sympy import sqrt_mod
        m=(len(D)-1)//2; lead=sqrt_mod(D[-1],p); R=[0]*(m+1); R[m]=lead; inv=pow(2*lead,-1,p)
        for k in range(m-1,-1,-1):
            s=sum(R[i]*R[m+k-i] for i in range(k+1,m) if 0<=m+k-i<=m)
            R[k]=(D[m+k]-s)*inv%p
        R+=[0]*(deg+1-len(R)); h=pow(2,-1,p)
        f1=[(a+r)*h%p for a,r in zip(S,R)]; f2=[(a-r)*h%p for a,r in zip(S,R)]
        bad=sorted(x for t,x,r in zip(pts,xs,d['rows']) if sorted((peval(f1,t,p),peval(f2,t,p)))!=sorted(r['pair']))
        if len(bad)!=e: continue
        lo_,hi_=sorted([f1,f2])
        cands.append('%d,%d,%d|'%(p,g,o)+csv(lo_)+'|'+csv(hi_)+'|'+csv(bad))
    for c in cands:
        if hashlib.sha256(c.encode()).hexdigest()==d.get('answer_sha256',b.get('answer_sha256')): return c
    return cands if len(cands)>1 else cands[0]

def raw(o):
    import base64
    return base64.b64decode(o['base64'])

@reg('Lane Permutation')
def lanes(obs,q):
    import hashlib
    d=obs['card.json']; W=d['width']
    cal=[(bytes.fromhex(a),bytes.fromhex(b)) for a,b in d['calibration']]
    perm=[];mask=[]
    for j in range(W):
        found=[(i,k) for i in range(W) for k in range(256) if sum(a[i]^k==b[j] for a,b in cal)>=len(cal)-d['faults']]
        assert len(found)==1,(j,found); perm.append(found[0][0]); mask.append(found[0][1])
    L=[raw(obs['lanes/%d.bin'%j]) for j in range(W)]
    out=bytearray(len(L[0])*W)
    for j in range(W):
        for r,v in enumerate(L[j]): out[r*W+perm[j]]=v^mask[j]
    data=bytes(out[:d['size']])
    assert hashlib.sha256(data).hexdigest()==d['archive_sha256']
    return data[256:304].decode('ascii')

@reg('Coupled Placement')
def placement(obs,q):
    d=obs['placement.json']; C=d['placement']; n=len(C); BIG=10**9
    C=np.array([[BIG if v is None else v for v in r] for r in C],np.int64)
    D=np.array(d['distance']); I=np.array(d['interaction'])
    head=3; tails=np.array(list(itertools.permutations(range(n-head))),np.int8)
    best=BIG; arg=None; ties=0
    for pre in itertools.permutations(range(n),head):
        rest=np.array([s for s in range(n) if s not in pre])
        P=np.empty((len(tails),n),np.int64); P[:,:head]=pre; P[:,head:]=rest[tails]
        cost=C[np.arange(n),P].sum(1)
        keep=cost<min(best+1,BIG); P=P[keep]; cost=cost[keep]
        for i in range(n):
            for j in range(i+1,n):
                if I[i,j]: cost=cost+I[i,j]*D[P[:,i],P[:,j]]
        if len(cost):
            m=cost.min()
            if m<best: best=int(m); arg=P[cost.argmin()].tolist(); ties=int((cost==m).sum())
            elif m==best: ties+=int((cost==m).sum())
    assert ties==1
    ans=csv(arg)+'|%d'%best; check_sha(d,ans); return ans

@reg('State Echo')
def echo(obs,q):
    import zlib, hashlib, ast
    d=obs['compound-traces.json']; r=obs['recording.json']
    S=d['states']; A=d['input_symbols']; T=d['traces']; n=len(S); k=len(A); si={s:i for i,s in enumerate(S)}
    m=cp_model.CpModel()
    out=[m.new_int_var(0,255,'') for _ in range(n*k)]; nxt=[m.new_int_var(0,n-1,'') for _ in range(n*k)]
    for s in range(n): m.add_all_different(out[s*k:s*k+k])
    soft=[]
    for t in T:
        st=m.new_constant(si[t['start']])
        for p,(ch,o) in enumerate(zip(t['inputs'],t['outputs'])):
            idx=m.new_int_var(0,n*k-1,''); m.add(idx==k*st+A.index(ch))
            ev=m.new_int_var(0,255,''); m.add_element(idx,out,ev)
            if p==1:
                b=m.new_bool_var(''); m.add(ev==o).only_enforce_if(b); m.add(ev!=o).only_enforce_if(~b); soft.append(b)
            else: m.add(ev==o)
            ns=m.new_constant(si[t['end']]) if p==len(t['inputs'])-1 else m.new_int_var(0,n-1,'')
            m.add_element(idx,nxt,ns); st=ns
    m.maximize(sum(soft))
    v=cpsolve(m,out+nxt); O,N=v[:n*k],v[n*k:]
    st=si[r['initial']]; msg=''
    for b in r['encoded']:
        a=O[st*k:st*k+k].index(b); msg+=A[a]; st=N[st*k+a]
    assert S[st]==r['terminal'] and zlib.crc32(msg.encode())==int(r['crc32'])
    table='\n'.join('%s,%s,%d,%s'%(S[s],A[a],O[s*k+a],S[N[s*k+a]]) for s in range(n) for a in range(k))
    return msg+'|'+hashlib.sha256(table.encode()).hexdigest()

@reg('Exponent Ledger')
def ledger(obs,q):
    d=obs['observations.json']; p=d['p']; E=[]
    for b,v in d['calibration']:
        x=1
        for e in range(65536):
            if x==v: break
            x=x*b%p
        assert e%2; E.append(e)
    ans=''.join(chr(pow(c,pow(E[j%8],-1,65536),p)) for j,c in enumerate(d['target']))
    check_sha(d,ans); return ans

@reg('Interference Spectrum')
def spectrum(obs,q):
    d=obs['spectrum-graph.json']; C=d['costs']; n=len(C); K=len(C[0]); m=cp_model.CpModel()
    x=[[m.new_bool_var('') for _ in range(K)] for _ in range(n)]
    for r in x: m.add_exactly_one(r)
    for a,b in d['edges']:
        for c in range(K): m.add_bool_or([~x[a][c],~x[b][c]])
    cost=sum(C[i][c]*x[i][c] for i in range(n) for c in range(K))
    flat=[v for r in x for v in r]
    best=sum(C[i][c]*val for (i,c),val in zip(itertools.product(range(n),range(K)),cpsolve((m.minimize(cost),m)[1],flat)))
    m.add(cost==best)
    m.minimize(sum(c*K**(n-1-i)*x[i][c] for i in range(n) for c in range(K)))
    v=cpsolve(m,flat)
    ans='%d|'%best+''.join(str(v[i*K:i*K+K].index(1)) for i in range(n))
    check_sha(d,ans); return ans

@reg('Fractional Press')
def press(obs,q):
    import zlib
    d=obs['press.json']; A=d['alphabet']; w=d['weights']; W=sum(w); cum=[sum(w[:i]) for i in range(len(w)+1)]
    tag=int(d['tag_hex'],16); den=1<<d['denominator_power']
    num,dn=tag,den; out=''
    for _ in range(d['length']):          # value = num/dn inside [0,1)
        t=num*W
        i=next(i for i in range(len(w)) if t<cum[i+1]*dn)
        out+=A[i]; num=t-cum[i]*dn; dn=dn*w[i]
    assert zlib.crc32(out.encode())==d['crc32']
    return out

@reg('Matching Vault')
def vault(obs,q):
    L=obs['left-register.json']['records']; d=obs['right-register.json']; R=d['records']; cal=d['calibration']
    need=len(cal)-d['calibration_faults']; T=[]
    for j in range(5):
        f=[(i,s,o) for i in range(5) for s in (1,-1) for o in {b[j]-s*a[i] for a,b in cal} if sum(s*a[i]+o==b[j] for a,b in cal)>=need]
        assert len(f)==1,(j,f); T.append(f[0])
    res=[]
    for l in L:
        v=[s*l['signature'][i]+o for i,s,o in T]
        hit=[r['id'] for r in R if sum(a==b for a,b in zip(v,r['signature']))>=4]
        assert len(hit)==1,hit; res.append((l['id'],hit[0]))
    assert len({b for a,b in res})==len(L)
    ans=','.join('%s:%s'%x for x in sorted(res)); check_sha(d,ans); return ans

def ransac_int(A,y,faults,lo,hi,seed=1,trials=200000):
    A=np.array(A,float); y=np.array(y,float); rng=random.Random(seed); n=A.shape[1]
    for _ in range(trials):
        s=rng.sample(range(len(y)),n)
        try: c=np.linalg.solve(A[s],y[s])
        except np.linalg.LinAlgError: continue
        cr=np.round(c)
        if np.abs(c-cr).max()<1e-6 and all(l<=v<=h for v,l,h in zip(cr,lo,hi)) and (np.abs(A@cr-y)>0.5).sum()<=faults:
            return [int(v) for v in cr]
    raise AssertionError('no model')

@reg('Resonance Kernel')
def resonance(obs,q):
    import zlib
    d=obs['impulse-calibration.json']; r=obs['shuffled-ring.json']; T=d['trials']
    clo,chi=d['coefficient_range']; blo,bhi=d['bias_range']
    c=ransac_int([s+[1] for s,v in T],[v for s,v in T],d['faults'],[1]+[clo]*8+[blo],[1]+[chi]*8+[bhi])
    k,bias=c[:9],c[9]; Y=r['samples']
    for rot in range(len(Y)):
        x=list(r['history_oldest_first'])
        for v in Y[rot:]+Y[:rot]:
            s=v-bias-sum(k[i]*x[-i] for i in range(1,9))
            if not 0<=s<128: break
            x.append(s)
        else:
            msg=''.join(map(chr,x[8:]))
            if zlib.crc32(msg.encode())==r['message_crc32']: return msg+'|'+csv(c)
    raise AssertionError('rotation')

def run_automaton(runs):
    """states of the regex 0* 1{r1} 0+ 1{r2} ... 0*; a None run means 1+."""
    trans=[]; state=0; start=0
    for i,r in enumerate(runs):
        trans.append((state,0,state))
        for j in range(r if r is not None else 1):
            trans.append((state,1,state+1)); state+=1
        if r is None: trans.append((state,1,state))
        if i<len(runs)-1: trans.append((state,0,state+1)); state+=1
    trans.append((state,0,state))
    return start,[state],trans

@reg('Ivory Mosaic: Missing Runs')
def nonogram(obs,q):
    d=obs['damaged-clues.json']; n=d['size']; m=cp_model.CpModel()
    g=[[m.new_bool_var('') for _ in range(n)] for _ in range(n)]
    for lines,clues in ((g,d['rows']),([list(c) for c in zip(*g)],d['columns'])):
        for line,c in zip(lines,clues):
            m.add(sum(line)==c['total'])
            s,f,t=run_automaton(c['runs']); m.add_automaton(line,s,f,t)
    h=n//2
    for cnt,(r0,c0) in zip(d['quadrants'],((0,0),(0,h),(h,0),(h,h))): m.add(sum(g[r][c] for r in range(r0,r0+h) for c in range(c0,c0+h))==cnt)
    m.add(sum(g[i][i] for i in range(n))==d['diagonals'][0]); m.add(sum(g[i][n-1-i] for i in range(n))==d['diagonals'][1])
    ans=''.join(map(str,cpsolve(m,[v for r in g for v in r]))); check_sha(d,ans); return ans

@reg('Unwritten Parities')
def parities(obs,q):
    import zlib
    d=obs['parity-card.json']; w=d['width']; N=w*w
    A=[];b=[]
    for i,v in d['known'].items() if isinstance(d['known'],dict) else d['known']:
        r=[0]*N; r[int(i)]=1; A.append(r); b.append(v)
    for p in d['parities']:
        r=[0]*N
        for i in p['cells']: r[i]^=1
        A.append(r); b.append(p['parity'])
    x,null=solve_mod(A,b,2); assert len(null)<=16
    hits=[]
    for bits in itertools.product((0,1),repeat=len(null)):
        v=x[:]
        for t,nv in zip(bits,null):
            if t: v=[a^c for a,c in zip(v,nv)]
        s=''.join(map(str,v))
        if zlib.crc32(s.encode())==d['checksum']: hits.append(s)
    assert len(hits)==1; return hits[0]

@reg('Mixed Radix')
def radix(obs,q):
    d=obs['observations.json']; B=d['bases']; n=len(B)
    def dig(v):
        o=[]
        for b in B: o.append(v%b); v//=b
        return o
    P=[(dig(v),e) for v,e in d['probes']]
    opts=[[i for i in range(n) if all(a[i]==e[j] for a,e in P)] for j in range(n)]
    perms=[p for p in itertools.product(*opts) if len(set(p))==n]
    res=set()
    for p in perms:
        a=[0]*n
        for j,i in enumerate(p): a[i]=d['target'][j]
        if all(x<b for x,b in zip(a,B)):
            v=0
            for x,b in zip(a[::-1],B[::-1]): v=v*b+x
            res.add(str(v))
    assert len(res)==1,res
    ans=res.pop(); check_sha(d,ans); return ans
