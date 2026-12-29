import pickle, collections, itertools
from ptrwalk import E, par, ch, samples
data=pickle.load(open('learn2.pkl','rb'))
ev=collections.defaultdict(list)
for r in data:
    w=list(r['w']); L=len(r['lg'])
    for pos,(c,d,k) in enumerate(r['lg']):
        role='S' if pos==0 else ('P' if r['lg'][pos-1][0]==par[c] else 'C')
        nxt=r['lg'][pos+1][0] if pos+1<L else -1
        F=dict(c=c,role=role,d=d,k=k,oldE=w[c] in E[c],newE=(w[c]+d)%26 in E[c],nxt=nxt,pos=pos,L=L,last=nxt==-1,old=w[c],new=(w[c]+d)%26,
               prevc=r['lg'][pos-1][0] if pos else -1,i=r['i'],pt=r['pt'],st=r['st'] if 'st' in r else None, hasch=len([x for x in ch[c]]),
               oldpar=(w[par[c]] if par[c]>=0 else -1), oldparE=(par[c]>=0 and w[par[c]] in E[par[c]]),
               ch0E=(len(ch[c])>0 and w[ch[c][0]] in E[ch[c][0]]), ch1E=(len(ch[c])>1 and w[ch[c][1]] in E[ch[c][1]]))
        ev[(r['msg'],c)].append(F)
        w[c]=(w[c]+d)%26
rows=[]
for key,l in ev.items():
    for a,b in zip(l,l[1:]):
        if a['role']!='S': rows.append((a,a['d']!=b['d']))
print(len(rows),sum(f for a,f in rows))
names=['c','role','d','k','oldE','newE','nxt','pos','last','hasch','oldparE','ch0E','ch1E','prevc']
res=[]
for n1,n2 in itertools.combinations(names,2):
    t=collections.defaultdict(collections.Counter)
    for a,f in rows: t[(a[n1],a[n2])][f]+=1
    p=sum(max(v.values()) for v in t.values())/len(rows)
    res.append((p,len(t),n1,n2))
for n1,n2,n3 in itertools.combinations(names,3):
    t=collections.defaultdict(collections.Counter)
    for a,f in rows: t[(a[n1],a[n2],a[n3])][f]+=1
    if len(t)<=40: res.append((sum(max(v.values()) for v in t.values())/len(rows),len(t),n1,n2,n3))
res.sort(reverse=True)
print('base',max(sum(f for a,f in rows),len(rows)-sum(f for a,f in rows))/len(rows))
for r in res[:15]: print(r)
