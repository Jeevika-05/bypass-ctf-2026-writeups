import pickle, json, struct, zlib, hashlib, sys
from collections import defaultdict
from scapy.all import rdpcap, IP, UDP
pk = rdpcap('WLF_Courier_Intercept.pcap')
o = pickle.load(open('reasm.pkl','rb'))
ctrl = json.loads(o[('192.0.2.1',351)][16:])
S = {s['id']:s for s in ctrl['streams']}
# masks
masks={}
for sid,s in S.items():
    ms={bytes(a^b for a,b in zip(bytes.fromhex(x),bytes.fromhex(y))).hex() for x,y in s['calibration']}
    print(sid, ms)
    masks[sid]=bytes.fromhex(sorted(ms)[0])
# collect frames
frames=[]
for p in pk:
    if p.haslayer(UDP) and not (p[IP].frag or p[IP].flags.MF):
        frames.append(bytes(p[UDP].payload))
for k,b in o.items():
    if b[8:12]==b'WLC4': frames.append(b[8:])
print(len(frames))
good=defaultdict(lambda: defaultdict(list)); stats=defaultdict(int)
for f in frames:
    if len(f)!=14 or f[:4]!=b'WLC4': stats['badfmt']+=1; continue
    if zlib.crc32(f[:10])!=struct.unpack('>I',f[10:])[0]: stats['badcrc']+=1; continue
    sid=f[4]; seq=struct.unpack('>H',f[5:7])[0]; ep=f[7]; d=f[8:10]
    s=S[sid]
    if ep!=s['epoch']: stats['stale']+=1; continue
    idx=(seq-s['start_sequence'])%65536
    good[sid][idx].append(d)
print(dict(stats))
res=b''
for sid in sorted(S):
    g=good[sid]; print(sid, sorted(g), {i:len(set(v)) for i,v in g.items() if len(set(v))>1})
    buf=bytearray(S[sid]['bytes'])
    m=masks[sid]
    for i,v in g.items():
        if 2*i+2>len(buf): continue
        for j,b in enumerate(v[0]): buf[2*i+j]=b^m[(2*i+j)%4]
    h=hashlib.sha256(bytes(buf)).hexdigest()
    print(sid, bytes(buf).hex(), h==S[sid]['sha256'])
    res+=bytes(buf)
print(res.hex())
print(res)
