import json, sys
from stage2lib import items
def short(v,d=0):
    if isinstance(v,dict): return '{'+', '.join(f'{k}: {short(x,d+1)}' for k,x in list(v.items())[:14])+(' ...%d keys'%len(v) if len(v)>14 else '')+'}'
    if isinstance(v,list): return '['+', '.join(short(x,d+1) for x in v[:3])+(' ...n=%d'%len(v) if len(v)>3 else '')+']'
    s=json.dumps(v); return s[:60]+('...len=%d'%len(s) if len(s)>60 else '')
for q in items(open('records/%02d.bin'%int(sys.argv[1]),'rb').read()):
    print('=====',q['record']); print(q['specification'])
    for o in q['observations']: print(' *',o['name'],short(o.get('json',o)))
