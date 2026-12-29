import json,zlib
o=json.load(open('page06.json'))['evidence']
cap=o[0]['json']['encoded']; tr=o[1]['json']['training']
par=lambda v: bin(v).count('1')&1
def enc_ch(bits,mask,pol):
    h=0;out=[]
    for b in bits:
        x=(h<<1)|b; out.append(par(x&mask)^pol); h=x&15
    return out
best=[]
for ch in range(3):
    sc=[]
    for mask in range(1,32):
        for pol in (0,1):
            err=0
            for t in tr:
                ib=[int(c) for c in t['input']]; ob=[int(c) for c in t['output']][ch::3]
                e=enc_ch(ib,mask,pol); err+=sum(a!=b for a,b in zip(e,ob))
            sc.append((err,mask,pol))
    sc.sort(); print(ch,sc[:3]); best.append(sc[0])
masks=[b[1] for b in best]; pols=[b[2] for b in best]
# viterbi
rx=[int(c) for c in cap]; n=len(rx)//3
INF=10**9
cost=[0]+[INF]*15; hist=[[] for _ in range(16)]
back=[]
for i in range(n):
    r=rx[3*i:3*i+3]; nc=[INF]*16; bk=[None]*16
    for h in range(16):
        if cost[h]>=INF: continue
        for b in (0,1):
            x=(h<<1)|b; nh=x&15
            d=sum((par(x&m)^p)!=rr for m,p,rr in zip(masks,pols,r))
            if cost[h]+d<nc[nh]: nc[nh]=cost[h]+d; bk[nh]=(h,b)
    cost=nc; back.append(bk)
print('final cost state0',cost[0],'min',min(cost))
s=0;bits=[]
for bk in reversed(back):
    h,b=bk[s]; bits.append(b); s=h
bits=bits[::-1]
assert bits[-4:]==[0,0,0,0]
bits=bits[:-4]
bs=bytes(int(''.join(map(str,bits[i:i+8])),2) for i in range(0,len(bits)-len(bits)%8,8))
print(len(bits),bs)
msg,crc=bs[:-4],int.from_bytes(bs[-4:],'big')
print(zlib.crc32(msg)==crc)
ans=msg.decode()+'|'+','.join(map(str,masks))+'|'+''.join(map(str,pols))
print(ans); open('ans/6.txt','w').write(ans)
