"""Show template vs predicted grid. usage: python compare.py <template.txt> <dump.txt>"""
import sys
from collections import Counter
load = lambda f: [list(map(int, l.split())) for l in open(f) if l.strip()]
t, d = load(sys.argv[1]), load(sys.argv[2])
CH = {-1: " ", 1: ".", 4: "F", 132: "f", 27: "b", 29: "D", 185: "C", 177: "m", 16: "s", 7: "~", 34: "w", 32: "p", 129: "u", 5: "t", 3: "h"}
for a, b in zip(t, d):
    print("".join(CH.get(v, "?") for v in a), "|", "".join(CH.get(v, "?") for v in b))
print(Counter((x, y) for a, b in zip(t, d) for x, y in zip(a, b) if x >= 0 and x != y).most_common(10))
