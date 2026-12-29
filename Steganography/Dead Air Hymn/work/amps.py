import pickle, numpy as np
out=pickle.load(open('syms.pkl','rb'))
for bi,nsym in ((0,16),(1,20)):
    for k,(L,ks,ms) in enumerate(out[bi][:nsym]):
        print(bi,k,L,ks,[np.sqrt(ms[c][4]*4/L).astype(int).tolist() for c in range(2)])
