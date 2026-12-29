import wave, numpy as np
w = wave.open('Dead_Air_Hymn.wav')
x = np.frombuffer(w.readframes(w.getnframes()), '<i2').reshape(-1,2).astype(float)
R=[697,770,852,941]; C=[1209,1336,1477,1633]; K=['123A','456B','789C','*0#D']
def dec(seg):
    n=np.arange(len(seg))
    E=lambda f: abs(np.dot(seg,np.exp(-2j*np.pi*f*n/8000)))/len(seg)*2
    r=[E(f) for f in R]; c=[E(f) for f in C]
    i=int(np.argmax(r)); j=int(np.argmax(c))
    return K[i][j], r[i], c[j], sorted(r)[-2], sorted(c)[-2]
for ch in (0,1):
    print('channel',ch)
    for s in range(0,9600,120):
        k,a,b,a2,b2=dec(x[s:s+240,ch])
        print(s,k,int(a),int(b),int(a2),int(b2))
