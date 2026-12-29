from collections import defaultdict, Counter
TS={'ak':'past','um':'present','es':'future'}; NUM={'il':'one','or':'many'}
def parse(u):
    kind=lambda w:'S' if w.startswith('qu') else 'O' if w.startswith('za') else 'V'
    return {kind(w):w for w in u.split()}
def solve(d):
    nstem=defaultdict(Counter); vstem=defaultdict(Counter)
    for e in d['examples']:
        s,sn,v,o,on,t=e['gloss']; P=parse(e['utterance'])
        nstem[P['S'][2:-2]][s]+=1; nstem[P['O'][2:-2]][o]+=1; vstem[P['V'][:-2]][v]+=1
    N={k:[g for g in c if g!='?'][0] for k,c in nstem.items()}; V={k:[g for g in c if g!='?'][0] for k,c in vstem.items()}
    out=[]
    for q in d['queries']:
        P=parse(q)
        out.append('-'.join([N[P['S'][2:-2]],NUM[P['S'][-2:]],V[P['V'][:-2]],N[P['O'][2:-2]],NUM[P['O'][-2:]],TS[P['V'][-2:]]]))
    return '|'.join(out)
