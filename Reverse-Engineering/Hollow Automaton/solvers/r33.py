from lib import *
def align():
    j=load(33,1,'alignment.json');a=j['first'];b=j['second'];S=j['substitution'];D=j['deletion'];I=j['insertion'];n,m=len(a),len(b)
    d={}
    for i in range(n,-1,-1):
        for k in range(m,-1,-1):
            o=[]
            if i<n and k<m:c,s=d[i+1,k+1];o.append((c+S[a[i]][b[k]],'M'+s))
            if i<n:c,s=d[i+1,k];o.append((c+D[a[i]],'D'+s))
            if k<m:c,s=d[i,k+1];o.append((c+I[b[k]],'I'+s))
            d[i,k]=min(o) if o else (0,'')
    return '%d|%s'%d[0,0]
def vm():
    cal=load(33,2,'calibration.json')['compound_traces'];pr=load(33,2,'program.json')
    names=['XOR','ADD','ROL','SWAP','MIX','MUL','XORMIX']
    T=[(list(bytes.fromhex(t['before'])),t['instructions'],list(bytes.fromhex(t['exported_after']))) for t in cal]
    ops=sorted({q[0] for _,p,_ in T for q in p}|{q[0] for q in pr['instructions']});assert len(ops)==7
    def step(r,n,a,b,inv=False):
        if n=='XOR':r[a]^=b
        elif n=='ADD':r[a]=(r[a]+(-b if inv else b))&255
        elif n=='ROL':s=(-b if inv else b)%8;r[a]=((r[a]<<s)|(r[a]>>(8-s)))&255
        elif n=='SWAP':r[a],r[b]=r[b],r[a]
        elif n=='MIX':r[a]=(r[a]+(-r[b] if inv else r[b]))&255
        elif n=='MUL':r[a]=r[a]*(pow(b|1,-1,256) if inv else b|1)&255
        else:r[a]^=r[b]
    T.sort(key=lambda t:len(t[1]));print(len(T))
    fits=[]
    for q in itertools.permutations(names):
        M=dict(zip(ops,q));outs=[]
        for s,p,e in T:
            r=s[:]
            for o,a,b in p:
                n=M[o]
                if n in('SWAP','MIX','XORMIX') and (b>=20 or a==b):break
                step(r,n,a,b)
            else:
                if sorted(r)==sorted(e):outs.append(r);continue
            break
        else:fits.append((M,outs))
    assert len(fits)==1,len(fits);M,outs=fits[0]
    perm=[]
    for slot in range(20):
        c=[i for i in range(20) if all(o[i]==t[2][slot] for o,t in zip(outs,T))];assert len(c)==1,c;perm.append(c[0])
    term=bytes.fromhex(pr['exported_terminal']);r=[0]*20
    for slot,i in enumerate(perm):r[i]=term[slot]
    for o,a,b in pr['instructions'][::-1]:step(r,M[o],a,b,True)
    return '%s|%s|%s'%(bytes(r).hex(),','.join(map(str,perm)),','.join('%d:%s'%(o,M[o]) for o in ops))
save(33,[align(),vm()])
