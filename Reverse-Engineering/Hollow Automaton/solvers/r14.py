from lib import *
def conv():
    j=load(14,1);p=j['p'];A=[];b=[]
    for x,y in j['probes']:
        for i in range(17):A.append([x[(i-k)%17] for k in range(17)]);b.append(y[i])
    k=solve_mod(A,b,p)[:,0];M=[[int(k[(i-c)%17]) for c in range(17)] for i in range(17)]
    t=j['target'];t=t if isinstance(t[0],list) else [t[i:i+17] for i in range(0,len(t),17)]
    out=b''.join(bytes(solve_mod(M,blk,p)[:,0].tolist()) for blk in t)
    return chk(j,out.rstrip(b'\0').decode())
def rol(a,b):b%=8;return ((a<<b)|(a>>(8-b)))&255
OPS={'ADD':lambda a,b:(a+b)&255,'SUB':lambda a,b:(a-b)&255,'MUL':lambda a,b:(a*b)&255,'XOR':lambda a,b:a^b,'ROL':rol,'MIX':lambda a,b:(3*a+5*b)&255}
def post():
    j=load(14,2,'experiments.json');T=j['operators']
    def ev(e,m):
        s=[]
        for t in e:
            if isinstance(t,str):b=s.pop();a=s.pop();s.append(OPS[m[t]](a,b))
            else:s.append(t)
        return s[-1]
    sc=[(sum(ev(c['expression'],dict(zip(T,q)))==c['result'] for c in j['calibration']),q) for q in itertools.permutations(OPS)]
    sc.sort(reverse=True);print(sc[:2]);m=dict(zip(T,sc[0][1]))
    s=bytes(ev(e,m) for e in j['program']).decode()
    return '%s|%s'%(s,','.join('%s:%s'%(t,m[t]) for t in sorted(T)))
save(14,[conv(),post()])
