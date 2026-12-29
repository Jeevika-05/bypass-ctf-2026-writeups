import pickle, collections, sys
from ptrwalk import E, par, ch
data=pickle.load(open('learn2.pkl','rb'))
msg,cc=sys.argv[1],int(sys.argv[2])
for r in data:
    if r['msg']!=msg: continue
    w=list(r['w'])
    for pos,(c,d,k) in enumerate(r['lg']):
        if c==cc:
            role='S' if pos==0 else ('P' if r['lg'][pos-1][0]==par[c] else 'C')
            nxt=r['lg'][pos+1][0] if pos+1<len(r['lg']) else '-'
            print(f"i={r['i']:2d} {role} d={d:+d} old={w[c]:2d} newE={'E' if (w[c]+d)%26 in E[c] else '.'} oldE={'E' if w[c] in E[c] else '.'} next={nxt} walk={[x[0] for x in r['lg']]} pt={r['pt']} q={r['q']}")
        w[c]=(w[c]+d)%26
