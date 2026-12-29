from fractions import Fraction
import zlib
def solve(d):
    A=d['alphabet']; w=d['weights']; W=sum(w); cum=[0]
    for x in w: cum.append(cum[-1]+x)
    x=Fraction(int(d['tag_hex'],16),2**d['denominator_power']); out=[]
    for _ in range(d['length']):
        v=x*W; k=int(v)  # floor
        s=max(i for i in range(len(w)) if cum[i]<=k)
        out.append(A[s]); x=(v-cum[s])/w[s]
    msg=''.join(out); print(msg, zlib.crc32(msg.encode())==d['crc32'])
    return msg
