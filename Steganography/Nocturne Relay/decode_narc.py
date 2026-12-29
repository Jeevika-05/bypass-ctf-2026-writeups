import struct
import numpy as np
from riff_dump import chunks

narc = chunks[b'nARC'][0]
samples = np.frombuffer(narc, dtype='<u2')
print("num u16 samples", len(samples))
nibbles = (samples & 0xF).astype(np.uint8)
print("num nibbles", len(nibbles))
# high nibble first: pair (even=high, odd=low)
if len(nibbles) % 2 == 1:
    nibbles = nibbles[:-1]
hi = nibbles[0::2]
lo = nibbles[1::2]
by = ((hi.astype(np.uint16) << 4) | lo.astype(np.uint16)).astype(np.uint8)
raw = by.tobytes()
print("num bytes", len(raw))
open('narc_bytes.bin', 'wb').write(raw)

# parse repeated u32le length | ciphertext
pos = 0
records = []
while pos + 4 <= len(raw):
    ln = struct.unpack('<I', raw[pos:pos+4])[0]
    pos += 4
    if ln == 0 or pos + ln > len(raw):
        print("stop at pos", pos, "ln", ln, "remaining", len(raw)-pos)
        break
    records.append(raw[pos:pos+ln])
    pos += ln

print("num records", len(records))
for i, r in enumerate(records[:5]):
    print(i, len(r), r[:20])
print("...")
for i, r in enumerate(records[-3:], start=len(records)-3):
    print(i, len(r), r[:20])

import pickle
pickle.dump(records, open('narc_records.pkl', 'wb'))
