import pickle, collections
from ptrwalk import E, par, ch
data=pickle.load(open('learn2.pkl','rb'))
rows=[]
for r in data:
    w=list(r['w']); prev=None; vis=[]
    for pos,(c,d,k) in enumerate(r['lg']):
        arrive = 'seed' if pos==0 else ('fromparent' if prev==par[c] else 'fromchild')
        rows.append(dict(r=r,c=c,d=d,k=k,pos=pos,arrive=arrive,old=w[c],oldE=w[c] in E[c],newE=(w[c]+d)%26 in E[c],
                         prevc=prev, isq=(c==r['q']),lastlen=len(r['lg'])))
        w[c]=(w[c]+d)%26; prev=c
print(len(rows), collections.Counter(x['d'] for x in rows))
def tab(f,name):
    t=collections.defaultdict(collections.Counter)
    for x in rows: t[f(x)][x['d']]+=1
    print(name, {k:dict(v) for k,v in sorted(t.items(),key=str)})
tab(lambda x:x['arrive'],'arrive')
tab(lambda x:x['oldE'],'oldE')
tab(lambda x:(x['arrive'],x['oldE']),'arrive,oldE')
tab(lambda x:x['isq'],'isq (c==q)')
tab(lambda x:x['c'],'wheel')
tab(lambda x:x['pos'],'pos')
tab(lambda x:x['k'],'kind')
tab(lambda x:(x['arrive'],x['k']),'arrive,kind')
