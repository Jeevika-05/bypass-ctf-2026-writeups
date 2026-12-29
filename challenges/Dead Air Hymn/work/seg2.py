import wave, numpy as np, pickle
w = wave.open('Dead_Air_Hymn.wav')
x = np.frombuffer(w.readframes(w.getnframes()), '<i2').reshape(-1,2).astype(float)
N=len(x); n=np.arange(N)
tmpl=np.round(1500*np.sin(2*np.pi*711*np.arange(600)/8000))
# exact separator extents (the separator is a clean 711 Hz sine that starts at phase 0)
seps=[]
i=0
while i<N-100:
    if np.abs(x[i:i+100,0]-tmpl[:100]).max()<=2:
        L=100
        while i+L<N and L<600 and abs(x[i+L,0]-tmpl[L])<=2: L+=1
        seps.append((i,L)); i+=L
    else: i+=1
print('separators',seps)
blocks=[(a+L,b) for (a,L),(b,_) in zip(seps,seps[1:])]
for a,b in blocks: print(a,b,b-a,(b-a)/120)
pickle.dump((seps,blocks),open('blocks.pkl','wb'))
