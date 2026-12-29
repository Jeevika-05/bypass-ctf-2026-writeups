from lib import *
from sympy.ntheory.modular import crt
def tree():
    j=load(8,1,'echo-ranges.json');d=defaultdict(Counter)
    for a,b,h in j['replicates']:d[frozenset((a,b))][h]+=1
    print(Counter(tuple(sorted(c.values(),reverse=True))[:2] for c in d.values()))
    D={k:c.most_common(1)[0][0] for k,c in d.items()};cl=[frozenset([l]) for l in j['leaves']];out=[]
    for h in sorted(set(D.values())):
        pr=[p for p in D if D[p]==h];l=frozenset().union(*pr);parts=[c for c in cl if c&l]
        assert len(parts)==2 and parts[0]|parts[1]==l and len(pr)==len(parts[0])*len(parts[1]),h
        cl=[c for c in cl if c not in parts]+[l];out.append('%d:%s'%(h,','.join(sorted(l))))
    assert len(cl)==1 and len(out)==31;return ';'.join(out)
def clock():
    j=load(8,2,'captures.json');cal=load(8,2,'channel-calibration.json');R={}
    cap={r['channel']:r['captured'] for r in j['records']}
    for c in cal['channels']:
        p=c['modulus'];t=c['test_vectors'];fit=set()
        for (x,a),(y,b) in itertools.combinations(t,2):
            if (x-y)%p:
                g=(a-b)*pow(x-y,-1,p)%p;h=(a-g*x)%p
                if g and sum((g*u+h-v)%p==0 for u,v in t)>=len(t)-2:fit.add((g,h))
        assert len(fit)==1;g,h=fit.pop();R[c['channel']]=(p,(cap[c['channel']]-h)*pow(g,-1,p)%p)
    rnd=random.Random(1);ch=sorted(R)
    while 1:
        s=rnd.sample(ch,16);x,_=crt([R[c][0] for c in s],[R[c][1] for c in s]);x=int(x)
        if x<2**150:
            bad=[c for c in ch if x%R[c][0]!=R[c][1]]
            if len(bad)==5:break
    assert hashlib.sha256(x.to_bytes(19,'big')).hexdigest()==j['sha256'];print('sha ok');return '%d|%s'%(x,','.join(bad))
save(8,[tree(),clock()])
