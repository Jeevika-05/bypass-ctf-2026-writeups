import json,itertools,hashlib,zlib
# ---- part 1: telegraph (same scheme as before)
d=json.loads(open('rec10_1.json','rb').read())[0]['json']
pl=d['partial_lengths'];unk=sorted(c for c,v in pl.items() if v is None);tb=d['transmitted_bits']
def canon(L):
    syms=sorted(L,key=lambda c:(L[c],ord(c)));code=0;prev=L[syms[0]];m={}
    for i,c in enumerate(syms):
        if i>0: code+=1
        code<<=(L[c]-prev);prev=L[c];m[c]=format(code,'0%db'%L[c])
    return m
def deint(bits):
    n=len(bits);lens=[(n-i+3)//4 for i in range(4)];lanes=[];p=0
    for l in lens: lanes.append(bits[p:p+l]);p+=l
    out=['']*n
    for i in range(4):
        for k,b in enumerate(lanes[i]): out[i+4*k]=b
    return ''.join(out)
flip=lambda bits,s,l:bits[:s]+''.join('1' if b=='0' else '0' for b in bits[s:s+l])+bits[s+l:]
def decode(bits,m):
    inv={v:k for k,v in m.items()};out='';cur=''
    for b in bits:
        cur+=b
        if cur in inv: out+=inv[cur];cur=''
    return out if cur=='' else None
sols=[]
for perm in set(itertools.permutations(d['erased_length_multiset'])):
    L=dict(pl);L.update(dict(zip(unk,perm)))
    if abs(sum(2.0**-v for v in L.values())-1)>1e-9: continue
    m=canon(L)
    for l1 in (2,3,4):
      for s1 in range(d['burst_windows'][0][0],d['burst_windows'][0][1]-l1+1):
        b1=flip(tb,s1,l1)
        for l2 in (2,3,4):
          for s2 in range(d['burst_windows'][1][0],d['burst_windows'][1][1]-l2+1):
            t=decode(deint(flip(b1,s2,l2)),m)
            if t and len(t)==d['plaintext_length'] and zlib.crc32(t.encode())==d['crc32']: sols.append((t,s1,l1,s2,l2,L))
print(len(sols))
t,s1,l1,s2,l2,L=sols[0]
a1=t+'|'+'%d:%d,%d:%d'%(s1,l1,s2,l2)+'|'+','.join('%s:%d'%(c,L[c]) for c in sorted(unk,key=ord));print(a1)
# ---- part 2: feedback cell
e=json.loads(open('rec10_2.json','rb').read())[0]['json'];p=e['p'];pr=e['probes']
a=b=None
for (s1,i1,n1),(s2,i2,n2) in itertools.combinations(pr,2):
    det=(s1*i2-s2*i1)%p
    if det==0: continue
    A=((n1*i2-n2*i1)*pow(det,-1,p))%p;B=((s1*n2-s2*n1)*pow(det,-1,p))%p
    if sum((A*s+B*i-n)%p==0 for s,i,n in pr)>=len(pr)-0: a,b=A,B;break
print(a,b,sum((a*s+b*i-n)%p==0 for s,i,n in pr),len(pr))
S=e['terminal']
for x in reversed(e['inputs']): S=((S-b*x)*pow(a,-1,p))%p
a2=str(S);print(a2,hashlib.sha256(a2.encode()).hexdigest()==e['answer_sha256'])
open('ans/10.txt','w').write(a1+'\n'+a2)
