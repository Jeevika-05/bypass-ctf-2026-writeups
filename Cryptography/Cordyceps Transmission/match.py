# usage: match.py N -> for each record of page N print catalog lines whose spec starts like it
import sys, json
N = int(sys.argv[1]); recs = json.load(open(f'work/pages/p{N}.json'))
cat = open('solvers/catalog.txt').read().split('\n')
for k, r in enumerate(recs):
    key = r['specification'][:45]
    print('rec', k, r['name'], '|', key)
    for l in cat:
        if key[:40] in l.replace("\\'", "'") or r['name'] in l: print('   ->', l[:170])
