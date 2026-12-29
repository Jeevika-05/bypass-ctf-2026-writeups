# Clean per-line renders of the concatenated spectrogram: binary, upper and lower bands, 4 chunks each
import numpy as np
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
from scipy.ndimage import uniform_filter
S=np.load('work/S_concat.npy')   # rows = freq bins 2000..8600 (513 bins/ 24000 => 46.9 Hz) ; cols = time
f=np.linspace(2000,8600,S.shape[0])
Sm=uniform_filter(S,size=(3,9))
B=(Sm>np.percentile(Sm,70)).astype(float)
for name,(lo,hi) in {'upper':(5500,8600),'lower':(2200,5300)}.items():
    m=(f>=lo)&(f<=hi); I=B[m]
    W=I.shape[1]; n=3; c=W//n
    fig,ax=plt.subplots(n,1,figsize=(18,3.6*n))
    for k in range(n):
        ax[k].imshow(I[:,k*c:(k+1)*c],aspect='auto',origin='lower',cmap='gray_r')
    plt.tight_layout(); plt.savefig(f'work/line_{name}.png',dpi=60); plt.close()
print(S.shape)
