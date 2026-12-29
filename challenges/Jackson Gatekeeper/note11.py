#!/usr/bin/env python3
"""Note 11: undo the integer square-add updates in reverse order."""
import json, hashlib
d = json.load(open('work/page11.txt', encoding='utf-8'))
o = d['evidence'][0]['json']
v = [int(x) for x in o['terminal']]
for i, j, c in reversed(o['operations']):
    assert i != j
    v[i] -= c * v[j] ** 2
ans = ','.join(map(str, v))
assert hashlib.sha256(ans.encode()).hexdigest() == o['answer_sha256']
print(ans)
open('work/answer11.txt', 'w').write(ans)
