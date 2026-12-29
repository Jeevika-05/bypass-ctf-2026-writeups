import hashlib, re, struct, sys

pcap = open(sys.argv[1], "rb").read()
blob = open(sys.argv[2], "rb").read()

# Walk the pcap records and take each DNS transaction ID
off, ids = 24, []
while off + 16 <= len(pcap):
    size = struct.unpack("<I", pcap[off + 8:off + 12])[0]
    frame = pcap[off + 16:off + 16 + size]
    off += 16 + size
    udp = 14 + (frame[14] & 0x0F) * 4          # Ethernet + IPv4 header
    ids.append(frame[udp + 8:udp + 10])        # first 2 bytes of DNS

print("hint:", bytes(i[0] for i in ids).decode())
key = bytes(i[1] for i in ids)
print("key: ", key.hex())

stream = b"".join(
    hashlib.sha256(key + b"CTR" + i.to_bytes(4, "big")).digest()
    for i in range((len(blob) + 31) // 32)
)
plain = bytes(a ^ b for a, b in zip(blob, stream))
m = re.search(rb"BYPASS_CTF\{[^}]*\}", plain)
print("flag:", m.group().decode(), "at offset", m.start())
