import struct, json, sys
def items(p):
    assert p[:4]==b'NRC4'
    i=4; out=[]
    while i<len(p):
        n=struct.unpack('<I',p[i:i+4])[0]; out.append(json.loads(p[i+4:i+4+n])); i+=4+n
    return out
if __name__=='__main__':
    for q in items(open(sys.argv[1],'rb').read()):
        print('=====',q['record'], [ (o['name'],len(json.dumps(o))) for o in q['observations']])
        print(q['specification'])
        print(json.dumps(q['observations'])[:int(sys.argv[2]) if len(sys.argv)>2 else 700])
