import zlib, hashlib, struct, re
from collections import Counter
def ibwt(L,row):
    n=len(L); order=sorted(range(n),key=lambda i:(L[i],i))  # stable
    # cyclic inverse BWT: T[i] = position in first column
    nxt=[0]*n
    for j,i in enumerate(order): nxt[j]=i   # F[j] = L[order[j]]
    out=bytearray(); j=row
    for _ in range(n):
        j=nxt[j]; out.append(L[j])   # follows L-column
    return bytes(out)
def solve(files):
    card=files['archive-card.json']; cal=files['codec-calibration.json']
    chars=cal['possible_characters']; table0=[None]*len(chars)
    for w in cal['witnesses']:
        c=Counter(w['observations']).most_common(1)[0]; table0[w['index']]=c[0]
    assert sorted(table0)==sorted(chars),'table not a permutation'
    blocks={}
    for name in sorted(k for k in files if k.startswith('weaves/')):
        b=files[name]; crc,size,prevlow=struct.unpack('>IHB',b[:7]); rs=b[7:]
        if len(rs)%2: continue
        idx=[]
        ok=True
        for i in range(0,len(rs),2):
            cnt,ix=rs[i],rs[i+1]
            if cnt==0 or ix>=95: ok=False;break
            idx+= [ix]*cnt
        if not ok or len(idx)!=size: continue
        t=table0[:]; L=bytearray()
        for ix in idx:
            ch=t.pop(ix); t.insert(0,ch); L.append(ch)
        L=bytes(L); found=[]
        for row in range(size):
            for fn in (ibwt,):
                pt=fn(L,row)
                if zlib.crc32(pt)==crc: found.append(pt)
        if found:
            for pt in set(found): blocks.setdefault(name,[]).append((pt,crc,prevlow))
    print('valid replicas',len(blocks),'of 56')
    bychunk={}
    for name,l in blocks.items():
        for pt,crc,pl in l:
            assert re.match(rb'^\d\d\|',pt),pt
            bychunk.setdefault(int(pt[:2]),set()).add((pt,crc,pl))
    for k in sorted(bychunk): print(k,[(p[0][3:23],hex(p[1]),p[2]) for p in bychunk[k]])
    msg=b''.join(sorted(bychunk[k])[0][0][3:] for k in sorted(bychunk))
    print(len(bychunk),msg)
    print('sha ok',hashlib.sha256(msg).hexdigest()==card['archive_sha256'],'crc',zlib.crc32(msg)==card['terminal_crc32'])
    return msg.decode()
