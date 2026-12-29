import hashlib
def solve(d):
    for direction in (1,-1):
        src={}; ok=True
        for start,rot,frag in d['records']:
            for i in range(16):
                idx=(start+(i+direction*rot)%16)%101
                if src.setdefault(idx,frag[i])!=frag[i]: ok=False;break
            if not ok:break
        if ok:
            print('direction',direction,'covered',len(src))
            if all(i in src for i in d['indices']):
                ans=','.join(str(src[i]) for i in d['indices'])
                print(hashlib.sha256(ans.encode()).hexdigest()==d['answer_sha256']); return ans
    raise Exception('none')
