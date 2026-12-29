import re, collections
ev=[];t=0;sym={}
cur={}
for line in open('work/handout/capture.vcd'):
    line=line.strip()
    if line.startswith('#'): t=int(line[1:])
    elif line and line[0] in '01' and line[1:] in ('d','n'):
        if line[1:]=='d': ev.append((t,int(line[0])))
print('DATA events',len(ev),'first',ev[:12],'last',ev[-3:])
iv=[b[0]-a[0] for a,b in zip(ev,ev[1:])]
s=sorted(iv)
print('min',s[:40]); print('max',s[-60:])

T=42633015
runs=[(ev[i][1], round((ev[i+1][0]-ev[i][0])/T)) for i in range(len(ev)-1)]
print('exact', all((b[0]-a[0])%T==0 for a,b in zip(ev,ev[1:])))
for lv in (0,1): print('level',lv, sorted(collections.Counter(n for l,n in runs if l==lv).items()))
bits=''.join(str(l)*n for l,n in runs)+str(ev[-1][1])
print(len(bits))
print(bits)
