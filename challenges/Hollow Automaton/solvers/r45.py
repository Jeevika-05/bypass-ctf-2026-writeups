from lib import *
import heapq
def datum():
    c=load(45,1,'relative-control.json');R=load(45,1,'beacon-ranges.json')
    def ap(T,q):
        perm,sg,s,t=T;return tuple(s*sg[i]*q[perm[i]]+t[i] for i in range(3))
    TF={'F0':((0,1,2),(1,1,1),1,(0,0,0))}
    todo=set(c['frames'][1:])
    while todo:
        for f in sorted(todo):
            P=[(ap(TF[t['a']],t['a_local']),t['b_local']) for t in c['ties'] if t['b']==f and t['a'] in TF]+[(ap(TF[t['b']],t['b_local']),t['a_local']) for t in c['ties'] if t['a']==f and t['b'] in TF]
            if P:break
        sols=[]
        for perm in itertools.permutations(range(3)):
            for sg in itertools.product((1,-1),repeat=3):
                for s in c['scales']:
                    off,n=Counter(tuple(g[i]-s*sg[i]*q[perm[i]] for i in range(3)) for g,q in P).most_common(1)[0]
                    if n>=c['genuine_per_pair']:sols.append((perm,sg,s,off))
        assert len(sols)==1,(f,sols);TF[f]=sols[0];todo.remove(f)
    badc=sorted(t['id'] for t in c['ties'] if ap(TF[t['a']],t['a_local'])!=ap(TF[t['b']],t['b_local']));print('badties',len(badc))
    S=[(s['id'],ap(TF[s['frame']],s['local']),s['squared_range']) for s in R['stations']]
    lo,hi=R['bounds'];rnd=random.Random(1);found={}
    d2=lambda b,q:sum((x-y)**2 for x,y in zip(b,q))
    for _ in range(20000):
        s=rnd.sample(S,4);q0,r0=s[0][1],s[0][2]
        A=np.array([[2*(q[i]-q0[i]) for i in range(3)] for _,q,_ in s[1:]],float)
        v=np.array([(sum(x*x for x in q)-r)-(sum(x*x for x in q0)-r0) for _,q,r in s[1:]],float)
        try:b=tuple(int(round(x)) for x in np.linalg.solve(A,v))
        except np.linalg.LinAlgError:continue
        found[b]=sum(d2(b,q)==r for _,q,r in S)
    top=sorted(found.items(),key=lambda x:-x[1])[:2];print(top)
    true=[b for b,n in top if n==R['genuine_ranges'] and all(lo<=x<=hi for x in b)];assert len(true)==1;b=true[0];other=[x for x,n in top if x!=b][0]
    badr=sorted(i for i,q,r in S if d2(b,q)!=r and d2(other,q)!=r)
    global NONTRUE
    NONTRUE=sorted(i for i,q,r in S if d2(b,q)!=r)
    return '%d,%d,%d|%s|%s'%(*b,','.join(badc),','.join(NONTRUE))
def lab():
    j=load(45,2,'labyrinth.json');G=j['rows'];lim=j['time_limit']
    st=[(r,c) for r,l in enumerate(G) for c,ch in enumerate(l) if ch=='S'][0]
    allk=sum(1<<i for i,ch in enumerate('abc') if any(ch in l for l in G));alld=sum(1<<i for i,ch in enumerate('ABC') if any(ch in l for l in G))
    q=[(0,'',st,0,0,0)];seen=set()
    while q:
        t,path,p,k,d,b=heapq.heappop(q)
        if G[p[0]][p[1]]=='X':return '%d|%s'%(t,path)
        key=(p,k,d,b,t)
        if key in seen:continue
        seen.add(key)
        for m,dr,dc in (('D',1,0),('L',0,-1),('R',0,1),('U',-1,0),('W',0,0)):
            r,c=p[0]+dr,p[1]+dc
            if m=='W':
                if t+1<=lim:heapq.heappush(q,(t+1,path+m,p,k,d,b))
                continue
            if not(0<=r<len(G) and 0<=c<len(G[r])) or G[r][c]=='#':continue
            ch=G[r][c];nt=t+(3 if ch=='~' else 1);nk,nd,nb=k,d,b
            if nt>lim:continue
            if ch in 'abc':nk|=1<<'abc'.index(ch)
            elif ch in 'ABC':
                i='ABC'.index(ch)
                if not d>>i&1:
                    if not k>>i&1:continue
                    nd|=1<<i
            elif ch in '1234':nb^=1<<(int(ch)-1)
            elif ch=='!' and b!=15:continue
            elif ch=='%' and b&10!=10:continue
            elif ch=='?' and nt%5 not in(0,1):continue
            elif ch=='X' and not(k==allk and d==alld and b==15):continue
            heapq.heappush(q,(nt,path+m,(r,c),nk,nd,nb))
if __name__=='__main__':save(45,[datum(),lab()])
