exec(open('analyze.py').read().split('T=42633015')[0].replace('print(','(lambda *a:None)('))
T=42633015
bits=''.join(str(ev[i][1])*((ev[i+1][0]-ev[i][0])//T) for i in range(len(ev)-1))+'1'*16
def dec(b,n,par,stop,msb=False):
    i=0;out=[];err=0;pos=[]
    L=1+n+(par>0)+stop
    while True:
        i=b.find('0',i)
        if i<0 or i+L>len(b): return out,err,pos
        f=b[i:i+L]; d=f[1:1+n]; v=int(d if msb else d[::-1],2)
        ok=f[-stop:]=='1'*stop
        if par: ok = ok and (d.count('1')+int(f[1+n]))%2==par-1
        if ok: out.append(v);pos.append(i);i+=L
        else: err+=1;i+=1
for n in (8,7):
  for par in (0,1,2):
    for stop in (1,2):
      for inv in (0,1):
        b=bits.translate(str.maketrans('01','10')) if inv else bits
        o,e,p=dec(b,n,par,stop)
        print(n,['N','E','O'][par],stop,'inv' if inv else '   ','bytes',len(o),'err',e)

print('--- 8N1')
o,e,p=dec(bits,8,0,1)
prev=None;pk=[]
for v,i in zip(o,p):
    gap=i-(prev+10) if prev is not None else i
    if prev is None or gap>0: pk.append((gap,[]))
    pk[-1][1].append(v);prev=i
for g,b in pk: print('gap',g,'len',len(b),bytes(b).hex())

print('--- sorted by first byte')
P=[b for g,b in pk]
print('xor ok', sum(a^b==c for a,b,c in P),'of',len(P))
for k,(a,b,c) in sorted(enumerate(P), key=lambda x:x[1][0]): print(f'seq {a:2d} data {b:02x} pos {k:2d}')

print('--- by checksum')
good={a:b for a,b,c in P if a^b==c}
bad=[(a,b,c,(a+b)&255) for a,b,c in P if a^b!=c]
print('good seqs', len(good), sorted(good))
for a,b,c,s in bad: print(f'bad seq {a:2d} data {b:02x} chk {c:02x} xor {a^b:02x} diff {c^a^b:02x}')
print('good data', bytes(good[k] for k in sorted(good)).hex())
