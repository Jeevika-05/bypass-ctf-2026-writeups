import pickle, collections, sys
from ptrwalk import E, par, ch
H=pickle.load(open('hops.pkl','rb'))
for msg in ['S1','S4']:
  for c in (0,1,3):
    seq=[]
    for h in H:
        if h['msg']!=msg or h['X']['c']!=c: continue
        X=h['X']
        if h['kind']=='D' and len(ch[c])==2:
            lab='S' if h['nxt']==-1 else str(ch[c].index(h['nxt']))
            seq.append(f"{X['i']}:{lab}{'*' if len(h['opts'])==1 else ''}")
        else:
            seq.append(f"{X['i']}:{'u' if h['kind']=='U' else 'x'}")
    print(msg,c,' '.join(seq))
