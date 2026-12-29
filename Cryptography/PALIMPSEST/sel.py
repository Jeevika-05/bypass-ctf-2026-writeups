import pickle, collections, itertools
from ptrwalk import E, par, ch
H=pickle.load(open('hops.pkl','rb'))
rows=[]
for k,h in enumerate(H):
    c=h['X']['c']
    if h['kind']!='D' or len(ch[c])!=2 or not h['opts']: continue
    a,b=ch[c]
    if len(h['opts'])==2: sel=0 if h['nxt']==a else 1
    else:
        left=h['opts'][0]   # unvisited child
        visited=b if left==a else a
        sel=(0 if left==a else 1) if h['nxt']!=-1 else (0 if visited==a else 1)
    rows.append((h,sel))
print(len(rows),collections.Counter(s for h,s in rows))
names=list(rows[0][0]['X'].keys())+['d']
def val(h,n): return h['d'] if n=='d' else h['X'][n]
res=[]
for n1 in names:
  for n2 in names+[None]:
    for a in (1,-1):
      for m in (2,3,4,5,6,7,8,9,10,11,13,26):
        if n2 is None and a==-1: continue
        for percw in (0,1):
            t=collections.defaultdict(collections.Counter)
            for h,s in rows:
                v=(val(h,n1)+(a*val(h,n2) if n2 else 0))%m
                t[(v,h['X']['c'] if percw else 0)][s]+=1
            if len(t)>60: continue
            p=sum(max(v.values()) for v in t.values())/len(rows)
            res.append((round(p,3),len(t),n1,n2,a,m,percw))
res.sort(key=lambda r:-r[0])
for r in res[:15]: print(r)
