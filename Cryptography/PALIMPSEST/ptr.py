exec(open('seedfit.py').read().split("for P in presses:\n    w=P['old']")[0])
def walkseq(P,s):
    # return ordered visit lists consistent
    out=[]
    def rec(w,vis):
        nx=[]
        if P['new'][w] in E[w]:
            if par[w]>=0 and par[w] not in vis: nx=[par[w]]
        else: nx=[c for c in ch[w] if c not in vis]
        if not nx:
            if set(vis)==set(P['S']): out.append(list(vis))
            return
        for n in nx: rec(n,vis+[n])
    rec(s,[s]); return out
prev=None
for P in presses:
    js=[j for j in range(10) for s in P['seeds'] if (P['pt']+P['old'][j])%10==s]
    seq=[walkseq(P,s) for s in P['seeds']]
    print(P['id'],'seeds',P['seeds'],'js',sorted(set(js)),'prev walks',prev,'this walks',seq)
    prev=seq if P['id'][-1]!='x' else None
