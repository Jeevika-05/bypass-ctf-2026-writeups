import json,sys
d=json.load(open('page04.json'))['evidence'][0]['json'];W,H=d['width'],d['height']
# cells are (x,y): x column, y row
holes={tuple(h) for h in d['holes']}
anch={tuple(v):k for k,v in d['anchors'].items()}
def norm(cs):
    mx=min(c[0] for c in cs);my=min(c[1] for c in cs)
    return tuple(sorted((c[0]-mx,c[1]-my) for c in cs))
def orients(cs):
    out=set();cur=[tuple(c) for c in cs]
    for _ in range(2):
        for _ in range(4):
            cur=[(y,-x) for x,y in cur];out.add(norm(cur))
        cur=[(-x,y) for x,y in cur]
    return sorted(out)
names=sorted(d['pieces']);O={k:orients(d['pieces'][k]) for k in names}
board={(x,y) for x in range(W) for y in range(H)}-holes
print(len(board),sum(len(d['pieces'][k]) for k in names))
sols=[];used={};cover={}
order=sorted(board,key=lambda c:(c[1],c[0]))
def rec():
    if len(sols)>1: return
    cell=next((c for c in order if c not in cover),None)
    if cell is None: sols.append(dict(used));return
    for k in names:
        if k in used: continue
        for o in O[k]:
            for ax,ay in o:  # which piece cell lands on `cell`
                dx,dy=cell[0]-ax,cell[1]-ay
                cs=[(x+dx,y+dy) for x,y in o]
                if any(c not in board or c in cover for c in cs): continue
                # anchors: any anchor inside these cells must belong to k; anchor of k must be in cs
                if any(c in anch and anch[c]!=k for c in cs): continue
                if not any(tuple(d['anchors'][k])==c for c in cs): continue
                for c in cs: cover[c]=k
                used[k]=cs;rec()
                for c in cs: del cover[c]
                del used[k]
rec();print('solutions',len(sols))
s=sols[0]
ans='|'.join('%s:%s'%(k,','.join('%d.%d'%c for c in sorted(s[k],key=lambda c:(c[1],c[0])))) for k in names)
print(ans);open('ans/4.txt','w').write(ans)
