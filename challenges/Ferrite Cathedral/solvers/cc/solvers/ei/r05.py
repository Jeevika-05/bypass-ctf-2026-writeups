import sys,os,zlib,collections; sys.path.insert(0,os.path.join(os.path.dirname(__file__),'..'))
from lib import *
d,e=load(5); ct=e['compound-traces.json']; rec=e['recording.json']
S=ct['states']; I=ct['input_symbols']; tr=ct['traces']
out={}
for t in tr:
    k=(t['start'],t['inputs'][0]); assert out.get(k,t['outputs'][0])==t['outputs'][0]; out[k]=t['outputs'][0]
assert len(out)==len(S)*4
cand={}
for k in out:
    T=[t for t in tr if (t['start'],t['inputs'][0])==k]
    sc={s:sum(out[s,t['inputs'][1]]==t['outputs'][1] for t in T if len(t['inputs'])>1) for s in S}
    best=max(sc.values()); cand[k]=[s for s in S if sc[s]==best]
    print(k,len(T),sorted(sc.values())[::-1][:3],cand[k])
nxt={k:v[0] for k,v in cand.items() if len(v)==1}
def run(t):
    s=t['start']; o=[]
    for c in t['inputs']:
        if (s,c) not in nxt: return None
        o.append(out[s,c]); s=nxt[s,c]
    return o,s
# verify: every output except the second, and the end state, must agree
bad=0
for t in tr:
    r=run(t)
    if r and (r[1]!=t['end'] or any(a!=b for n,(a,b) in enumerate(zip(r[0],t['outputs'])) if n!=1)): bad+=1
print('known',len(nxt),'inconsistent traces',bad)
s=rec['initial']; msg=''
for b in rec['encoded']:
    c=[i for i in I if out[s,i]==b]; assert len(c)==1; msg+=c[0]; s=nxt[s,c[0]]
print(s==rec['terminal'], zlib.crc32(msg.encode())==rec['crc32'], zlib.crc32(bytes(I.index(c) for c in msg))==rec['crc32'])
assert s==rec['terminal'] and bad==0
table='\n'.join('%s,%s,%d,%s'%(q,i,out[q,i],nxt[q,i]) for q in sorted(S) for i in I)
save(5,msg+'|'+hashlib.sha256(table.encode()).hexdigest())
