import zlib, hashlib
from collections import Counter, defaultdict
def solve(files):
    T=files['compound-traces.json']; R=files['recording.json']; S=T['states']; A=T['input_symbols']
    out={}
    for t in T['traces']: out.setdefault((t['start'],t['inputs'][0]),Counter())[t['outputs'][0]]+=1
    out={k:v.most_common(1)[0][0] for k,v in out.items()}; assert len(out)==len(S)*len(A)
    inv={(i,o):s for (s,i),o in out.items()}; assert len(inv)==len(out)
    votes=defaultdict(Counter)
    for t in T['traces']:
        ins=t['inputs']; os_=t['outputs']; st=[t['start']]
        for k in range(1,len(ins)):
            s=inv.get((ins[k],os_[k])); st.append(s)
        st.append(t['end'])
        for k in range(len(ins)):
            if st[k] is not None and st[k+1] is not None: votes[(st[k],ins[k])][st[k+1]]+=1
    delta={}
    for s in S:
        for i in A:
            c=votes[(s,i)].most_common(); delta[(s,i)]=c[0][0]
            if len(c)>1: print('conflict',s,i,c)
    # also check against ends
    s=R['initial']; text=[]
    rev={(s_,o):i for (s_,i),o in out.items()}
    for b in R['encoded']:
        i=rev[(s,b)]; text.append(i); s=delta[(s,i)]
    msg=''.join(text); print(msg[:60],'end',s,R['terminal'],'crc',zlib.crc32(msg.encode())==R['crc32'])
    table='\n'.join('%s,%s,%d,%s'%(s,i,out[(s,i)],delta[(s,i)]) for s in S for i in A)
    return msg+'|'+hashlib.sha256(table.encode()).hexdigest()
