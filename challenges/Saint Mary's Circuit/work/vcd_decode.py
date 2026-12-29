# usage: vcd_decode.py <vcd> ; decodes token per CONFIG9, prints summary (never prints raw lines)
import sys,json,re,hashlib,hmac,base64,zlib,struct
from collections import defaultdict
path=sys.argv[1]
lines=open(path).read().split('\n')
cfg=None;sealed=None;idmap={};start=0
for i,l in enumerate(lines):
    if l.startswith('$comment CONFIG9'): cfg=json.loads(l[len('$comment CONFIG9 '):-len(' $end')])
    elif l.startswith('$comment SEALED9'): sealed=l[len('$comment SEALED9 '):-len(' $end')]
    elif l.startswith('$var'):
        p=l.split();idmap[p[3]]=(p[4],int(p[2]))
    elif l.startswith('$enddefinitions'): start=i+1
# parse value changes
state={n:0 for n,_ in idmap.values()}
events=[] # (time, snapshot-after-timestamp, clk_prev, clk_new)
cur=None;prev_clk=0
def snap(): return dict(state)
t=None;changed_clk=None
blocks=[]
for l in lines[start:]:
    if not l or l.startswith('$'): continue
    if l[0]=='#':
        if t is not None: blocks.append((t,snap(),clk_before,state['clk']))
        t=int(l[1:]);clk_before=state['clk'];continue
    if l[0]=='b':
        v,idn=l[1:].split();name=idmap[idn][0];state[name]=int(v,2)
    else:
        name=idmap[l[1:]][0];state[name]=int(l[0])
if t is not None: blocks.append((t,snap(),clk_before,state['clk']))
print('timestamps',len(blocks))
mods={m['module']:m for m in cfg['modules']}
def recover_wiring(m):
    tw=m['training_words'];raw=m['raw_train']
    mask=raw[0]  # logical 0 -> raw = mask
    perm={}  # logical bit k -> raw bit position
    for k in range(12):
        x=raw[1+k]^mask
        assert x and x&(x-1)==0,(m['module'],k,x)
        perm[k]=x.bit_length()-1
    assert sorted(perm.values())==list(range(12))
    return mask,perm
def unwire(raw,mask,perm):
    x=raw^mask;w=0
    for k in range(12):
        w|=((x>>perm[k])&1)<<k
    return w
def hamming(w):
    # positions 1..12 from LSB; parity at 1,2,4,8; even parity
    bits=[(w>>(i-1))&1 for i in range(1,13)]
    syn=0
    for p in (1,2,4,8):
        par=0
        for i in range(1,13):
            if i&p: par^=bits[i-1]
        if par: syn|=p
    if syn:
        if syn>12: return None
        bits[syn-1]^=1
    data=[bits[i-1] for i in (3,5,6,7,9,10,11,12)]
    return sum(b<<k for k,b in enumerate(data))
def gray_dec(g):
    s=0
    while g: s^=g;g>>=1
    return s
token=''
results={}
for mn in sorted(mods):
    m=mods[mn];edge=m['active_edge']
    cal=[];data=[]
    for t,s,cb,ca in blocks:
        if not s['valid'] or s['module']!=mn: continue
        if edge=='falling' and not(cb==1 and ca==0): continue
        if edge=='rising' and not(cb==0 and ca==1): continue
        (cal if s['cal'] else data).append((t,s['index'],s['bus']))
    m['raw_train']=[b for _,_,b in cal]
    print('module',mn,edge,'cal',len(cal),'data',len(data))
    if len(m['raw_train'])!=len(m['training_words']):
        print('  training count mismatch',len(m['raw_train']),len(m['training_words']))
    results[mn]=(cal,data)
json.dump({str(k):v for k,v in results.items()},open('vcd_edges.json','w'))
# ---- decode
cfgmods=mods
tok=''
for mn in sorted(mods):
    m=mods[mn];cal,data=results[mn]
    mask,perm=recover_wiring(m)
    # verify all training words
    for tw,(_,_,rawv) in zip(m['training_words'],cal):
        assert unwire(rawv,mask,perm)==tw,(mn,tw)
    seqs=[]
    for t,idx,bus in data:
        seq=gray_dec(idx);li=(seq-m['start_sequence'])%256
        w=unwire(bus,mask,perm);d=hamming(w)
        seqs.append((li,d,t))
    seqs.sort()
    assert [s[0] for s in seqs]==list(range(m['data_count'])),(mn,[s[0] for s in seqs])
    prev=0;orig=[]
    for li,d,t in seqs:
        prev^=d;orig.append(prev)
    h=bytes(orig).hex();tok+=h
    print(mn,h)
open('token.txt','w').write(tok);print(len(tok))
# decrypt archive
a=cfg['archive'];ct=base64.b64decode(sealed)
key=hashlib.sha256(tok.encode()).digest();nonce=bytes.fromhex(a['nonce'])
ks=b'';c=0
while len(ks)<len(ct): ks+=hmac.new(key,nonce+struct.pack('>I',c),hashlib.sha256).digest();c+=1
try:
    pt=zlib.decompress(bytes(x^y for x,y in zip(ct,ks)))
    print(len(pt),hashlib.sha256(pt).hexdigest()==a['sha256'])
    open('Saint_Marys_Circuit_full.vcd','wb').write(pt)
except Exception as e: print('decrypt fail',e)
