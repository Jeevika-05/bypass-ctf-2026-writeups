exec(open('analyze.py').read().split("print('encryption model")[0])
print('press   parent->child  p_old p_new  old∈E[p] new∈E[p] | child_win child_new | child stepped | siblings stepped')
for rid, t, ch, win, tr, delta in rows:
    stepped = {w for w in range(10) if delta[w]}
    for p in sorted(stepped):
        for c in CH[p]:
            new_p = (win[p] + delta[p]) % 26
            sibs = [s for s in CH[p] if s != c]
            print(f'{rid}.{t} {ch}  {p}->{c}   {win[p]:2d} {new_p:2d}   {int(win[p] in ENG[p])}  {int(new_p in ENG[p])}   | {win[c]:2d}  {int(win[c] in ENG[c])} | {"STEP" if delta[c] else "----"} | sib {[(s, int(delta[s] != 0)) for s in sibs]}')
