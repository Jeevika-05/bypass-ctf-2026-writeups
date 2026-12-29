import sys
exec(open('analyze.py').read().split("print('encryption model")[0])
want = sys.argv[1:] or ['R9', 'R13']
for rid, t, ch, win, tr, delta in rows:
    if rid not in want: continue
    print(f'== {rid} t={t} pt={ch} win={win}')
    print('wheel parent order xin win xw wired xout | win∈E xin∈E xw∈E wired∈E xout∈E | delta')
    for k, w in enumerate(PATH):
        xin, xout = tr[w]
        xw = (xin + win[w]) % 26
        wd = W[w][xw]
        print(f'  w{w}   p={PAR[w]:2d}  #{k}  {xin:2d} {win[w]:2d} {xw:2d} {wd:2d} {xout:2d} | {int(win[w] in ENG[w])} {int(xin in ENG[w])} {int(xw in ENG[w])} {int(wd in ENG[w])} {int(xout in ENG[w])} | {delta[w] if delta[w] < 13 else delta[w] - 26}')
