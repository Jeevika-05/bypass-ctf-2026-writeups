import pickle, struct
S=pickle.load(open('work/samples.pkl','rb'))
a=b''.join(s[3].to_bytes(32,'big') for s in S if s[0]==2)[:1575824]
open('work/archive.bin','wb').write(a)
print(len(a))
recs=[];p=0
while p<len(a):
    n=struct.unpack('>I',a[p:p+4])[0];recs.append(a[p+4:p+4+n]);p+=4+n
print(len(recs),p,[len(r) for r in recs][:10])
pickle.dump(recs,open('work/recs.pkl','wb'))
