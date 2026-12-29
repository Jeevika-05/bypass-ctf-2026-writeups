import hashlib, itertools
def solve(d):
    W=d['width']; A=d['alphabet']; rows=d['rows']
    for mx,rev_odd,rowmajor in itertools.product((17,0),(True,False),(True,)):
        grid={}
        for y,px,m in rows:
            mask=m^mx; r=[v^mask for v in px]
            if rev_odd and y%2==1: r=r[::-1]
            grid[y]=r
        flat=[v for y in sorted(grid) for v in grid[y]]
        try: msg=''.join(A[flat[i]] for i in d['indices'])
        except IndexError: continue
        if hashlib.sha256(msg.encode()).hexdigest()==d['answer_sha256']: print(mx,rev_odd); return msg
    raise Exception('none')
