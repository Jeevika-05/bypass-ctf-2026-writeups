from lib import *
def shares():
    j=load(40,1);p=j['p'];M={((x*x+17*x+9)%p,(x**3+3*x)%p):x for x in range(1,101)}
    pts=[(M[a,b],v) for a,b,v in j['shares']]
    c=ransac([[pow(x,i,p) for i in range(12)] for x,v in pts],[v for x,v in pts],p,len(pts)-9)
    return chk(j,','.join(map(str,c.tolist())))
def vm():
    f=load(40,2,'assembler-fixtures.json');T=load(40,2,'compound-traces.json');term=list(bytes.fromhex(load(40,2,'terminal.json')['exported']))
    prog=open('work/rec/40/2/program.bin','rb').read()
    order=[];mask=[]
    for s in range(3):
        c,l,k=max((c,l,k) for l in range(3) for k,c in Counter(bytes.fromhex(x['packed'])[s]^x['logical'][l] for x in f['fixtures']).most_common(1))
        assert c>=len(f['fixtures'])-4;order.append(l);mask.append(k)
    def dec(b):
        out=[]
        for i in range(0,len(b),3):
            o=[0]*3
            for s in range(3):o[order[s]]=b[i+s]^mask[s]
            out.append(o)
        return out
    N=16;names=['XOR','ADD','ROL','SWAP','MIX','MUL','XORMIX']
    Tr=[(list(bytes.fromhex(t['before'])),dec(bytes.fromhex(t['packed_stream'])),list(bytes.fromhex(t['exported_after']))) for t in T['traces']]
    Tr.sort(key=lambda t:len(t[1]));P=dec(prog);ops=sorted({q[0] for _,p,_ in Tr for q in p}|{q[0] for q in P});assert len(ops)==7,ops
    def step(r,n,a,b,inv=False):
        if n=='XOR':r[a]^=b
        elif n=='ADD':r[a]=(r[a]+(-b if inv else b))&255
        elif n=='ROL':s=(-b if inv else b)%8;r[a]=((r[a]<<s)|(r[a]>>(8-s)))&255
        elif n=='SWAP':r[a],r[b]=r[b],r[a]
        elif n=='MIX':r[a]=(r[a]+(-r[b] if inv else r[b]))&255
        elif n=='MUL':r[a]=r[a]*(pow(b|1,-1,256) if inv else b|1)&255
        else:r[a]^=r[b]
    fits=[]
    for q in itertools.permutations(names):
        M=dict(zip(ops,q));outs=[]
        for s,p,e in Tr:
            r=s[:]
            for o,a,b in p:
                if M[o] in('SWAP','MIX','XORMIX') and (b>=N or a==b):break
                step(r,M[o],a,b)
            else:
                if sorted(r)==sorted(e):outs.append(r);continue
            break
        else:fits.append((M,outs))
    assert len(fits)==1,len(fits);M,outs=fits[0];perm=[]
    for slot in range(N):
        c=[i for i in range(N) if all(o[i]==t[2][slot] for o,t in zip(outs,Tr))];assert len(c)==1;perm.append(c[0])
    r=[0]*N
    for slot,i in enumerate(perm):r[i]=term[slot]
    for o,a,b in P[::-1]:step(r,M[o],a,b,True)
    cs=lambda v:','.join(map(str,v))
    return '%s|%s|%s|%s|%s'%(bytes(r).hex(),cs(order),cs(mask),cs(perm),','.join('%d:%s'%(o,M[o]) for o in ops))
save(40,[shares(),vm()])
