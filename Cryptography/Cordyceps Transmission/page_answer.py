# usage: page_answer.py N -> join work/pages/aN_k.txt (k=0..) with LF into aN.txt (needs all records answered)
import sys, json, os
N = int(sys.argv[1]); n = len(json.load(open(f'work/pages/p{N}.json')))
parts = [open(f'work/pages/a{N}_{k}.txt').read() for k in range(n)]
open(f'work/pages/a{N}.txt','w').write('\n'.join(parts)); print(n, 'records ->', repr('\n'.join(parts))[:300])
