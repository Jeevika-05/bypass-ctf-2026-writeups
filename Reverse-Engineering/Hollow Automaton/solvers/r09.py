from lib import *
import zlib,glob
from ortools.sat.python import cp_model
def codec():
    cal=load(9,1,'codec-calibration.json');card=load(9,1,'archive-card.json')
    tab={w['index']:Counter(w['observations']).most_common(1)[0][0] for w in cal['witnesses']};init=[tab[i] for i in range(len(tab))]
    good=defaultdict(list)
    for f in glob.glob('work/rec/09/1/*.dat'):
        d=open(f,'rb').read();crc=int.from_bytes(d[:4],'big');n=int.from_bytes(d[4:6],'big');par=d[6];s=d[7:]
        t=list(init);L=[]
        try:
            for c,i in zip(s[::2],s[1::2]):
                assert c
                for _ in range(c):
                    ch=t.pop(i);t.insert(0,ch);L.append(ch)
        except Exception:continue
        if len(L)!=n:continue
        order=sorted(range(n),key=lambda i:L[i])
        for p in range(n):
            i=p;o=bytearray()
            for _ in range(n):i=order[i];o.append(L[i])
            if zlib.crc32(o)==crc and o[2:3]==b'|':good[int(o[:2])].append((bytes(o),crc,par))
    ks=sorted(good);print('chunks',ks,[len(set(good[k])) for k in ks])
    def rec(i,prev):
        if i==len(ks):return [] if prev==card['terminal_crc32'] else None
        for o,crc,par in set(good[ks[i]]):
            if i and par!=prev&255:continue
            r=rec(i+1,crc)
            if r is not None:return [o]+r
    ch=rec(0,0);assert len(ch)==card['parts']
    s=b''.join(x[3:] for x in ch).decode()
    for cand in (s.encode(),b''.join(ch)):
        if hashlib.sha256(cand).hexdigest()==card['archive_sha256']:print('archive sha ok')
    return s
def grid():
    j=load(9,2,'projection.json');m=cp_model.CpModel();x=[m.new_int_var(0,j['max_cell'],'') for _ in range(36)]
    for r in range(6):m.add(sum(x[r*6:r*6+6])==j['row_totals'][r]);m.add(sum(x[r::6])==j['column_totals'][r])
    bad={}
    for q in j['measurements']:
        b=m.new_bool_var('');bad[q['id']]=b;e=sum(k*v for k,v in zip(q['mask'],x))
        m.add(e==q['reading']).only_enforce_if(~b);m.add(e!=q['reading']).only_enforce_if(b)
    m.add(sum(bad.values())==j['faults']);s=cp_model.CpSolver();s.parameters.num_workers=8;assert s.solve(m) in(2,4)
    return ''.join(str(s.value(v)) for v in x)+'|'+','.join(sorted(k for k,b in bad.items() if s.value(b)))
save(9,[codec(),grid()])
