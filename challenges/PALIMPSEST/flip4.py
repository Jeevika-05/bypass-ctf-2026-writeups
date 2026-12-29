import pickle, collections
from ptrwalk import E, par, ch
H=pickle.load(open('hops.pkl','rb'))
byw=collections.defaultdict(list)
for idx,h in enumerate(H): byw[(h['msg'],h['X']['c'])].append(idx)
# group hops by (msg,i) to get walks
walk=collections.defaultdict(list)
for idx,h in enumerate(H): walk[(h['msg'],h['X']['i'])].append(idx)
rows=[]
for key,l in byw.items():
    for i1,i2 in zip(l,l[1:]):
        a,b=H[i1],H[i2]
        if a['X']['pos']==0: continue
        rows.append((a,a['d']!=b['d']))
print(len(rows))
def test(name,f):
    t=collections.defaultdict(collections.Counter)
    for a,fl in rows: t[f(a)][fl]+=1
    p=sum(max(v.values()) for v in t.values())/len(rows)
    print(name,round(p,3),{k:(v[False],v[True]) for k,v in sorted(t.items(),key=str)} if len(t)<=12 else len(t))
def vis(a): return [H[j]['X']['c'] for j in walk[(a['msg'],a['X']['i'])]]
X=lambda a:a['X']
test('new%10 in visited',lambda a:(X(a)['new']%10) in vis(a))
test('new%10==q',lambda a:X(a)['new']%10==X(a)['q'])
test('new%10==c',lambda a:X(a)['new']%10==X(a)['c'])
test('new%10==seed',lambda a:X(a)['new']%10==X(a)['seed'])
test('new%10==par',lambda a:X(a)['new']%10==par[X(a)['c']])
test('new%10 in children',lambda a:X(a)['new']%10 in ch[X(a)['c']])
test('new<10',lambda a:X(a)['new']<10)
test('new<7',lambda a:X(a)['new']<7)
test('(pt+new)%10==q', lambda a:(X(a)['pt']+X(a)['new'])%10==X(a)['q'])
test('(pt+new)%10==c', lambda a:(X(a)['pt']+X(a)['new'])%10==X(a)['c'])
test('(pt+new)%10 in vis', lambda a:(X(a)['pt']+X(a)['new'])%10 in vis(a))
test('(pt+old)%10 in vis', lambda a:(X(a)['pt']+X(a)['old'])%10 in vis(a))
test('new>pt', lambda a:X(a)['new']>X(a)['pt'])
test('new>seed', lambda a:X(a)['new']>X(a)['seed'])
test('new%10 vs c', lambda a:(X(a)['new']%10)<X(a)['c'])
