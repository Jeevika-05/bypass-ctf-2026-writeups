from stage2lib import items
q=items(open('records/37.bin','rb').read())[1]
d=q['observations'][0]['json']
for k,v in d.items():
    if k in('examples','queries'):
        print(k,len(v))
        for e in v: print('  ', e if k=='queries' else e['utterance']+' | '+' '.join(e['gloss']))
    else: print(k,v)
