from lib import *
import zlib
def lex():
    j=load(29,1,'compound-lexicon.json');J=load(29,1,'long-inscription.json')
    E=[(e['gloss'],e['encoded']) for e in j['examples']];lo,hi=j['minimum_lexeme_length'],j['maximum_lexeme_length']
    def splits(g,s,D):
        out=[]
        def go(i,p,new):
            if i==len(g):
                if p==len(s):out.append(dict(new))
                return
            c=g[i];w=new.get(c) or D.get(c)
            if w:
                if s.startswith(w,p):go(i+1,p+len(w),new)
                return
            for L in range(lo,hi+1):
                if p+L>len(s):break
                w=s[p:p+L]
                if any(v.startswith(w) or w.startswith(v) for v in itertools.chain(D.values(),new.values())):continue
                new[c]=w;go(i+1,p+L,new);del new[c]
        go(0,0,{});return out
    def dfs(D):
        best=None
        for g,s in E:
            if all(c in D for c in g):
                if ''.join(D[c] for c in g)!=s:return
                continue
            o=splits(g,s,D)
            if not o:return
            if best is None or len(o)<len(best):
                best=o
                if len(o)==1:break
        if best is None:yield D;return
        for n in best:yield from dfs({**D,**n})
    for D in dfs({}):
        inv={v:k for k,v in D.items()};s=J['encoded'];out='';p=0
        while p<len(s):
            for L in range(lo,hi+1):
                if s[p:p+L] in inv:out+=inv[s[p:p+L]];p+=L;break
            else:break
        if p==len(s) and len(out)==J['symbol_count'] and zlib.crc32(out.encode())==J['crc32']:
            return out+'|'+','.join(D[c] for c in j['symbols'])
def split():
    j=load(29,2);p=j['p'];O=j['observations']
    c=[int(v) for v in ransac([[pow(x,i,p) for i in range(9)] for x,y in O],[(y-pow(x,9,p))%p for x,y in O],p,len(O)-5)]+[1]
    r=[x for x in range(p) if sum(k*pow(x,i,p) for i,k in enumerate(c))%p==0];assert len(r)==9
    return chk(j,','.join(map(str,r)))
a=lex();assert a;save(29,[a,split()])
