"""python shape.py NN [maxitems] : compact structure of every JSON file of a record"""
import json,sys,glob
M=int(sys.argv[2]) if len(sys.argv)>2 else 3
def sh(v,d=0):
    if isinstance(v,dict):
        ks=list(v)
        return '{'+', '.join('%r: %s'%(k,sh(v[k],d+1)) for k in (ks if len(ks)<=14 else ks[:M]))+(' ..%d keys'%len(ks) if len(ks)>14 else '')+'}'
    if isinstance(v,list):
        if len(json.dumps(v))<160:return json.dumps(v)
        return '[%s ..len %d]'%(', '.join(sh(x,d+1) for x in v[:M]),len(v))
    s=json.dumps(v);return s if len(s)<300 else s[:300]+'...(%d)'%len(s)
seen={}
for f in sorted(glob.glob('work/rec/%s/*/*'%sys.argv[1])):
    k=(f.split(chr(92))[-2],f.rsplit('.',1)[-1]);seen[k]=seen.get(k,0)+1
    if seen[k]>8:continue
    if f.endswith('SPEC') or f.endswith('DATA'):continue
    try:print('##',f,sh(json.load(open(f,encoding='utf-8')))[:2200])
    except ValueError:print('##',f,'(raw)',open(f,'rb').read()[:120])
