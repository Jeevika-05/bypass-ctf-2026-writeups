import hashlib
from fp import linsolve
def solve(d):
    p=d['p']; A=[];b=[]; n=len(d['probes'][0][0])
    for x,y in d['probes']:
        for i in range(n): A.append([x[(i-k)%n] for k in range(n)]); b.append(y[i])
    k=linsolve(A,b,p); assert k is not None
    out=[]
    for y in d['target']:
        x=linsolve([[k[(i-j)%n] for j in range(n)] for i in range(n)],y,p); assert x is not None
        out+=x
    msg=bytes(out).rstrip(b'\0'); ok=hashlib.sha256(msg).hexdigest()==d['answer_sha256']; print(' ',msg,ok); assert ok
    return msg.decode()
