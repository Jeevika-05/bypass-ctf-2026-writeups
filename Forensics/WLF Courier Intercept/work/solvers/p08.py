import json,zlib
d=json.load(open('page08.json'))['evidence'][0]['json']
A=d['alphabet'];L=d['original_length']
def undo_indel(c):
    s=set()
    if len(c)==L+1:
        for i in range(len(c)): s.add(c[:i]+c[i+1:])
    elif len(c)==L-1:
        for i in range(len(c)+1):
            for a in A: s.add(c[:i]+a+c[i:])
    return s
def cands(c):
    for t in undo_indel(c):
        yield t
        for i in range(L):
            for a in A:
                if a!=t[i]: yield t[:i]+a+t[i+1:]
def ed(a,b):
    p=list(range(len(b)+1))
    for i,x in enumerate(a,1):
        q=[i]
        for j,y in enumerate(b,1): q.append(min(p[j]+1,q[-1]+1,p[j-1]+(x!=y)))
        p=q
    return p[-1]
out={}
for r in d['records']:
    cp=r['copies']
    c=min(cp,key=lambda c:(len(c)!=L+1,))  # prefer length 24 copy (cheap)
    found={x for x in cands(c) if zlib.crc32(x.encode())==r['crc32']}
    assert len(found)==1,(r['index'],found)
    o=found.pop()
    assert all(ed(o,x)<=2 for x in cp)
    out[r['index']]=o; print(r['index'],o)
assert sorted(out)==list(range(len(out)))
ans=''.join(out[i] for i in sorted(out)); print(ans); open('ans/8.txt','w').write(ans)
