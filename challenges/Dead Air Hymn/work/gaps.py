import wave, numpy as np
w = wave.open('Dead_Air_Hymn.wav')
x = np.frombuffer(w.readframes(w.getnframes()), '<i2').reshape(-1,2).astype(int)
for c in range(2):
    q=np.abs(x[:,c])<=1600
    edges=np.flatnonzero(np.diff(np.r_[0,q,0]))
    runs=[(int(a),int(b-a)) for a,b in zip(edges[::2],edges[1::2]) if b-a>=100]
    print(c,len(runs),runs)
    for a,L in runs[:3]:
        s=x[a:a+L,c]; f=np.abs(np.fft.rfft(s,8000)); print(a,L,np.argmax(f),s.max(),s.min(),s[:24].tolist())
