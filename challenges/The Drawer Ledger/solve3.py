import numpy as np
Xd=np.load('Xd.npy')
q2b=lambda q:int(q[0])*64+int(q[1])*16+int(q[2])*4+int(q[3])
ri=[q2b(Xd[i,8:12]) for i in range(16,208)]
ci=[q2b(Xd[8:12,j]) for j in range(16,208)]
print(len(set(ri)),len(set(ci)),min(ri),max(ri),min(ci),max(ci))
inner=Xd[16:,16:]
out=np.zeros_like(inner)
for a,i in enumerate(ri):
    for b,j in enumerate(ci): out[i,j]=inner[a,b]
for name,seq in {'row':out.flatten(),'col':out.T.flatten()}.items():
    bs=bytes(q2b(seq[k:k+4]) for k in range(0,len(seq),4))
    print(name,bs[:48])
    open(f'inner_{name}.bin','wb').write(bs)
