"""List calibration moves and search parity rules for the +1/-1 direction (GF(2) over tree-relative features)."""
import json, itertools
from solve import *
R = json.load(open(D+'short_records.json'))['records']
def anc(w):
    out=[]
    while PAR[w]>=0: w=PAR[w]; out.append(w)
    return out
presses=[]
for r in R:
    win=r['start_windows']
    for i,new in enumerate(r['windows_after_each_press']):
        d={w:((new[w]-win[w]+13)%26)-13 for w in range(10) if new[w]!=win[w]}
        presses.append((r['id'],i,list(win),list(new),d,r['plaintext'][i],r['ciphertext'][i]))
        win=new
if __name__=='__main__':
    for p in presses:
        rid,i,o,n,d,pt,ct=p
        eng=''.join('E' if o[w] in ENG[w] else '.' for w in range(10))
        print(f"{rid}.{i} {pt}>{ct} old={o} eng={eng} move={d}")
    def feats(o,n,w):
        a=anc(w); p=PAR[w]; ch=CH[w]
        e=lambda v,u: int(v[u] in ENG[u])
        return {
         'own':o[w]&1,'ownE':e(o,w),'ownEn':e(n,w),
         'par':o[p]&1 if p>=0 else 0,'parn':n[p]&1 if p>=0 else 0,'parE':e(o,p) if p>=0 else 0,'parEn':e(n,p) if p>=0 else 0,
         'anc':sum(o[u] for u in a)&1,'ancn':sum(n[u] for u in a)&1,'ancE':sum(e(o,u) for u in a)&1,'ancEn':sum(e(n,u) for u in a)&1,
         'tot':sum(o)&1,'totE':sum(e(o,u) for u in range(10))&1,
         'ch':sum(o[u] for u in ch)&1,'chE':sum(e(o,u) for u in ch)&1,
         'depth':len(a)&1,'idx':w&1,'root':o[0]&1,'rootE':e(o,0),
         'w_lt13':int(o[w]<13),'par_lt13':int(p>=0 and o[p]<13),
        }
    moves=[(feats(o,n,w),int(s<0),rid,i,w) for rid,i,o,n,d,pt,ct in presses for w,s in d.items()]
    print('moves',len(moves),'negative',sum(m[1] for m in moves))
    names=list(moves[0][0])
    for k in range(1,5):
        hits=[]
        for S in itertools.combinations(names,k):
            vals={(sum(f[x] for x in S)&1)^neg for f,neg,*_ in moves}
            if len(vals)==1: hits.append((S,vals.pop()))
        print('size',k,'fits',len(hits),hits[:40])
        if hits: break
