"""Extract the Survey tEXt chunk and the pixel data."""
import sys, json
import struct
d = open(sys.argv[1], 'rb').read()
n = struct.unpack('>I', d[33:37])[0]
s = d[41:41+n].split(b'\0', 1)[1].decode()
j = json.loads(s)
json.dump(j, open('survey.json', 'w'), indent=1)
def show(o, ind=0):
    if isinstance(o, dict):
        for k, v in o.items():
            r = json.dumps(v)
            if len(r) < 600: print(' '*ind + k + ': ' + r)
            else:
                print(' '*ind + k + ': (%s len %d)' % (type(v).__name__, len(v)))
                if isinstance(v, dict): show(v, ind+2)
                elif isinstance(v, list):
                    for x in v[:3]: print(' '*(ind+2) + json.dumps(x)[:900])
                else: print(' '*(ind+2) + r[:600])
    else: print(json.dumps(o)[:600])
show(j)
