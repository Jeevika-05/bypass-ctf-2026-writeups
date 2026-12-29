# usage: keys.py N k -> print structure of each observation json of record k on page N (keys, lengths, 400-char preview)
import sys, json
N, k = int(sys.argv[1]), int(sys.argv[2])
r = json.load(open(f'work/pages/p{N}.json'))[k]
for e in r['observations']:
    j = e.get('json', e.get('base64'))
    print('##', e['name'], type(j).__name__, list(j.keys()) if isinstance(j, dict) else len(j))
    if isinstance(j, dict):
        for kk, v in j.items():
            print('  ', kk, len(v) if hasattr(v, '__len__') else '', json.dumps(v)[:int(sys.argv[3]) if len(sys.argv) > 3 else 400])
