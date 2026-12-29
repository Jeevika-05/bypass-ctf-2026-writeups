import json,sys,math
d=json.load(open(sys.argv[1]))
g=0
for a,b,c,r in d['bench']:
    g=math.gcd(g,a*b+c-r); print(a,b,c,r,(a*b+c-r))
print('gcd',g)
allv=[v for s in d['streams'] for k in s for row in s[k] for v in row]
print(max(allv), max(v for r in d['bench'] for v in r))
