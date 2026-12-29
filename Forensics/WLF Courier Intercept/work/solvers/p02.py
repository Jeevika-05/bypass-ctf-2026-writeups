import json,itertools,zlib
d=json.load(open('page02.json'))['evidence'][0]['json']
pl=d['partial_lengths']; unk=sorted(c for c,v in pl.items() if v is None)
tb=d['transmitted_bits']; N=len(tb)
def canon(L):
    syms=sorted(L,key=lambda c:(L[c],ord(c)))
    code=0;prev=L[syms[0]];m={}
    for i,c in enumerate(syms):
        if i>0:
            code+=1
        code<<=(L[c]-prev);prev=L[c]
        m[c]=format(code,'0%db'%L[c])
    return m
def kraft(L): return sum(2.0**-v for v in L.values())
def deint(bits):
    n=len(bits); lens=[(n-i+3)//4 for i in range(4)]
    lanes=[];p=0
    for l in lens: lanes.append(bits[p:p+l]);p+=l
    out=[''] *n
    for i in range(4):
        for k,b in enumerate(lanes[i]): out[i+4*k]=b
    return ''.join(out)
def flip(bits,s,l):
    return bits[:s]+''.join('1' if b=='0' else '0' for b in bits[s:s+l])+bits[s+l:]
def decode(bits,m):
    inv={v:k for k,v in m.items()}; out='';cur=''
    for b in bits:
        cur+=b
        if cur in inv: out+=inv[cur];cur=''
    return out if cur=='' else None
sols=[]
for perm in set(itertools.permutations(d['erased_length_multiset'])):
    L=dict(pl);L.update(dict(zip(unk,perm)))
    if abs(kraft(L)-1)>1e-9: continue
    m=canon(L)
    for l1 in (2,3,4):
      for s1 in range(d['burst_windows'][0][0],d['burst_windows'][0][1]-l1+1):
        b1=flip(tb,s1,l1)
        for l2 in (2,3,4):
          for s2 in range(d['burst_windows'][1][0],d['burst_windows'][1][1]-l2+1):
            b2=flip(b1,s2,l2)
            t=decode(deint(b2),m)
            if t and len(t)==d['plaintext_length'] and zlib.crc32(t.encode())==d['crc32']:
                sols.append((t,s1,l1,s2,l2,L))
print(len(sols))
for t,s1,l1,s2,l2,L in sols:
    print(t); print(s1,l1,s2,l2,{c:L[c] for c in unk})
t,s1,l1,s2,l2,L=sols[0]
ans=t+'|'+'%d:%d,%d:%d'%(s1,l1,s2,l2)+'|'+','.join('%s:%d'%(c,L[c]) for c in sorted(unk,key=ord))
print(ans); open('ans/2.txt','w').write(ans)
