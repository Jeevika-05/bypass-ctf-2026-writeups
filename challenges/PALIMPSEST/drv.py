import pickle, collections
from ptrwalk import E, par, ch
data=pickle.load(open('learn2.pkl','rb'))
steps=collections.defaultdict(list)
for r in data:
    w=list(r['w'])
    for pos,(c,d,k) in enumerate(r['lg']):
        new=(w[c]+d)%26
        drv=r['lg'][pos-1][0] if pos else -1
        steps[(r['msg'],c)].append(dict(i=r['i'],pos=pos,d=d,new=new,old=w[c],drv=drv,dw=w[drv] if drv>=0 else -1,nxt=r['lg'][pos+1][0] if pos+1<len(r['lg']) else -1))
        w[c]=new
res=collections.defaultdict(collections.Counter)
for (msg,c),l in steps.items():
    for a,b in zip(l,l[1:]):
        if a['pos']==0: continue
        fl=a['d']!=b['d']
        for nm,cond in (('new<dw',a['new']<a['dw']),('new<=dw',a['new']<=a['dw']),('old<dw',a['old']<a['dw'])):
            res[(c,nm)][cond==fl]+=1
for c in range(10):
    print(c,{nm:(res[(c,nm)][True],res[(c,nm)][False]) for nm in ('new<dw','new<=dw','old<dw')})
