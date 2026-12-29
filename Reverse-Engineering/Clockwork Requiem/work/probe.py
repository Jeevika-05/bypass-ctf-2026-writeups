exec(open('work/vm.py').read())
import collections
ex = traces()
bad = collections.Counter()
rows=[]
for before,ph,after in ex:
    ins=[dec(p) for p in ph]
    for i in ins:
        if i[0]>6 or i[1]>79 or i[2]>79: bad[i]+=1
    try: s=run(before,ins)
    except Exception as e: s=None
    rows.append((s,after,ins))
print('out of range', len(bad), list(bad)[:10])
good=[(s,a,i) for s,a,i in rows if s]
print(len(good))
# relation search: after[i] = s[j] op const
for name,f in (('xor',lambda a,s:a^s),('sub',lambda a,s:(a-s)&255),('add',lambda a,s:(a+s)&255)):
    found={}
    for i in range(80):
        for j in range(80):
            c=collections.Counter(f(a[i],s[j]) for s,a,_ in good)
            k,n=c.most_common(1)[0]
            if n>len(good)*0.3: found[i]=(j,k,n)
    print(name, len(found), list(found.items())[:12])

perm={i:v for i,v in found.items()} if False else {}
for i in range(80):
    best=max(((collections.Counter(a[i]^s[j] for s,a,_ in good).most_common(1)[0][::-1], j) for j in range(80)))
    perm[i]=(best[1],best[0][1])
print('perm', sorted(j for j,k in perm.values())==list(range(80)))
for t,(s,a,ins) in enumerate(good):
    miss=[i for i in range(80) if s[perm[i][0]]^perm[i][1]!=a[i]]
    if miss: print(t, len(miss), miss[:8], ins)

print('--- detail')
for t in (66,93,14,9,45):
    s,a,ins=good[t]; b=ex[t][0]
    real=[0]*80
    for i,(j,k) in perm.items(): real[j]=a[i]^k
    print(t, ins, [p.hex() for p in ex[t][1]])
    for j in range(80):
        if real[j]!=s[j]: print('   cell',j,'before',b[j],'model',s[j],'real',real[j])
