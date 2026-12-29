import hashlib
def solve(d):
    p=d['p']; pr=d['probes']; sols=[]
    for a in range(1,p):
        c=(pr[0][1][0]-a*pr[0][0][0])%p
        if any((y[0]-a*x[0])%p!=c for x,y in pr): continue
        for S0 in range(p):
            b=(c-S0)%p
            if b==0: continue
            ok=True
            for x,y in pr:
                S=S0
                for xi,yi in zip(x,y):
                    if (a*xi+b+S)%p!=yi: ok=False;break
                    S=(3*S+5*xi+yi)%p
                if not ok:break
            if ok: sols.append((a,b,S0))
    print('solutions',sols); a,b,S0=sols[0]
    S=S0; out=[]
    for yi in d['target']:
        xi=(yi-b-S)*pow(a,-1,p)%p; out.append(xi); S=(3*S+5*xi+yi)%p
    msg=bytes(out); print(msg,hashlib.sha256(msg).hexdigest()==d['answer_sha256']); return msg.decode()
