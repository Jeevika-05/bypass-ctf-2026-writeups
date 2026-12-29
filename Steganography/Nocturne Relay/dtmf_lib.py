import struct
import numpy as np
from riff_dump import chunks

fmt = chunks[b'fmt '][0]
audio_fmt, nch, sr, byte_rate, block_align, bits = struct.unpack('<HHIIHH', fmt)
datachunk = chunks[b'data'][0]
samples = np.frombuffer(datachunk, dtype='<i2').astype(np.float64).reshape(-1, 2)
L = samples[:, 0]
R = samples[:, 1]
SIG = L  # try L first; R looked different earlier

ROW_F = [697.0, 770.0, 852.0, 941.0]
COL_F = [1209.0, 1336.0, 1477.0, 1633.0]


def dft_power(x, freq, sr):
    """Single-bin DFT power, equals the classic Goertzel 'power' value."""
    N = len(x)
    if N == 0:
        return 0.0
    k = round(freq * N / sr)
    n = np.arange(N)
    w = 2 * np.pi * k * n / N
    re = np.dot(x, np.cos(w))
    im = np.dot(x, np.sin(w))
    return re * re + im * im


def classify_symbol(seg, rho, sr=8000):
    rows = [dft_power(seg, f * rho, sr) for f in ROW_F]
    cols = [dft_power(seg, f * rho, sr) for f in COL_F]
    ri = int(np.argmax(rows))
    ci = int(np.argmax(cols))
    conf = (rows[ri] / (sum(rows) + 1e-9)) * (cols[ci] / (sum(cols) + 1e-9))
    return ri, ci, conf, rows, cols
