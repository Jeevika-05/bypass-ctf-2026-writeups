import numpy as np, frames
F, _ = frames.load()
d = np.abs(np.diff(F.astype(np.int16), axis=0)).reshape(959, -1).mean(1)
cuts = [i for i in range(959) if d[i] > 2.0]
print("steps with mean diff > 2:", len(cuts)); print([(i, round(float(d[i]), 1)) for i in cuts])
# bottom bar vs corridor vs top: row-band diffs
