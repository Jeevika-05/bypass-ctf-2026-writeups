import sys, os, json, base64
sys.path.insert(0,os.path.join(os.path.dirname(os.path.abspath(__file__)),'solvers'))
from common import *
N=int(sys.argv[1])
prev=open(os.path.join(ROOT,'work/dispatch.bin'),'rb').read() if N==1 else open(os.path.join(ROOT,'answers/%d.txt'%(N-1)),'rb').read()
pt=decrypt(N,prev,recs()[N-1]); os.makedirs(os.path.join(ROOT,'work/rec%d'%N),exist_ok=True)
for i,(spec,data) in enumerate(tasks(pt)):
    open(os.path.join(ROOT,'work/rec%d/t%d.spec.txt'%(N,i)),'w').write(spec)
    for d in data:
        fn=os.path.join(ROOT,'work/rec%d/t%d.%s'%(N,i,d['name'])); os.makedirs(os.path.dirname(fn),exist_ok=True)
        if 'json' in d: json.dump(d['json'],open(fn,'w'))
        elif 'base64' in d: open(fn,'wb').write(base64.b64decode(d['base64']))
        else: json.dump(d,open(fn,'w'))
    print(i,spec.split('\n')[0],[(d['name'],[k for k in d if k!='name']) for d in data])
