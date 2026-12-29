import struct, json, sys, os

path = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'Nocturne_Relay.wav')
data = open(path, 'rb').read()
assert data[:4] == b'RIFF'
assert data[8:12] == b'WAVE'
pos = 12
chunks = {}
while pos < len(data):
    cid = data[pos:pos+4]
    if len(cid) < 4:
        break
    csize = struct.unpack('<I', data[pos+4:pos+8])[0]
    cdata = data[pos+8:pos+8+csize]
    chunks.setdefault(cid, []).append(cdata)
    pos += 8 + csize + (csize % 2)

if __name__ == '__main__':
    for cid, lst in chunks.items():
        print(cid, [len(x) for x in lst])
