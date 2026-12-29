import numpy as np
from collections import Counter
exec(open("code.py").read().split("if __name__==")[0])
ws=np.array([w for st in words for w in st[0]])
print('weights',sorted(Counter(bin(w).count('1') for w in ws).items()))
M=np.arange(1,1<<15)
pc=np.array([bin(i).count('1')&1 for i in range(1<<15)],np.int8)
sc=np.array([(pc[ws&m]==0).mean() for m in M])
o=np.argsort(sc)
for i in o[::-1][:12]: print(format(int(M[i]),'015b')[::-1],round(sc[i],3))
print('low',[ (format(int(M[i]),'015b')[::-1],round(sc[i],3)) for i in o[:4]])
print('bit freq',[round(float(((ws>>i)&1).mean()),2) for i in range(15)])
