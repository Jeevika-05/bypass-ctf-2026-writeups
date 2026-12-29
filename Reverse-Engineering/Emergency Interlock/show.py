import json,sys
d=json.loads(open('work/rec/%s.txt'%sys.argv[1]).read())
def trim(o,depth=0):
    if isinstance(o,list): return [trim(x,depth+1) for x in o[:int(sys.argv[2]) if len(sys.argv)>2 else 3]]+(['...%d total'%len(o)] if len(o)>3 else [])
    if isinstance(o,dict): return {k:trim(v,depth+1) for k,v in o.items()}
    return o
print(d.get('note'),list(d))
print(d.get('description'))
for e in d.get('evidence',[]): print(e['name'],json.dumps(trim(e.get('json',e))))
