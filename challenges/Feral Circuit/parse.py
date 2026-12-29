import sys, pickle
# parse VCD -> samples at rising CLK: (mode, ref, bus, archive)
cur={}
samples=[]
clk=0
with open(sys.argv[1]) as f:
    for line in f:
        line=line.strip()
        if not line or line[0] in '$': continue
        if line[0]=='#':
            continue
        if line[0]=='b':
            v,i=line[1:].split()
            cur[i]=int(v,2)
        else:
            v,i=line[0],line[1:]
            if i=='A':
                if v=='1' and clk==0:
                    samples.append((cur.get('B'),cur.get('C'),cur.get('D'),cur.get('E')))
                clk=int(v)
pickle.dump(samples,open(sys.argv[2],'wb'))
from collections import Counter
print(len(samples), Counter(s[0] for s in samples))
# run boundaries
prev=None;start=0
for k,s in enumerate(samples+[(None,)*4]):
    if s[0]!=prev:
        if prev is not None: print('mode',prev,'from',start,'to',k-1)
        prev=s[0];start=k
