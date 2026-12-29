"""Every tree edge with at least one moved end: which ends moved and the engage state of both."""
from fresh import *
rows=[]
for rid,i,o,n,d,pt,ct in presses:
    for c in range(1,10):
        p=PAR[c]
        if p in d or c in d:
            kind='both' if p in d and c in d else ('ponly' if p in d else 'conly')
            f=lambda v,w:('E' if v[w] in ENG[w] else '.')
            rows.append((CH[p].index(c),kind,p,c,f"{rid}.{i}",f(o,p)+f(n,p),f(o,c)+f(n,c),o[p],n[p],o[c],n[c],d.get(p,0),d.get(c,0)))
for r in sorted(rows):
    print('child%d %-5s %d-%d %-6s P(old,new)=%s C=%s  p %2d>%2d c %2d>%2d  d=%+d,%+d'%((r[0]+1,)+r[1:]))
