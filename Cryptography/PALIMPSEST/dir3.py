import pickle, collections
data=pickle.load(open('learn2.pkl','rb'))
seqs=collections.defaultdict(list)
for r in data:
    w=list(r['w'])
    for (c,d,k) in r['lg']:
        seqs[(r['msg'],c)].append((w[c],d)); w[c]=(w[c]+d)%26
for key in [('S1',8),('S1',9),('S2',0),('S4',0),('S1',3)]:
    print(key,' '.join(f"{o}{'+' if d>0 else '-'}" for o,d in seqs[key]))
# function of (wheel, old window)?
t=collections.defaultdict(collections.Counter)
for (msg,c),l in seqs.items():
    for o,d in l: t[(c,o)][d]+=1
inc=sum(1 for v in t.values() if len(v)>1); print('inconsistent (wheel,window) keys',inc,'of',len(t))
# per wheel: windows where d=+ vs -
for c in range(10):
    plus=sorted(set(o for (cc,o),v in t.items() if cc==c and v[1]>0 and v[-1]==0))
    minus=sorted(set(o for (cc,o),v in t.items() if cc==c and v[-1]>0 and v[1]==0))
    print(c,'plus',plus,'minus',minus)
