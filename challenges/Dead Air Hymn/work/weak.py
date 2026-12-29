import pickle, numpy as np
out=pickle.load(open('syms.pkl','rb'))
K=['123A','456B','789C','*0#D']
weak=[]; strong=[]
for bi,res in enumerate(out):
    s=['','']; t=['','']
    for L,ks,ms in res:
        for c in range(2):
            a=np.sqrt(ms[c][4]*4/L); idx=[]; st=[]
            for g in (a[:4],a[4:]):
                o=np.argsort(g); st.append(o[-1]); idx.append(o[-2] if g[o[-2]]>900 else o[-1])
            t[c]+=K[idx[0]][idx[1]]; s[c]+=K[st[0]][st[1]]
    weak.append(t); strong.append(s)
    print(bi,len(t[0]),'diff',sum(a!=b for a,b in zip(*t))); print(' 0',t[0]); print(' 1',t[1])
pickle.dump((weak,strong),open('keys.pkl','wb'))
