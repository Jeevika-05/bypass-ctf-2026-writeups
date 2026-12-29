import struct, zlib, hashlib
from collections import defaultdict
def solve(files):
    card=files['directory-card.json']; blocks=defaultdict(dict)
    for name,raw in files.items():
        if not name.endswith('.bin'): continue
        for rev in 'AB':
            if rev=='A': tag,o,ln,crc=struct.unpack('<BBHI',raw[:8])
            else: crc,o,tag,ln=struct.unpack('>IBBH',raw[:8])
            body=raw[8:]
            if ln!=len(body) or ln%2: continue
            k=(tag^(o*29))&255; body=bytes(b^k for b in body)
            out=bytearray(); ok=True
            for i in range(0,len(body),2):
                cnt,val=(body[i],body[i+1]) if rev=='A' else (body[i+1],body[i])
                if not cnt: ok=False; break
                out+=bytes([val])*cnt
            if not ok: continue
            prev=0; pt=bytearray()
            for b in out: prev^=b; pt.append(prev)
            if zlib.crc32(pt)==crc: blocks[(tag,o&7)][bytes(pt)]=(crc,name,rev)
    n=card['blocks']; sols=[]
    print(' valid candidates',sum(map(len,blocks.values())))
    seen_dead=set()
    def dfs(i,tag,acc,used):
        if i==n:
            full=b''.join(acc)
            if zlib.crc32(acc[-1])==card['terminal_crc32'] and hashlib.sha256(full).hexdigest()==card['archive_sha256']: sols.append(full)
            return
        for pt,(crc,name,rev) in blocks.get((tag,i%8),{}).items():
            if name in used: continue
            dfs(i+1,crc&255,acc+[pt],used|{name})
            if sols: return
    dfs(0,0,[],frozenset())
    assert sols
    print(' ',sols[0][:120],len(sols[0]))
    return sols[0].decode()
