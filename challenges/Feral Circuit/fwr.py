import struct, json
def parse(pt):
    assert pt[:4]==b'FWR3'; p=4; out=[]
    while p<len(pt):
        kind=pt[p:p+4]; n=struct.unpack('>I',pt[p+4:p+8])[0]; body=pt[p+8:p+8+n]; p+=8+n
        out.append((kind, body.decode() if kind==b'SPEC' else json.loads(body)))
    return out
