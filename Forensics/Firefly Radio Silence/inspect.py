import json, sys
# usage: inspect.py <rec file> [obs index]  -> prints structure of json evidence compactly
d = json.load(open(sys.argv[1])); print(d['record']); print(d['specification'])
def desc(v, depth=0):
    if isinstance(v, dict): return '{' + ', '.join(f'{k}: {desc(x, depth + 1)}' for k, x in v.items()) + '}'
    if isinstance(v, list):
        if not v: return '[]'
        return f'[{len(v)} x {desc(v[0], depth + 1)}]'
    s = repr(v); return s if len(s) < 90 else s[:90] + '...'
for e in d['observations']:
    print('--', e['name']); print('  ', desc(e.get('json', e.get('base64', ''))))
