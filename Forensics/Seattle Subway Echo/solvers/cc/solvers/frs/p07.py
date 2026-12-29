import json, sys
j = json.load(open('work/pages/p7.json'))['evidence'][0]['json']
jobs = j['jobs']; M = j['machines']; N = len(jobs)
rem_m = [0] * M
for jb in jobs:
    for m, d in jb: rem_m[m] += d
rem_job = [[sum(d for _, d in jb[k:]) for k in range(len(jb) + 1)] for jb in jobs]
best = [10**9, None]
def lb(nxt, jr, mr, rm):
    b = 0
    for m in range(M): b = max(b, mr[m] + rm[m])
    for i in range(N): b = max(b, jr[i] + rem_job[i][nxt[i]])
    return b
def dfs(nxt, jr, mr, rm, seq, bound_strict):
    if len(seq) == N * 3:
        mk = max(jr)
        if mk < best[0] or (mk == best[0] and seq < best[1]): best[0], best[1] = mk, list(seq)
        return
    for i in range(N):
        k = nxt[i]
        if k == 3: continue
        m, d = jobs[i][k]
        s = max(jr[i], mr[m]); e = s + d
        o = (jr[i], mr[m]); nxt[i] += 1; jr2 = list(jr); jr2[i] = e; mr2 = list(mr); mr2[m] = e; rm[m] -= d
        if lb(nxt, jr2, mr2, rm) <= best[0]:
            seq.append(i); dfs(nxt, jr2, mr2, rm, seq, False); seq.pop()
        rm[m] += d; nxt[i] -= 1
dfs([0] * N, [0] * N, [0] * M, list(rem_m), [], False)
ans = f"{best[0]}|{','.join(map(str, best[1]))}"
print(ans); open('work/pages/a7.txt', 'w').write(ans)
