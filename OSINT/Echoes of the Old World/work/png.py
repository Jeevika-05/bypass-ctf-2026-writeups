import sys,struct,zlib
d=open(sys.argv[1],'rb').read()
i=8
while i<len(d):
    n=struct.unpack('>I',d[i:i+4])[0];t=d[i+4:i+8]
    print(t,n,d[i+8:i+8+min(n,100)] if t not in (b'IDAT',) else '')
    i+=12+n
    if t==b'IEND':break
print('trailing bytes',len(d)-i,d[i:i+100])
