"""python chain.py : unlock as far as answers allow; record NN part k -> work/rec/NN/k/ ; answers/NN.txt = one line per part"""
import os,json,sys,glob
from stage0 import initial,cts,unlock
def tlvs(m):
    i=4
    while i<len(m):
        n=int.from_bytes(m[i+4:i+8],'big');yield m[i:i+4].decode(),m[i+8:i+8+n];i+=8+n
def main(show=True):
    f=initial();disp=f[3:3+f[2]].decode();C=cts();ans=[disp]
    for s in range(1,len(C)+1):
        m=None
        for how,prev in (('prev',ans[-1]),('cum','\n'.join(ans[1:])),('cum+disp','\n'.join(ans))):
            try:m=unlock(C[s-1],s,prev);break
            except Exception as e:pass
        if m is None:print('record',s,'FAILED -> answer',s-1,'is wrong');return
        d='work/rec/%02d'%s;os.makedirs(d,exist_ok=True);open(d+'/raw.bin','wb').write(m)
        if m[:4]!=b'CVM4':print('record',s,'NON-CVM4:',how,m[:300]);return
        k=0;out=[]
        for t,b in tlvs(m):
            if t=='SPEC':k+=1
            p=d+'/%d'%k;os.makedirs(p,exist_ok=True);open(p+'/'+t,'wb').write(b)
            if t=='SPEC':out.append('=== part %d\n'%k+b.decode())
            elif t=='DATA':
                for x in json.loads(b):
                    q=p+'/'+os.path.basename(x['name'])
                    for key in x:
                        if key=='name':continue
                        v=x[key]
                        if key=='base64':
                            import base64;open(q,'wb').write(base64.b64decode(v));out.append('--- %s [base64] %d bytes'%(x['name'],os.path.getsize(q)));continue
                        with open(q,'w',encoding='utf-8',newline='') as fh:
                            fh.write(v) if isinstance(v,str) else json.dump(v,fh)
                        out.append('--- %s [%s] %d bytes: %s'%(x['name'],key,os.path.getsize(q),open(q,encoding='utf-8').read()[:160]))
            else:out.append('??? '+t+' %d'%len(b))
        a='answers/%02d.txt'%s
        have=open(a,encoding='utf-8',newline='').read().rstrip('\r\n') if os.path.exists(a) else ''
        if not have or have.count('\n')+1<k:
            print('OPEN record',s,'key mode',how,'parts',k);L='\n'.join(out).split('\n');fl=[l for l in L if l.startswith('--- ')];drop=set(fl[8:]);print('\n'.join(l for l in L if l not in drop));print('(%d more files)'%len(drop) if drop else '');return
        ans.append(have)
main()
