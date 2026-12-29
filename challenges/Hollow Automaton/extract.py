"""split Hollow_Automaton.cvm (magic CVM3, then tag[4] u32be-length data) into work/<tag>.bin"""
import os
d=open('Hollow_Automaton.cvm','rb').read();assert d[:4]==b'CVM3';i=4;os.makedirs('work',exist_ok=True)
while i<len(d):
    t=d[i:i+4].decode();n=int.from_bytes(d[i+4:i+8],'big');b=d[i+8:i+8+n];i+=8+n
    f='work/%s.bin'%t
    if os.path.exists(f):print(t,n,'same' if open(f,'rb').read()==b else 'DIFFERS')
    else:open(f,'wb').write(b);print(t,n,'written')
