import zlib, sys
from collections import defaultdict
sys.setrecursionlimit(10000)
def lcp(strs):
    p=strs[0]
    for s in strs[1:]:
        k=0
        while k<min(len(p),len(s)) and p[k]==s[k]: k+=1
        p=p[:k]
    return p
def solve(files):
    ex=files['compound-lexicon.json']['examples']; S=files['compound-lexicon.json']['symbols']; L=files['long-inscription.json']
    lo,hi=2,4
    cand={s:None for s in S}
    first=defaultdict(list); last=defaultdict(list)
    for e in ex: first[e['gloss'][0]].append(e['encoded']); last[e['gloss'][2]].append(e['encoded'])
    cands={}
    for s in S:
        cs=set()
        if s in first:
            p=lcp(first[s]); cs1={p[:k] for k in range(lo,hi+1) if len(p)>=k}
        else: cs1=None
        if s in last:
            q=lcp([x[::-1] for x in last[s]])[::-1]; cs2={q[len(q)-k:] for k in range(lo,hi+1) if len(q)>=k}
        else: cs2=None
        cs=cs1 if cs2 is None else (cs2 if cs1 is None else None)
        cands[s]=(cs1,cs2)
    # candidate strings: from pos1 prefix options; require suffix options too
    final={}
    for s,(a,b) in cands.items():
        final[s]=sorted(a) if a else sorted(b)
    print({s:final[s] for s in list(final)[:5]})
    order=sorted(S,key=lambda s:len(final[s]))
    assign={}
    byexs=defaultdict(list)
    for e in ex:
        for s in set(e['gloss']): byexs[s].append(e)
    sols=[]
    def consistent(s):
        for e in byexs[s]:
            g=e['gloss']
            if all(c in assign for c in g):
                if ''.join(assign[c] for c in g)!=e['encoded']: return False
            else:
                # partial prefix check
                pre=''
                for c in g:
                    if c not in assign: break
                    pre+=assign[c]
                if not e['encoded'].startswith(pre): return False
                suf=''
                for c in reversed(g):
                    if c not in assign: break
                    suf=assign[c]+suf
                if not e['encoded'].endswith(suf): return False
        # prefix-free
        for c,w in assign.items():
            if c!=s and (w.startswith(assign[s]) or assign[s].startswith(w)): return False
        return True
    def rec(k):
        if len(sols)>1: return
        if k==len(order): sols.append(dict(assign)); return
        s=order[k]
        for w in final[s]:
            assign[s]=w
            if consistent(s): rec(k+1)
            del assign[s]
    rec(0)
    print('solutions',len(sols)); assert len(sols)==1
    d=sols[0]; inv={w:s for s,w in d.items()}
    enc=L['encoded']; out=[]; i=0
    while i<len(enc):
        for k in (2,3,4):
            if enc[i:i+k] in inv: out.append(inv[enc[i:i+k]]); i+=k; break
        else: raise Exception('decode fail at %d'%i)
    msg=''.join(out); print(msg,len(msg)==L['symbol_count'],zlib.crc32(msg.encode())==L['crc32'])
    return msg+'|'+','.join(d[s] for s in S)
