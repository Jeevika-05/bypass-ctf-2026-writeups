import pickle, collections
from ptrwalk import E, par, ch
data=pickle.load(open('learn2.pkl','rb'))
ev=collections.defaultdict(list)  # (msg,c) -> list of step dicts
for r in data:
    w=list(r['w']); prev=None
    for pos,(c,d,k) in enumerate(r['lg']):
        arrive='seed' if pos==0 else ('P' if prev==par[c] else 'C')
        ev[(r['msg'],c)].append(dict(i=r['i'],old=w[c],d=d,k=k,arr=arrive,pos=pos,nxt=(r['lg'][pos+1][0] if pos+1<len(r['lg']) else None),L=len(r['lg']),q=r['q'],seed=r['seed'],pt=r['pt'],w=list(w)))
        w[c]=(w[c]+d)%26; prev=c
rows=[]
for key,l in ev.items():
    for a,b in zip(l,l[1:]): rows.append((key,a,b,a['d']!=b['d']))
print(len(rows),sum(x[3] for x in rows))
def tab(f,name):
    t=collections.defaultdict(collections.Counter)
    for key,a,b,fl in rows: t[f(a,b)][fl]+=1
    print(name,{k:dict(v) for k,v in sorted(t.items(),key=str)})
tab(lambda a,b:a['k'],'prev kind')
tab(lambda a,b:a['arr'],'prev arrive')
tab(lambda a,b:b['arr'],'cur arrive')
tab(lambda a,b:(a['arr'],b['arr']),'prev,cur arrive')
tab(lambda a,b:(a['nxt'] is None),'prev was last')
tab(lambda a,b:b['i']-a['i'],'gap presses (cap)') 
tab(lambda a,b:(a['d'],(a['old']+a['d'])%26 in E[key[1]]) if False else a['d'],'prev d')
print('---- feature search on prev-driven rows')
sub=[(key,a,b,fl) for key,a,b,fl in rows if a['arr']!='seed']
print(len(sub),sum(x[3] for x in sub))
feats={}
c0=lambda key:key[1]
feats['oldE']=lambda key,a,b:a['old'] in E[key[1]]
feats['newE']=lambda key,a,b:(a['old']+a['d'])%26 in E[key[1]]
feats['d']=lambda key,a,b:a['d']
feats['arr']=lambda key,a,b:a['arr']
feats['pos>1']=lambda key,a,b:a['pos']
feats['old%2']=lambda key,a,b:a['old']%2
feats['new%2']=lambda key,a,b:(a['old']+a['d'])%2
feats['wheel']=lambda key,a,b:key[1]
feats['last']=lambda key,a,b:a['nxt'] is None
feats['gap1']=lambda key,a,b:b['i']-a['i']==1
feats['b.arr']=lambda key,a,b:b['arr']
feats['b.oldE']=lambda key,a,b:b['old'] in E[key[1]]
for n,f in feats.items():
    t=collections.defaultdict(collections.Counter)
    for key,a,b,fl in sub: t[f(key,a,b)][fl]+=1
    print(n,{k:(v[False],v[True]) for k,v in sorted(t.items(),key=str)})
