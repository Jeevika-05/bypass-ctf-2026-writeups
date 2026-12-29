from lib import *
from fractions import Fraction
import zlib
def press():
    j=load(19,1,'press.json');A=j['alphabet'];W=j['weights'];T=sum(W)
    x=Fraction(int(j['tag_hex'],16),2**j['denominator_power']);out=''
    for _ in range(j['length']):
        v=x*T;c=0
        for i,w in enumerate(W):
            if c<=v<c+w:break
            c+=w
        out+=A[i];x=(v-c)/w
    assert zlib.crc32(out.encode())==j['crc32'];return out
def inv():
    j=load(19,2,'inventory.json');by=defaultdict(list)
    for it in j['items']:by[it['class']].append(it)
    opts=[]
    for c,n in enumerate(j['class_counts']):
        opts.append([(sum(i['mass'] for i in s),sum(i['flux'] for i in s),[i['id'] for i in s]) for s in itertools.combinations(by[c],n)])
    print([len(o) for o in opts])
    def merge(gs):
        cur=[(0,0,[])]
        for g in gs:cur=[(m+a,f+b,i+k) for m,f,i in cur for a,b,k in g]
        return cur
    order=sorted(range(5),key=lambda i:-len(opts[i]));L=[];R=[];sl=sr=1
    for i in order:
        if sl<=sr:L.append(opts[i]);sl*=len(opts[i])
        else:R.append(opts[i]);sr*=len(opts[i])
    d=defaultdict(list)
    for m,f,i in merge(L):d[m,f].append(i)
    sols=[]
    for m,f,i in merge(R):
        for k in d.get((j['total_mass']-m,j['total_flux']-f),[]):sols.append(','.join(sorted(i+k)))
    assert len(sols)==1,sols;return sols[0]
save(19,[press(),inv()])
