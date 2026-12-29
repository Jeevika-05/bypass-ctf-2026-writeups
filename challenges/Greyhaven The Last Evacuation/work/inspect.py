import struct, glob, zipfile, sys, zlib
base = sys.argv[1] + '/'
d = open(base+'Evidence_07_Relay_Telemetry/relay_link.pcap','rb').read()
print('pcap magic', d[:4].hex())
o=24; n=0
while o < len(d):
    s,u,l,ol = struct.unpack('<IIII', d[o:o+16]); p=d[o+16:o+16+l]; o+=16+l
    if n<4: print(s, p[26:30].hex(), p[42:])
    n+=1
print('packets', n)
def chunks(f):
    b=open(f,'rb').read(); o=8
    while o<len(b):
        l=struct.unpack('>I',b[o:o+4])[0]; yield b[o+4:o+8], b[o+8:o+8+l]; o+=12+l
for f in sorted(glob.glob(base+'Evidence_06_Scanner_Imaging/scans/*.png'))[:3]:
    print(f[-19:], [(t, v if t!=b'IDAT' else len(v)) for t,v in chunks(f)])
img=open(base+'Evidence_08_Field_Recorder/field_recorder.img','rb').read()
bps,spc,res,nf,root,tot,med,spf=struct.unpack('<HBHBHHBH',img[11:24]); print('bpb',bps,spc,res,nf,root,tot,spf,img[36:62])
r=(res+nf*spf)*bps; cnt=0
for i in range(root):
    e=img[r+32*i:r+32*i+32]
    if e[0]==0: break
    cnt+=1
    if cnt<8: print(e[:11], hex(e[11]), struct.unpack('<HHHI',e[22:32]))
print('root entries', cnt)
z=zipfile.ZipFile(base+'Evidence_12_Sealed_Records/sealed_registers.zip')
il=z.infolist(); print(len(il), [i.filename for i in il[:3]], il[0].flag_bits, z.comment)
print(z.read(il[0]))
print('---- fat record 0')
data=(res+nf*spf)*bps + ((root*32+bps-1)//bps)*bps
e=img[r:r+32]; cl,size=struct.unpack('<HI',e[26:32]); print(cl,size,img[data+(cl-2)*spc*bps:][:size])
import json, collections
ev=[json.loads(l) for l in open(base+'Evidence_03_Workstation_Journal/workstation_events.jsonl')]
print(collections.Counter(x['event_type'] for x in ev), set(tuple(x) for x in ev))
