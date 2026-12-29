import zlib, sys
sys.setrecursionlimit(10000)
def solve(d):
    ev=d['events']; N=len(ev); idx={e:i for i,e in enumerate(ev)}
    pred=[set() for _ in range(N)]
    for a,b in d['precedence']: pred[idx[b]].add(idx[a])
    grp=[]
    for g in d['groups']:
        mem=sorted(g['members']); grp.append(([idx[m] for m in mem],g['slot_sum'],g['weighted']))
    gof={}
    for gi,(m,s,w) in enumerate(grp):
        for r,e in enumerate(m): gof[e]=(gi,r+1)
    pos=[None]*N; placed=[False]*N; sols=[]
    gs=[[0,0,0] for _ in grp]  # count,sum,weighted
    def rec(t):
        if len(sols)>1: return
        if t==N:
            order=[ev[e] for e in sorted(range(N),key=lambda e:pos[e])]
            if zlib.crc32(','.join(order).encode())==d['order_crc32']: sols.append(order)
            return
        for e in range(N):
            if placed[e] or not pred[e]<=set(i for i in range(N) if placed[i]): continue
            gi,r=gof.get(e,(None,None))
            if gi is not None:
                c,s,w=gs[gi]; _,S,W=grp[gi]
                c2,s2,w2=c+1,s+t,w+r*t
                if s2>S or w2>W: continue
                if c2==4 and (s2!=S or w2!=W): continue
                rem=4-c2
                if rem>0:
                    # remaining positions >= t+1, distinct
                    if s2+rem*(t+1)+rem*(rem-1)//2>S: continue
                    if s2+rem*(N-1)-rem*(rem-1)//2<S: continue
                gs[gi]=[c2,s2,w2]
            placed[e]=True; pos[e]=t
            rec(t+1)
            placed[e]=False; pos[e]=None
            if gi is not None: gs[gi]=[c,s,w]
    rec(0)
    print('solutions',len(sols)); assert len(sols)==1
    return ','.join(sols[0])
