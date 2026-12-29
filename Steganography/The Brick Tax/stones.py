import numpy as np
from collections import Counter
exec(open('solve.py').read().replace('os.path.dirname(os.path.abspath(__file__))','"."'))
T=[out[72+24*i:96+24*i, 56+24*j:80+24*j] for i in range(10) for j in range(10)]
def dih(t):
    return [np.rot90(x,k) for x in (t,t.T) for k in range(4)]
CORN=[(1,1),(1,22),(22,22),(22,1)]   # (row,col) clockwise from TL = inks 3,2,1,0
def margin(s): 
    m=np.concatenate([s[1:4,4:20].ravel(),s[20:23,4:20].ravel(),s[4:20,1:4].ravel(),s[4:20,20:23].ravel()])
    return int(np.bincount(m,minlength=4).argmax()), (np.bincount(m,minlength=4).max()/m.size)
C=[]
for t in T:
    bg,fr=margin(t)
    res=[]
    for o,s in enumerate(dih(t)):
        c=[int(s[p]) for p in CORN]
        if len(set(c))==4 and c[3]==bg:
            perm=np.zeros(4,int)
            for k,v in enumerate(c): perm[v]=3-k
            res.append((o,perm[s]))
    C.append(res)
def edges(s):
    return [s[0,4:19], s[4:19,0], s[23,4:19], s[4:19,23]]   # N W S E
if __name__=='__main__':
    print('candidates per stone',Counter(len(c) for c in C))
    cnt=Counter(int(v) for c in C for o,s in c[:1] for e in edges(s) for v in e)
    print('edge inks',cnt)
    for k in (0,1,2,3):
        for o,s in C[k]:
            print(k,o,[''.join(map(str,e)) for e in edges(s)])
