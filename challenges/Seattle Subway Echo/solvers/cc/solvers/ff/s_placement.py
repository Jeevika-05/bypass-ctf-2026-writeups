import subprocess, os
def solve(d):
    n=len(d['sites'])
    for i in range(n):
        for j in range(n):
            assert d['distance'][i][j]==abs(d['sites'][i][0]-d['sites'][j][0])+abs(d['sites'][i][1]-d['sites'][j][1])
    pl=d['placement']
    inp=[str(n)]
    inp+=[' '.join('1' if pl[i][j] is None else '0' for j in range(n)) for i in range(n)]
    inp+=[' '.join(str(pl[i][j] or 0) for j in range(n)) for i in range(n)]
    inp+=[' '.join(map(str,r)) for r in d['interaction']]
    inp+=[' '.join(map(str,r)) for r in d['distance']]
    out=subprocess.run([os.path.join(os.environ['TMPDIR'],'qap')],input='\n'.join(inp),capture_output=True,text=True).stdout.split('\n')
    c,cnt=map(int,out[0].split()); assert cnt==1,cnt
    return ','.join(out[1].split())+'|'+str(c)
