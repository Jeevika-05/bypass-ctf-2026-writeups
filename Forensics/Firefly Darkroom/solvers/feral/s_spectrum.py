import wave, io, numpy as np, zlib
def rd(b):
    w=wave.open(io.BytesIO(b)); return np.frombuffer(w.readframes(w.getnframes()),dtype=np.int16).astype(float), w.getframerate()
def solve(files):
    card=files['terminal-card.json']; tr,fs=rd(files['training.wav']); rec,_=rd(files['recording.wav'])
    sym=card['training_symbols']; alpha=card['alphabet']; cands=card['nominal_frequency_candidates']
    N=len(tr)//32; scale=N/card['nominal_training_samples']   # actual freq = nominal/scale
    print('train samples/symbol',N,'scale',scale)
    afreq=[c/scale for c in cands]
    basis={}
    def energies(seg,trim=0.1):
        k=int(len(seg)*trim); seg=seg[k:len(seg)-k]; n=len(seg)
        if n not in basis:
            t=np.arange(n)/fs; w=np.hanning(n)
            basis[n]=np.exp(-2j*np.pi*np.outer(afreq,t))*w
        return np.abs(basis[n]@seg)
    def top2(seg):
        e=energies(seg); i=np.argsort(-e)[:2]; return tuple(sorted(int(x) for x in i)), e
    book={}
    for k,s in enumerate(sym):
        pair,e=top2(tr[k*N:(k+1)*N]); book[pair]=s
    assert len(book)==32
    inv={s:p for p,s in book.items()}
    codebook=[(cands[inv[a][0]],cands[inv[a][1]]) for a in alpha]
    print(codebook)
    short=N; sync=card['sync']; npay=card['payload_symbols']; total=len(sync)+npay+7
    def decode(delta,first_long,start,count):
        pos=start; out=[]
        for k in range(count):
            dur=short+delta*((k+first_long)%2); seg=rec[pos:pos+dur]; pos+=dur
            if len(seg)<dur: out.append('?'); continue
            pair,e=top2(seg); out.append(book.get(pair,'?'))
        return ''.join(out)
    cands_=[]
    for delta in card['actual_duration_delta_candidates']:
        for first_long in (0,1):
            for start in range(0,card['start_interval'][1]+1):
                if decode(delta,first_long,start,len(sync))==sync: cands_.append((delta,first_long,start))
    print('sync candidates',len(cands_),cands_[:10])
    res=[]
    for c in cands_:
        s_=decode(*c,total); res.append((s_.count('?'),c,s_))
    res.sort(); print(res[:3])
    q,c,s_=res[0]; delta,first_long,start=c
    s=s_; msg=s[len(sync):len(sync)+npay]; crcd=s[len(sync)+npay:]
    crc=0
    for ch in crcd: crc=crc*32+alpha.index(ch)
    print(msg,crcd,crc,hex(crc),zlib.crc32(msg.encode()),hex(zlib.crc32(msg.encode())), zlib.crc32(s[len(sync):len(sync)+npay].encode())==crc)
    return msg+'|'+','.join('%d/%d'%p for p in codebook)
