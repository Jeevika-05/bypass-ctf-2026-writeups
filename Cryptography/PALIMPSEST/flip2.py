import pickle, collections
from ptrwalk import E, par, ch
H=pickle.load(open('hops.pkl','rb'))
byw=collections.defaultdict(list)
for idx,h in enumerate(H): byw[(h['msg'],h['X']['c'])].append(idx)
for cw in (8,7,9):
  print('wheel',cw,'engage',sorted(E[cw]))
  for msg in ('S1','S4'):
    l=byw[(msg,cw)]
    out=[]
    for i1,i2 in zip(l,l[1:]+[None]):
        a=H[i1]; 
        fl='?' if i2 is None else ('F' if a['d']!=H[i2]['d'] else '.')
        out.append(f"{'S' if a['X']['pos']==0 else 'D'}{a['X']['old']}{'+' if a['d']>0 else '-'}{'E' if a['X']['new'] in E[cw] else ''}{fl}")
    print(msg,' '.join(out))
