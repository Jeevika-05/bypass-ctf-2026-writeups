#!/usr/bin/env python3
"""Dead Air: DATA channel -> 8N1 UART -> checksummed packets -> descramble.
Usage: python3 solve.py [capture.vcd]"""
import sys
from functools import reduce
from math import gcd

t, ev = 0, []
for line in open(sys.argv[1] if len(sys.argv) > 1 else 'work/handout/capture.vcd'):
    line = line.strip()
    if line.startswith('#'):
        t = int(line[1:])
    elif line in ('0d', '1d'):                       # 'd' = DATA, 'n' = NOISE
        ev.append((t, line[0]))

# bit period: every gap between edges is a multiple of it
T = reduce(gcd, (b[0] - a[0] for a, b in zip(ev, ev[1:])))
bits = ''.join(v * ((ev[i + 1][0] - t) // T) for i, (t, v) in enumerate(ev[:-1])) + '1' * 16
print(f'bit period {T} ps ({1e12 / T:.0f} baud)')

# 8N1, LSB first
data, i = [], 0
while (i := bits.find('0', i)) >= 0:
    frame = bits[i:i + 10]
    assert len(frame) == 10 and frame[9] == '1', 'framing error'
    data.append(int(frame[1:9][::-1], 2))
    i += 10

# packets: [index, payload, index ^ payload]; bad checksum = decoy
packets = [data[i:i + 3] for i in range(0, len(data), 3)]
good = {n: b for n, b, chk in packets if n ^ b == chk}
print(f'{len(data)} bytes, {len(packets)} packets, {len(good)} valid')

flag = []
for n in sorted(good):
    x = good[n] ^ (0x37 + n)
    flag.append((x >> 4 | x << 4) & 0xff)            # swap nibbles
print(bytes(flag).decode('latin1'))
