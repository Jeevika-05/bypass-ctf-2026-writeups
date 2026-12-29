import json,random,hashlib
e=json.load(open('page20.json'))['evidence'][0]['json'];cons=e['constraints']
nodes=sorted({x for a,b,_ in cons for x in (a,b)});print(len(nodes),len(cons))
random.seed(3);sols=set()
for _ in range(20000):
    random.shuffle(cons);pos={nodes[0]:0};ch=True
    while ch:
        ch=False
        for a,b,d in cons:
            if a in pos and b not in pos: pos[b]=pos[a]+d;ch=True
            elif b in pos and a not in pos: pos[a]=pos[b]-d;ch=True
    if len(pos)<len(nodes): continue
    viol=sum(pos[b]-pos[a]!=d for a,b,d in cons)
    if len(set(c[:2] and tuple(c) for c in cons))-0 and viol<=8:
        m=min(pos.values());p=tuple(sorted((v-m,k) for k,v in pos.items()))
        sols.add((viol,p))
print(len(sols))
for viol,p in sols:
    for rev in (False,True):
        order=[k for _,k in p];order=order[::-1] if rev else order
        ans=','.join(order);print(viol,rev,hashlib.sha256(ans.encode()).hexdigest()==e['answer_sha256'],ans)
        if hashlib.sha256(ans.encode()).hexdigest()==e['answer_sha256']: open('ans/20.txt','w').write(ans)
