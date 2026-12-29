import json, collections
from run import bulletins
B = list(bulletins(open('records/005.html',encoding='utf8').read()))
D = B[0][2]['parallel-corpus.json']
EX, Q = D['examples'], D['queries']
