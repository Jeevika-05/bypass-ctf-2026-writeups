import pickle, collections
data=pickle.load(open('learn2.pkl','rb'))
for msg in sorted(set(r['msg'] for r in data)):
    rs=[r for r in data if r['msg']==msg]
    seqs=collections.defaultdict(list)
    for r in rs:
        w=list(r['w'])
        for (c,d,k) in r['lg']:
            seqs[c].append((r['i'],w[c],d)); w[c]=(w[c]+d)%26
    print(msg)
    for c in sorted(seqs):
        print('  w%d'%c, ''.join('+' if d>0 else '-' for _,_,d in seqs[c]))
