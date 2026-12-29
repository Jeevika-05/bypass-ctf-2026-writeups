import itertools,json
P=65539
d=json.load(open('work/Ferrite_Cathedral.json'))
inv=lambda a:pow(a%P,-1,P)
def interp(pts):
    n=len(pts); res=[0]*n
    for i,(xi,yi) in enumerate(pts):
        num=[1]; den=1
        for j,(xj,_) in enumerate(pts):
            if i!=j:
                num=[((num[k-1] if k else 0) - xj*(num[k] if k<len(num) else 0))%P for k in range(len(num)+1)]
                den=den*(xi-xj)%P
        s=yi*inv(den)%P
        for k in range(n): res[k]=(res[k]+s*num[k])%P
    return res
ev=lambda c,x:sum(v*pow(x,k,P) for k,v in enumerate(c))%P
LINE={0:(59581,15348,6219,27104),1:(5853,17007,54048,16358)}
for s,(m,c,a,b) in LINE.items():
    rows=d['streams'][s]['calibration']
    print('stream',s,'line ok',[i for i,r in enumerate(rows) if (m*r[3]+c-r[2])%P==0],'tag ok',[i for i,r in enumerate(rows) if (a*r[0]+b-r[1])%P==0])
    for xname,col in (('x',0),('tag',1)):
      for yname,yc in (('y',2),('export',3)):
        best=(0,None)
        for sub in itertools.combinations(range(13),10):
            C=interp([(rows[i][col],rows[i][yc]) for i in sub])
            ok=[i for i,r in enumerate(rows) if ev(C,r[col])==r[yc]]
            if len(ok)>best[0]: best=(len(ok),ok,C)
        print(' ',xname,yname,best[0],best[1] if best[0]>10 else '')
        if best[0]>10: print('   coeffs',best[2])
