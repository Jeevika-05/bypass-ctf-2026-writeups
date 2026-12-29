import json
exec(open('walker_seed.py').read().split("for P in presses:\n    P['seeds']")[0])
for P in presses:
    P['seeds']=[s for s in P['S'] if frozenset(P['S']) in walks(P,s)]
W=json.load(open(D+'machine.json'))['wiring']; path=m['letter_path']
for P in presses:
    w=P['old']; x=P['pt']; sig=[x]
    for k in path:
        x=(W[k][(x+w[k])%26]-w[k])%26; sig.append(x)
    P['sig']=sig
    pred=(w[7]+P['pt'])%10
    print(P['id'],'pt',P['pt'],'ct',P['ct'],'seed',P['seeds'],'pred',pred,'OK' if pred in P['seeds'] else '--','w7',w[7],'sig',sig)
