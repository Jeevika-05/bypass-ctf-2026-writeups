import json,zlib,hashlib,itertools,struct
from collections import Counter,defaultdict
lines=open('Saint_Marys_Circuit_full.vcd').read().split('\n')
ctl=json.loads(lines[10][len('$comment CONTROL '):-len(' $end')])
state={'A':0,'B':0,'C':0,'D':0,'E':0};samples=[]
for l in lines[12:]:
    if not l: continue
    if l[0]=='#': continue
    if l[0]=='b':
        v,i=l[1:].split();state[i]=int(v,2)
    else:
        i=l[1:];new=int(l[0])
        if i=='A' and state['A']==0 and new==1: samples.append(dict(state))
        state[i]=new
print(len(samples),Counter(s['B'] for s in samples))
m0=[(s['C'],s['D']) for s in samples if s['B']==0]
m1=bytes([s['D'] for s in samples if s['B']==1])
m2=[s['E'] for s in samples if s['B']==2]
# NB: the sample is taken at the rising edge using values *before* update at same timestamp? check state ordering below
print(len(m0),len(m1),len(m2))
json.dump(dict(m0=m0,m1=list(m1),m2=m2),open('stage2_samples.json','w'))
