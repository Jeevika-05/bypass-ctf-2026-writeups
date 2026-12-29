from stage2lib import items
import json,sys
for q in items(open('records/%02d.bin'%int(sys.argv[1]),'rb').read())[int(sys.argv[2]):]:
    print('==',q['record']); print(q['specification'])
    for o in q['observations']:
        d=o.get('json',o)
        print(o['name'], {k:(v if len(json.dumps(v))<200 else json.dumps(v)[:200]+' (n=%d)'%len(v)) for k,v in d.items()} if isinstance(d,dict) else str(d)[:600])
