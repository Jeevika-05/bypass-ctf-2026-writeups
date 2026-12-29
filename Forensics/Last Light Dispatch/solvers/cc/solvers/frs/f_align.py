import json, sys
j = json.load(open(sys.argv[1]))['observations'][0]['json']
A, B, S, De, In = j['first'], j['second'], j['substitution'], j['deletion'], j['insertion']
n, m = len(A), len(B); INF = 10 ** 18
# suf[i][k] = min cost to align A[i:], B[k:]
suf = [[INF] * (m + 1) for _ in range(n + 1)]; suf[n][m] = 0
for i in range(n, -1, -1):
    for k in range(m, -1, -1):
        if i == n and k == m: continue
        c = INF
        if i < n: c = min(c, De[A[i]] + suf[i + 1][k])
        if k < m: c = min(c, In[B[k]] + suf[i][k + 1])
        if i < n and k < m: c = min(c, S[A[i]][B[k]] + suf[i + 1][k + 1])
        suf[i][k] = c
i = k = 0; ops = []
while i < n or k < m:
    cur = suf[i][k]
    if i < n and De[A[i]] + suf[i + 1][k] == cur: ops.append('D'); i += 1
    elif k < m and In[B[k]] + suf[i][k + 1] == cur: ops.append('I'); k += 1
    else: ops.append('M'); i += 1; k += 1
ans = f"{suf[0][0]}|{''.join(ops)}"; print(ans); open(sys.argv[2], 'w').write(ans)
