import pickle
S=pickle.load(open('work/samples.pkl','rb'))
m0=[s for s in S if s[0]==0]; m1=[s for s in S if s[0]==1]
bit=lambda x,i:(x>>i)&1
mapping={}
tot=0
for j in range(8):
    best=[]
    for i in range(8):
        a=sum(bit(s[1],i)==bit(s[2],j) for s in m0)
        best.append((max(a,80-a),i,0 if a>=40 else 1))
    best.sort(reverse=True)
    print('bus bit',j,best[:3])
    mapping[j]=best[0]
    tot+=80-best[0][0]
print('mismatches',tot)
print([hex(s[2]) for s in m1])
pickle.dump(mapping,open('work/map.pkl','wb'))
