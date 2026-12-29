from lib import *
import wave,zlib
def spec():
    j=load(37,1,'terminal-card.json')
    def rd(f):
        w=wave.open('work/rec/37/1/%s.wav'%f);return np.frombuffer(w.readframes(w.getnframes()),'<i2').astype(float)
    tr=rd('training');rc=rd('recording');L=len(tr)//32;k=L/j['nominal_training_samples'];F=j['nominal_frequency_candidates'];A=j['alphabet']
    def prep(x):
        t=np.arange(len(x))/8000
        C=np.array([np.concatenate([[0],np.cumsum(x*np.exp(-2j*np.pi*f/k*t))]) for f in F]);E=np.concatenate([[0],np.cumsum(x*x)]);return C,E
    C,E=prep(tr);book={}
    for i,s in enumerate(j['training_symbols']):
        P=np.abs(C[:,(i+1)*L]-C[:,i*L])**2;a,b=sorted(np.argsort(P)[-2:]);assert (a,b) not in book;book[a,b]=s
    C,E=prep(rc);n=6+j['payload_symbols']+7;cands=[]
    for d in j['actual_duration_delta_candidates']:
        for sh,lg in ((L,L+d),(L-d//2,L-d//2+d),(L-d,L)):
            for first in (0,1):
                dur=[(sh,lg)[(i+first)%2] for i in range(n)];off=np.concatenate([[0],np.cumsum(dur)])
                for s in range(j['start_interval'][0],j['start_interval'][1]+1):
                    b=s+off
                    if b[-1]>len(rc):break
                    P=np.abs(C[:,b[1:]]-C[:,b[:-1]])**2;top=np.sort(P,axis=0)[-2:].sum(0);sc=(top/((E[b[1:]]-E[b[:-1]]+1)*dur)).sum()
                    cands.append((sc,s,sh,lg,first))
    cands.sort(reverse=True)
    for sc,s,sh,lg,first in cands[:400]:
        b=s+np.concatenate([[0],np.cumsum([(sh,lg)[(i+first)%2] for i in range(n)])])
        P=np.abs(C[:,b[1:]]-C[:,b[:-1]])**2
        out=''.join(book.get(tuple(sorted(np.argsort(P[:,i])[-2:])),'?') for i in range(n))
        msg=out[6:-7]
        if out[:6]==j['sync'] and '?' not in out:
            c=zlib.crc32(msg.encode());cr=''.join(A[(c>>(5*q))&31] for q in range(6,-1,-1))
            if cr==out[-7:]:
                inv={v:p for p,v in book.items()};return msg+'|'+','.join('%d/%d'%(F[inv[c]][0] if False else F[inv[c][0]],F[inv[c][1]]) for c in A)
    print('best',cands[:3],out)
def half():
    j=load(37,2);J=lambda v:json.loads(v) if isinstance(v,str) else v;prog=J(j['program']);term=J(j['terminal']);P=j['probes']
    names=['XOR','ADD','ROT','SWAP','MIX','MUL','ANDXOR'];ops=sorted({q[0] for _,p,_ in P for q in p}|{q[0] for q in prog})
    def step(r,n,a,b,inv=False):
        if n=='XOR':r[a]^=b
        elif n=='ADD':r[a]=(r[a]+(-b if inv else b))&0xffff
        elif n=='ROT':s=(-b if inv else b)%16;r[a]=((r[a]<<s)|(r[a]>>(16-s)))&0xffff
        elif n=='SWAP':r[a],r[b]=r[b],r[a]
        elif n=='MIX':r[a]=(r[a]+(-r[b] if inv else r[b]))&0xffff
        elif n=='MUL':r[a]=r[a]*(pow(2*b+1,-1,65536) if inv else 2*b+1)&0xffff
        else:r[a]^=r[b]&0xfff0
    fits=[]
    for q in itertools.permutations(names):
        M=dict(zip(ops,q))
        for s,p,e in P:
            r=s[:]
            for o,a,b in p:
                if M[o] in('SWAP','MIX','ANDXOR') and (b>=len(r) or a==b):break
                step(r,M[o],a,b)
            else:
                if r==e:continue
            break
        else:fits.append(M)
    assert len(fits)==1,len(fits);M=fits[0];r=term[:]
    for o,a,b in prog[::-1]:step(r,M[o],a,b,True)
    return chk(j,','.join(map(str,r)))
a=spec();assert a;save(37,[a,half()])
