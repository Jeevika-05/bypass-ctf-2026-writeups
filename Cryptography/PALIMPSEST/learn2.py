import json, pickle
from ptrwalk import *
data=[]
for msg in samples:
    sols,best,n=solve_msg(msg,7)
    print(msg['id'],n,len(sols),best,flush=True)
    if len(sols)==1:
        # replay to record context per press
        w=list(msg['start_windows']); pt=[ord(c)-65 for c in msg['plaintext']]; q=7
        for i,(s,lg,st) in enumerate(sols[0]):
            data.append(dict(msg=msg['id'],i=i,pt=pt[i],w=list(w),q=q,seed=s,lg=lg,st=st))
            for (c,d,k) in lg: w[c]=(w[c]+d)%26
            q=lg[-1][0]
pickle.dump(data,open('learn2.pkl','wb'))
print(len(data))
