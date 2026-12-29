import json,base64,struct,zlib,hashlib
from collections import Counter,defaultdict
ev=json.load(open('page04.json'))['evidence']
card=ev[0]['json']; cal=ev[1]['json']
table=[None]*95
for w in cal['witnesses']:
    c,n=Counter(w['observations']).most_common(1)[0]; assert n>=3
    table[w['index']]=c
print(table.count(None), len(cal['witnesses']), sorted(table)==list(range(32,127)))
files={e['name']:base64.b64decode(e['base64']) for e in ev[2:]}
def mtf_dec(idxs):
    t=list(table);out=[]
    for i in idxs:
        c=t.pop(i);out.append(c);t.insert(0,c)
    return bytes(out)
def ibwt(L,k):
    n=len(L); order=sorted(range(n),key=lambda i:(L[i],i))  # stable: F[j]=L[order[j]]
    # LF: row j in F corresponds to position order[j] in L ; next char: standard inverse
    res=[];j=k
    for _ in range(n):
        res.append(L[j]); j=order.index(j)  # placeholder, replaced below
    return bytes(res)
def ibwt2(L,k):
    n=len(L); order=sorted(range(n),key=lambda i:(L[i],i))
    # T[j]=order[j]: F row j <-> L row order[j]. Row k = original string rotation; its first char F[k], then next row = LF^-1...
    inv=[0]*n
    for j,o in enumerate(order): inv[o]=j   # L row i corresponds to F row inv[i]
    out=[];r=k
    # original text s=row k. s[0]=F[k]; L[k]=s[-1]. Walk backwards: s[-1]=L[k]; row of s rotated right by 1 is inv[k]... 
    res=[]
    for _ in range(n):
        res.append(L[r]); r=inv[r]
    return bytes(reversed(res))
dec={}
for name,b in files.items():
    crc,size,par=struct.unpack('>IHB',b[:7]); rs=b[7:]
    if len(rs)%2: dec[name]=('badlen',);continue
    idxs=[]
    ok=True
    for i in range(0,len(rs),2):
        cnt,ix=rs[i],rs[i+1]
        if cnt==0 or ix>=95: ok=False;break
        idxs+= [ix]*cnt
    if not ok or len(idxs)!=size: dec[name]=('badruns',len(idxs),size);continue
    # runs are of MTF output indices? decode
    L=mtf_dec(_ for _ in idxs) if False else mtf_dec(idxs)
    found=[]
    for k in range(size):
        s=ibwt2(L,k)
        if zlib.crc32(s)==crc: found.append((k,s))
    dec[name]=('ok' if found else 'nocrc',crc,par,found)
print(Counter(v[0] for v in dec.values()))
good=defaultdict(list)
for n,v in sorted(dec.items()):
    if v[0]=='ok':
        for k,s in v[3]:
            good[s[:2]].append((n,k,v[1],v[2],s))
for c in sorted(good):
    print(c,[(x[0].split('/')[1],x[1],hex(x[2]),x[3]) for x in good[c]], good[c][0][4])
pickle=None
chunks={}
for c,l in good.items():
    assert len(l)==1 or len({x[4] for x in l})==1
    chunks[int(c)]=l[0]
msgs=[]
for i in range(16):
    n,k,crc,par,s=chunks[i]
    if i>0: assert par==chunks[i-1][2]&255,i
    msgs.append(s[3:].decode())
ans=''.join(msgs)
print(hashlib.sha256(ans.encode()).hexdigest()==card['archive_sha256'], zlib.crc32(chunks[15][4])==card['terminal_crc32'])
print(ans); open('ans/4.txt','w').write(ans)
