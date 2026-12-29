exec(open('seedfit.py').read().split("for P in presses:\n    w=P['old']")[0])
def walk(P,p,d=1):
    w=list(P['old']); vis=[p]; cur=p
    w[p]=(w[p]+d)%26
    while True:
        if w[cur] in E[cur]:
            nx=[par[cur]] if par[cur]>=0 and par[cur] not in vis else []
        else:
            nx=[c for c in ch[cur] if c not in vis][:1]
        if not nx: break
        cur=nx[0]; vis.append(cur); w[cur]=(w[cur]+d)%26
    return vis
for P in presses:
    p=(P['old'][7]+P['pt'])%10
    print(P['id'],'p',p,'walk',walk(P,p),'stepped',sorted(P['S']), 'S' if set(walk(P,p))==set(P['S']) else '')
