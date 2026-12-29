import itertools, zlib
OPS=['ADD','SUB','MUL','XOR','ROL','MIX']
def ap(op,a,b):
    if op=='ADD': return (a+b)&255
    if op=='SUB': return (a-b)&255
    if op=='MUL': return (a*b)&255
    if op=='XOR': return a^b
    if op=='ROL': s=b%8; return ((a<<s)|(a>>(8-s)))&255
    if op=='MIX': return (3*a+5*b)&255
def ev(expr,mp):
    st=[]
    for t in expr:
        if isinstance(t,int): st.append(t)
        else:
            b=st.pop(); a=st.pop(); st.append(ap(mp[t],a,b))
    assert len(st)==1
    return st[0]
def solve(d):
    tags=d['operators']; best=None
    for order in itertools.permutations(OPS):
        mp=dict(zip(tags,order))
        sc=sum(ev(c['expression'],mp)==c['result'] for c in d['calibration'])
        if best is None or sc>best[0]: best=(sc,mp)
    print('calib matches',best[0],'of',len(d['calibration']),'faults',d['faults'])
    mp=best[1]
    msg=bytes(ev(e,mp) for e in d['program'])
    print(msg, zlib.crc32(msg)==d['crc32'])
    return msg.decode()+'|'+','.join('%s:%s'%(t,mp[t]) for t in sorted(mp))
