exec(open('functional.py').read().split("print(len(clean)")[0])
print('PATH', PATH, 'parent', PAR, 'children', CH)
for c in clean[-10:]:
    win, tr, pt, st, i = c
    print(i, chr(65 + pt), 'stepped', sorted(st), 'win', win)
    print('    along PATH: ', ' '.join(f'w{w}[{tr[w][0]:2d}>{tr[w][1]:2d} in{"*" if win[w] in ENG[w] else " "}]' for w in PATH))
