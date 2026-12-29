import sys,os,zlib; sys.path.insert(0,os.path.join(os.path.dirname(__file__),'..'))
from lib import *
d,e=load(3); j=e['telegraph.json']
pl=j['partial_lengths']; miss=sorted(k for k,v in pl.items() if v is None)
bits=[int(b) for b in j['transmitted_bits']]; n=len(bits); N=j['plaintext_length']
def deint(t):
    out=[0]*n; p=0
    for i in range(j['lanes']):
        for k in range(i,n,j['lanes']): out[k]=t[p]; p+=1
    return ''.join(map(str,out))
def table(L):
    code=0; prev=0; T={}
    for l,ch in sorted((l,ch) for ch,l in L.items()):
        code<<=l-prev; prev=l
        if code>>l: return None
        T[format(code,'0%db'%l)]=ch; code+=1
    return T
def windows(w):
    a,b=w
    return [(s,l) for l in j['burst_lengths'] for s in range(a,b-l+1)]
streams=[]
for b1 in windows(j['burst_windows'][0]):
    for b2 in windows(j['burst_windows'][1]):
        t=bits[:]
        for s,l in (b1,b2):
            for k in range(s,s+l): t[k]^=1
        streams.append((b1,b2,deint(t)))
sols=[]
for assign in set(itertools.permutations(j['erased_length_multiset'])):
    L=dict(pl); L.update(zip(miss,assign)); T=table(L)
    if not T: continue
    mx=max(L.values())
    for b1,b2,s in streams:
        i=0; out=[]
        while i<n and len(out)<=N:
            for l in range(1,mx+1):
                c=T.get(s[i:i+l])
                if c: out.append(c); i+=l; break
            else: break
        if i==n and len(out)==N and zlib.crc32(''.join(out).encode())==j['crc32']:
            sols.append((''.join(out),b1,b2,assign))
print(len(sols))
assert len(sols)==1
p,b1,b2,a=sols[0]
save(3,'%s|%d:%d,%d:%d|%s'%(p,*b1,*b2,','.join('%s:%d'%x for x in zip(miss,a))))
