from stage2lib import items
import sys
for q in items(open('records/%02d.bin'%int(sys.argv[1]),'rb').read()):
    print('==',q['record'], q['specification'])
    for o in q['observations']: d=o.get('json',o); print(o['name'],{k:str(v)[:int(sys.argv[2])] for k,v in d.items()} if isinstance(d,dict) else str(d)[:400])
