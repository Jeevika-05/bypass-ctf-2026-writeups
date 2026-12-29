import struct
d = open('Dead_Air_Hymn.wav','rb').read()
i = 12
while i + 8 <= len(d):
    cid, n = d[i:i+4].decode(), struct.unpack('<I', d[i+4:i+8])[0]
    open(cid.strip()+'.bin','wb').write(d[i+8:i+8+n])
    i += 8 + n + (n & 1)
