import hashlib
def solve(d):
    out={};nxt={}
    for s,i,o,n in d['probes']: out[(s,i)]=o; nxt[(s,i)]=n
    print('table entries',len(out))
    rev={(s,o):i for (s,i),o in out.items()}
    s=0; res=[]
    for o in d['target']:
        i=rev[(s,o)]; res.append(i); s=nxt[(s,i)]
    ans=''.join(map(str,res)); print('sha ok',hashlib.sha256(ans.encode()).hexdigest()==d['answer_sha256'])
    return ans
