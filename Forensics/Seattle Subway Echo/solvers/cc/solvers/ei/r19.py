import sys,os,io,wave,base64,zlib; sys.path.insert(0,os.path.join(os.path.dirname(__file__),'..'))
from lib import *
d,e=load(19); card=e['terminal-card.json']
def wav(name):
    w=wave.open(io.BytesIO(base64.b64decode(e[name]['base64']))); assert w.getnchannels()==1 and w.getsampwidth()==2
    open(os.path.join(ROOT,'work','n19_'+name),'wb').write(base64.b64decode(e[name]['base64']))
    return w.getframerate(),np.frombuffer(w.readframes(w.getnframes()),'<i2').astype(float)
fs,tr=wav('training.wav'); _,rec=wav('recording.wav')
syms=card['training_symbols']; nom=np.array(card['nominal_frequency_candidates']); L=len(tr)//len(syms)
s=L/card['nominal_training_samples']; F=nom/s
print('rate',fs,'train',len(tr),'symbol',L,'clock',s,'rec',len(rec))
def power(x):
    t=np.arange(len(x))/fs; w=np.hanning(len(x))
    return np.abs(np.exp(-2j*np.pi*np.outer(F,t))@(x*w))**2
book={}
for k,c in enumerate(syms):
    P=power(tr[k*L:(k+1)*L]); o=np.argsort(P)[::-1]
    book[c]=tuple(sorted(int(v) for v in o[:2])); print(c,[int(nom[v]) for v in book[c]],'margin %.1f'%(P[o[1]]/P[o[2]]))
assert len(set(book.values()))==32
inv={v:k for k,v in book.items()}
N=len(card['sync'])+card['payload_symbols']+7
def layout(start,a,b):
    p=start
    for k in range(N):
        n=a if k%2==0 else b
        yield p,n; p+=n
def score(start,a,b,full=False):
    tot=0;out=''
    for k,(p,n) in enumerate(layout(start,a,b)):
        if p+n>len(rec): return -1,''
        x=rec[p:p+n]; P=power(x); o=np.argsort(P)[::-1]; pair=tuple(sorted(int(v) for v in o[:2]))
        tot+=(P[o[0]]+P[o[1]])/(((x*np.hanning(n))**2).sum()*n+1e-9); out+=inv.get(pair,'?')
        if not full and k==len(card['sync'])-1 and out!=card['sync']: return -1,out
    return tot,out
best=[]
for dl in card['actual_duration_delta_candidates']:
    for short,long in ((L,L+dl),(L-dl,L),(L-dl//2,L-dl//2+dl)):
        for a,b in ((short,long),(long,short)):
            for start in range(card['start_interval'][0],card['start_interval'][1]+1,8):
                sc,out=score(start,a,b)
                if sc>0: best.append((sc,start,a,b,dl))
best.sort(reverse=True); print(len(best),best[:5])
A=card['alphabet']; sols={}
for sc,start,a,b,dl in best[:60]:
    for st in range(max(0,start-8),start+9):
        sc2,out=score(st,a,b)
        if sc2<0 or '?' in out: continue
        msg=out[6:70]; crc=0
        for c in out[70:]: crc=crc*32+A.index(c)
        if crc==zlib.crc32(msg.encode()): sols[msg]=(st,a,b)
print(sols)
assert len(sols)==1
msg=next(iter(sols))
save(19,msg+'|'+','.join('%d/%d'%(nom[book[c][0]],nom[book[c][1]]) for c in A))
