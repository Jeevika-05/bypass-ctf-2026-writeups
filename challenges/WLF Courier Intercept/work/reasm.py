import sys, json, struct
from scapy.all import rdpcap, IP
from collections import defaultdict
pk = rdpcap(sys.argv[1])
fr = defaultdict(dict)
for i,p in enumerate(pk):
    ip = p[IP]
    if ip.frag or ip.flags.MF:
        fr[(ip.src, ip.id)].setdefault(ip.frag*8, []).append(bytes(ip.payload))
out = {}
for k,d in fr.items():
    buf=b''; dups=0
    for off in sorted(d):
        if len(d[off])>1 and len(set(d[off]))>1: print("CONFLICT",k,off)
        assert off==len(buf),(k,off,len(buf))
        buf+=d[off][0]
    out[k]=buf
import pickle; pickle.dump(out,open('reasm.pkl','wb'))
print(len(out))
