import numpy as np
from riff_dump import chunks
import struct

fmt = chunks[b'fmt '][0]
audio_fmt, nch, sr, byte_rate, block_align, bits = struct.unpack('<HHIIHH', fmt)
datachunk = chunks[b'data'][0]
x = np.frombuffer(datachunk, dtype='<i2').astype(np.float64).reshape(-1, 2)
np.save('x.npy', x)
D = x[:, 0] - x[:, 1]
S = x[:, 0] + x[:, 1]
print("D rms", np.sqrt((D**2).mean()), "S rms", np.sqrt((S**2).mean()))
print("L rms", np.sqrt((x[:,0]**2).mean()), "R rms", np.sqrt((x[:,1]**2).mean()))
