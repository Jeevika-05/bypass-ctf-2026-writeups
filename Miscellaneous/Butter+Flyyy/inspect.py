import struct
for n in ["i","am","a","good","boy"]:
    d = open(f"handout/{n}.png","rb").read()
    print("==", n, len(d))
    pos, counts = 8, {}
    while pos + 8 <= len(d):
        l = struct.unpack(">I", d[pos:pos+4])[0]
        t = d[pos+4:pos+8].decode("latin1")
        counts[t] = counts.get(t,0)+1
        if t == "IHDR": print("  IHDR", struct.unpack(">IIBBBBB", d[pos+8:pos+8+l]))
        elif t != "IDAT": print("  chunk", t, l, d[pos+8:pos+8+min(l,200)])
        pos += 12 + l
        if t == "IEND": break
    print("  chunks", counts, "trailing", len(d)-pos, d[pos:pos+100])
