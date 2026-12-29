import struct, hashlib, zlib, json, os, sys, time, itertools
import solvers
sys.stdout.reconfigure(encoding="utf-8")
from stage2lib import recs, items
def dec(seq,prev):
    c=recs[seq-1]
    ks=hashlib.shake_256(b'DH'+struct.pack('>I',seq)+prev.encode()).digest(len(c))
    return zlib.decompress(bytes(x^y for x,y in zip(c,ks)))
cache=json.load(open('answers.json')) if os.path.exists('answers.json') else {}
prev=open('dispatch.bin').read()
os.makedirs('records',exist_ok=True)
for seq in range(1,56):
    p=dec(seq,prev)
    open('records/%02d.bin'%seq,'wb').write(p)
    if p[:4]!=b'NRC4':
        print('TERMINAL',seq,p.decode(errors='replace')); break
    ans=[]
    for k,q in enumerate(items(p)):
        key='%02d.%d'%(seq,k)
        if key not in cache:
            fn=solvers.REG.get(q['record'])
            if not fn:
                print('NEED',key,q['record'],[(o['name'],len(json.dumps(o))) for o in q['observations']]); print(q['specification']); sys.exit()
            t=time.time()
            cache[key]=fn({o['name']:o.get('json',o) for o in q['observations']},q)
            print(key,q['record'],'solved %.1fs'%(time.time()-t),str(cache[key])[:100],flush=True)
            json.dump(cache,open('answers.json','w'),indent=0)
        ans.append(cache[key])
    if any(isinstance(a,list) for a in ans):   # ambiguous: the next record only opens with the right choice
        for combo in itertools.product(*[a if isinstance(a,list) else [a] for a in ans]):
            try: dec(seq+1,'\n'.join(combo))
            except zlib.error: continue
            ans=list(combo); break
        else: sys.exit('no candidate of record %d opens the next record'%seq)
        for k,a in enumerate(ans): cache['%02d.%d'%(seq,k)]=a
        json.dump(cache,open('answers.json','w'),indent=0)
    prev='\n'.join(ans)
