exec(open('t.py').read().split('for st in')[0].replace("print(","(lambda *a:None)("))
n=np.arange(75)
for st in pk[:10]+[783,890]:
    best=[]
    for off in range(-6,7):
        if st+off<0: continue
        x=p[st+off:st+off+75]
        for s in range(-16,17):
            ph=2*np.pi*(0.14*n+s*n*n/20000)
            res,c=fit(x,ph); best.append((res,off,s,c))
    res,off,s,c=min(best,key=lambda t:t[0])
    print(st,st+off,s,round(res),np.round(c))
