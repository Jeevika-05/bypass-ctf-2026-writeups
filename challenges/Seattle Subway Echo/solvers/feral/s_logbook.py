import hashlib
from collections import Counter
sha=lambda s: hashlib.sha256(s.encode()).hexdigest()
def solve(files):
    am=files['amber.json']['fragments']; ob=files['obsidian.json']['fragments']; H=files['headers.json']
    hs=H['headers']; off={}
    for m in ('amber','obsidian'):
        c=Counter(x['raw']-x['trusted'] for x in H['clock_calibration'] if x['medium']==m)
        off[m],cnt=c.most_common(1)[0]; print(m,'offset',off[m],'votes',cnt)
    A=[(x['raw_time']-off['amber'],x['fragment']) for x in am]; O=[(x['raw_time']-off['obsidian'],x['fragment']) for x in ob]
    valid={}  # digest -> (header,payload)
    for h in hs:
        ca=[f for t,f in A if abs(t-h['time'])<=2]; co=[f for t,f in O if abs(t-h['time'])<=2]
        found=[]
        for a in ca:
            for o in co:
                p=a+o
                if sha('%s|%d|%d|%s|%s'%(h['id'],h['sequence'],h['time'],p,h['parent']))==h['digest']: found.append(p)
        if found: valid[h['digest']]=(h,found[0])
    print('valid headers',len(valid),'of',len(hs))
    # chain backwards from terminal
    by_seq={}
    chains=[]
    def back(d,seq,acc):
        if d not in valid: return
        h,p=valid[d]
        if h['sequence']!=seq: return
        acc=[(h,p)]+acc
        if seq==0:
            if h['parent']==H['genesis']: chains.append(acc)
            return
        back(h['parent'],seq-1,acc)
    back(H['terminal'],H['records']-1,[])
    print('chains',len(chains)); assert len(chains)==1
    ch=chains[0]
    ids=[h['id'] for h,p in ch]; payload=''.join(p for h,p in ch)
    print(payload)
    return ','.join(ids)+'|'+hashlib.sha256(payload.encode()).hexdigest()
