import json,re
s=open('work/Emergency_Interlock.vcd').read()
ctl=json.loads(open('work/CONTROL4.txt').read())
mods={m['module']:m for m in ctl['modules']}
body=s[s.index('$enddefinitions'):]
body=re.sub(r'\$comment .*?\$end','',body,flags=re.S).split()[2:]
st={'!':'0','"':'0','#':'0','$':'0','%':'0000','&':'0'}
samples=[];prev='0';t=None
def flush():
    global prev
    c=st['!']
    if c!=prev and c in '01' and prev in '01':
        edge='rising' if c=='1' else 'falling'
        samples.append((t,edge,dict(st)))
    prev=c
i=0
while i<len(body):
    x=body[i]
    if x[0]=='#':
        if t is not None: flush()
        t=int(x[1:])
    elif x[0]=='b': st[body[i+1]]=x[1:];i+=1
    elif x[0]!='$': st[x[1:]]=x[0]
    i+=1
flush()
words=[]; cur=None; odd=set()
for t,e,v in samples:
    if any(c not in '01' for k in v for c in v[k]):
        odd.add((e,tuple(k for k in v if set(v[k])-set('01'))))
    try: m=int(v['%'],2)
    except ValueError: continue
    if m not in mods or mods[m]['sampling_edge']!=e: continue
    if v['#']=='1':
        cur={'m':m,'cal':v['$'],'start':v['&'],'lv':[],'t':t};words.append(cur)
    elif v['"']=='1' and cur and cur['m']==m:
        cur['lv'].append(v['&'])
print('samples',len(samples),'words',len(words),'odd',odd)
from collections import Counter
print(Counter((w['m'],w['cal'],len(w['lv'])) for w in words))
print(Counter(c for w in words for c in w['lv']+[w['start']]))
token=''
for m in sorted(mods):
    W=[w for w in words if w['m']==m]
    tr=[w for w in W if w['cal']=='1']; data=[w for w in W if w['cal']=='0']
    def bits(w):  # toggle flags
        a=[w['start']]+w['lv']
        return [None if a[k] not in '01' or a[k+1] not in '01' else int(a[k]!=a[k+1]) for k in range(len(w['lv']))]
    opts=[]
    for lsb in (True,False):
        for tog in (0,1):
            ok=len(tr)>0
            for w,b in zip(tr,mods[m]['training_bytes']):
                exp=[(b>>(k if lsb else 7-k))&1 for k in range(8)]
                exp.append(sum(exp)&1)
                for tv,eb in zip(bits(w),exp):
                    if tv is not None and tv!=int(eb==tog): ok=False
            if ok: opts.append((lsb,tog))
    print(m,'train',len(tr),'data',len(data),'opts',opts)
    lsb,tog=opts[0]
    for w in data:
        lb=[None if x is None else (tog if x else 1-tog) for x in bits(w)]
        lb+= [None]*(9-len(lb))
        miss=[k for k,x in enumerate(lb) if x is None]
        if len(miss)==1: lb[miss[0]]=sum(x for x in lb if x is not None)&1
        elif miss: print('  unresolved',m,miss)
        if sum(x or 0 for x in lb)&1: print('  parity fail',m,w['t'])
        token+='%02x'%sum((lb[k] or 0)<<(k if lsb else 7-k) for k in range(8))
print(len(token),token)
open('work/token.txt','w').write(token)
