import json,base64,io,wave,array,math,zlib,hashlib
# ---- part 1: carry cipher  y=a*x+b+S, S<-3S+5x+y over F257
d=json.load(open('rec18_1.json'))[0]['json'];p=d['p']
def check(a,b,S,xs,ys):
    bad=0
    for x,y in zip(xs,ys):
        bad+=(a*x+b+S)%p!=y
        S=(3*S+5*x+y)%p
    return bad==0
keys=[]
xs,ys=d['probes'][0]
for a in range(1,p):
    # c=S+b from the first pair, then the second pair fixes S
    c=(ys[0]-a*xs[0])%p
    # y1 = a*x1 + b + 3S + 5x0 + y0, with b = c - S  ->  2S = y1 - a*x1 - c - 5x0 - y0
    S=(ys[1]-a*xs[1]-c-5*xs[0]-ys[0])*pow(2,-1,p)%p;b=(c-S)%p
    n=sum(check(a,b,S,*pr) for pr in d['probes'])
    if b and n>len(d['probes'])//2: keys.append((n,a,b,S))
print('keys (probes matched,a,b,S)',keys,'of',len(d['probes']))
_,a,b,S=max(keys);msg=[]
for y in d['target']:
    x=(y-b-S)*pow(a,-1,p)%p;msg.append(x);S=(3*S+5*x+y)%p
a1=bytes(msg).decode();print(a1,'sha ok',hashlib.sha256(a1.encode()).hexdigest()==d['answer_sha256'])
# ---- part 2: spectrum card
E={o['name']:o for o in json.load(open('rec18_2.json'))}
def wav(n):
    w=wave.open(io.BytesIO(base64.b64decode(E[n]['base64'])))
    return w.getframerate(),array.array('h',w.readframes(w.getnframes()))
card=E['terminal-card.json']['json'];rate,tr=wav('training.wav');_,rec=wav('recording.wav')
train=card['training_symbols'];A=card['alphabet'];F=card['nominal_frequency_candidates']
L=len(tr)/len(train);k=L/card['nominal_training_samples']
print('rate',rate,'training',len(tr),'recording',len(rec),'symbol',L,'clock',k)
def power(sig,f):
    c=2*math.cos(2*math.pi*f/k/rate);s1=s2=0.0
    for v in sig: s1,s2=v+c*s1-s2,s1
    return (s1*s1+s2*s2-c*s1*s2)/max(len(sig),1)
book={}
for i,s in enumerate(train):
    seg=tr[round(i*L):round((i+1)*L)]
    P=sorted(((power(seg,f),f) for f in F),reverse=True)
    book[s]=tuple(sorted((P[0][1],P[1][1])))
    if P[1][0]<4*P[2][0]: print('weak',s,[(f,round(v/P[0][0],3)) for v,f in P[:4]])
print('unique pairs',len(set(book.values())))
L=round(L);sync=card['sync'];n=len(sync)+card['payload_symbols']+7
cands=[]
for delta in card['actual_duration_delta_candidates']:
    for mode,(s,l) in {'L,L+d':(L,L+delta),'L-d/2,L+d/2':(L-delta//2,L+delta-delta//2),'L-d,L':(L-delta,L)}.items():
        for order in ((s,l),(l,s)):
            total=sum(order[i%2] for i in range(n))
            for start in range(card['start_interval'][0],card['start_interval'][1]+1,8):
                if start+total>len(rec)+50: break
                pos=start;score=0.0
                for i,ch in enumerate(sync):
                    seg=rec[pos:pos+order[i%2]];pos+=order[i%2]
                    en=sum(v*v for v in seg) or 1
                    score+=sum(power(seg,f) for f in book[ch])/en
                cands.append((score,delta,mode,order,start))
cands.sort(reverse=True)
def decode(order,start):
    pos=start;out='';q=0.0
    for i in range(n):
        seg=rec[pos:pos+order[i%2]];pos+=order[i%2]
        P={f:power(seg,f) for f in F};en=sum(v*v for v in seg) or 1
        best=max(A,key=lambda c:P[book[c][0]]+P[book[c][1]]-abs(P[book[c][0]]-P[book[c][1]])*0.25)
        out+=best;q+=(P[book[best][0]]+P[book[best][1]])/en
    return out,q
def crcok(out):
    m=out[len(sync):-7];v=0
    for c in out[-7:]: v=v*32+A.index(c)
    return out.startswith(sync) and v==zlib.crc32(m.encode())
res=None;tried=set()
for score,delta,mode,order,start in cands[:60]:
    for st in range(start-6,start+7,3):
        if st<0 or (order,st) in tried: continue
        tried.add((order,st));out,q=decode(order,st)
        if crcok(out): res=(delta,mode,order,st,out);break
    if res: break
if not res:
    for c in cands[:6]: print(c,decode(c[3],c[4])[0])
    raise SystemExit('no CRC match')
print('timing',res[:4]);msg2=res[4][len(sync):-7]
a2=msg2+'|'+','.join('%d/%d'%book[c] for c in A);print(a2)
open('ans/18.txt','w').write(a1+'\n'+a2)
