import pickle, collections
from ptrwalk import E, par, ch
data=pickle.load(open('learn2.pkl','rb'))
# reconstruct per-message full window timeline
ev=collections.defaultdict(list)
for r in data:
    w=list(r['w'])
    for pos,(c,d,k) in enumerate(r['lg']):
        ev[(r['msg'],c)].append(dict(i=r['i'],pos=pos,d=d,old=w[c],wall=list(w),role='S' if pos==0 else ('P' if r['lg'][pos-1][0]==par[c] else 'C')))
        w[c]=(w[c]+d)%26
rows=[]
for key,l in ev.items():
    for a,b in zip(l,l[1:]): rows.append((key,a,b,a['d']!=b['d']))
def tab(f,name):
    t=collections.defaultdict(collections.Counter)
    for key,a,b,fl in rows:
        if a['role']!='S': t[f(key,a,b)][fl]+=1
    print(name,{k:(v[False],v[True]) for k,v in sorted(t.items(),key=str)})
# window after a's step
tab(lambda k,a,b:(a['old']+a['d'])%26 in [x for j,x in enumerate(a['wall']) if j!=k[1]],'new eq other wheel')
tab(lambda k,a,b:a['old'] in [x for j,x in enumerate(a['wall']) if j!=k[1]],'old eq other wheel')
tab(lambda k,a,b:sum(1 for j,x in enumerate(a['wall']) if j!=k[1] and x==a['old']),'#eq old')
tab(lambda k,a,b:((a['old']+a['d'])%26)==0 or a['old']==0,'touch0')
tab(lambda k,a,b:a['role']+str(a['d']),'role,d')
tab(lambda k,a,b:(k[1],a['role']),'wheel,role')
