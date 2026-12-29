# usage: showrec.py N [all]  -> decrypt record N; previous = dispatch (N=1) else ans/(N-1).txt (answers of record N-1 joined by LF), or 'all' = answers 1..N-1 joined
import sys; sys.path.insert(0,".")
import json,struct,os
from stage2c import dec,recs
n=int(sys.argv[1])
if n==1: prev=open('dispatch.txt').read()
elif len(sys.argv)>2: prev='\n'.join(open('ans/%d.txt'%i).read() for i in range(1,n))
else: prev=open('ans/%d.txt'%(n-1)).read()
pt=dec(n,prev,recs[n-1])
if not pt.startswith(b'FWR3'):
    print('TERMINAL',pt);sys.exit()
p=4;parts=[];cur=None
while p<len(pt):
    tag=pt[p:p+4];ln=struct.unpack('>I',pt[p+4:p+8])[0];body=pt[p+8:p+8+ln];p+=8+ln
    if tag==b'SPEC': cur=[body.decode(),None];parts.append(cur)
    else: cur[1]=body
for k,(s,dta) in enumerate(parts):
    open('rec%02d_%d.json'%(n,k+1),'wb').write(dta)
    print('--- part',k+1,len(dta));print(s)
