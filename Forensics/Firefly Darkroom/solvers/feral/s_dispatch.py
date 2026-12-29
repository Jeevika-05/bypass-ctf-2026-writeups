import itertools
def solve(d):
    J=d['jobs']; C=d['crews']; nJ=len(J); nC=len(C); fees=d['fees']; trav=d['initial_travel']; tt=d['transfer_time']; tf=d['transfer_fee']; ch=d['travel_charge']
    cands=[[] for _ in range(nC)]
    for c in range(nC):
        for a in range(nJ):
            if fees[c][a] is None: continue
            s1=max(J[a]['earliest'],C[c]['ready']+trav[c][a]); f1=s1+J[a]['duration']
            if f1>J[a]['latest_finish']: continue
            for b in range(nJ):
                if b==a or fees[c][b] is None: continue
                s2=max(J[b]['earliest'],f1+tt[a][b]); f2=s2+J[b]['duration']
                if f2>J[b]['latest_finish']: continue
                cost=fees[c][a]+fees[c][b]+tf[a][b]+trav[c][a]*ch
                iv=[]
                if J[a]['equipment']: iv.append((s1,f1))
                if J[b]['equipment']: iv.append((s2,f2))
                cands[c].append((a,b,cost,iv))
        cands[c].sort(key=lambda x:(x[0],x[1]))
    print('candidates per crew',[len(x) for x in cands])
    mins=[min(x[2] for x in cands[c]) for c in range(nC)]
    suf=[0]*(nC+1)
    for c in range(nC-1,-1,-1): suf[c]=suf[c+1]+mins[c]
    best=[None,None]; chosen=[]; used=set(); rig=[]
    def ov(iv):
        for s,f in iv:
            for s2,f2 in rig:
                if s<f2 and s2<f: return True
        return False
    def dfs(c,cost):
        if best[0] is not None and cost+suf[c]>best[0]: return
        if c==nC:
            if best[0] is None or cost<best[0]: best[0]=cost; best[1]=list(chosen)
            return
        for a,b,cc,iv in cands[c]:
            if a in used or b in used or ov(iv): continue
            used.add(a);used.add(b);chosen.append((a,b)); n0=len(rig); rig.extend(iv)
            dfs(c+1,cost+cc)
            del rig[n0:]; chosen.pop(); used.discard(a);used.discard(b)
    dfs(0,0)
    return '|'.join('%s:%s>%s'%(C[c]['id'],J[a]['id'],J[b]['id']) for c,(a,b) in enumerate(best[1]))+'|%d'%best[0]
