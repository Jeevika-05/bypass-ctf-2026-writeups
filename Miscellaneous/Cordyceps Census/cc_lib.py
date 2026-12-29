import csv, json, base64, hashlib, zlib, sys, collections
CSV = "work/Cordyceps_Census.csv"
def load():
    rows = list(csv.DictReader(open(CSV, newline='')))
    return rows
def sudoku(rows):
    g = [[int(c) for c in r['value']] for r in rows if r['type']=='grid']
    def ok(g,r,c,v):
        if any(g[r][i]==v for i in range(9)) or any(g[i][c]==v for i in range(9)): return False
        br,bc=3*(r//3),3*(c//3)
        return not any(g[br+i][bc+j]==v for i in range(3) for j in range(3))
    def solve():
        for r in range(9):
            for c in range(9):
                if g[r][c]==0:
                    for v in range(1,10):
                        if ok(g,r,c,v):
                            g[r][c]=v
                            if solve(): return True
                            g[r][c]=0
                    return False
        return True
    assert solve()
    return g
def initial(rows):
    g = sudoku(rows)
    out=''
    for r in sorted((r for r in rows if r['type']=='glyph'), key=lambda r:int(r['index'])):
        rr,cc,s = json.loads(r['value'])
        out += s[g[rr][cc]-1]
    return out
def archives(rows):
    d = collections.defaultdict(dict)
    for r in rows:
        if r['type']=='archive':
            s,p,t = map(int, r['index'].split(':'))
            d[s][p]=r['value']
    res={}
    for s,parts in d.items():
        res[s]=b''.join(base64.b64decode(parts[i]) for i in range(len(parts)))
    return res
def decrypt(seq, prev, blob, domain=b'CC'):
    key = hashlib.shake_256(domain + seq.to_bytes(4,'big') + prev.encode()).digest(len(blob))
    x = bytes(a^b for a,b in zip(blob,key))
    return zlib.decompress(x)
if __name__=='__main__':
    rows=load()
    print(repr(initial(rows)))
