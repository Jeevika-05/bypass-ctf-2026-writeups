import sys
def solve(d):
    jobs=d['jobs']; J=len(jobs); M=d['machines']
    total=sum(len(j) for j in jobs)
    remM=[0]*M
    for j in jobs:
        for m,du in j: remM[m]+=du
    remJ=[sum(du for m,du in j) for j in jobs]
    best=[10**9,None]
    prog=[0]*J; jr=[0]*J; mr=[0]*M; seq=[]
    def dfs():
        if len(seq)==total:
            ms=max(jr)
            if ms<best[0]: best[0]=ms; best[1]=seq[:]
            return
        # lower bound
        lb=max(max(jr[j]+remJ[j] for j in range(J)), max(mr[m]+remM[m] for m in range(M)))
        if lb>best[0]: return
        for j in range(J):
            if prog[j]==len(jobs[j]): continue
            m,du=jobs[j][prog[j]]
            st=max(jr[j],mr[m]); 
            oj,om=jr[j],mr[m]
            jr[j]=mr[m]=st+du; prog[j]+=1; remM[m]-=du; remJ[j]-=du; seq.append(j)
            dfs()
            seq.pop(); prog[j]-=1; remM[m]+=du; remJ[j]+=du; jr[j]=oj; mr[m]=om
    dfs()
    return '%d|%s'%(best[0],','.join(map(str,best[1])))
