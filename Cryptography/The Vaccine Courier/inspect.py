"""Summarise the structure of the VAC4 container (reads the working copy)."""
import json, struct, collections, os

here = os.path.dirname(os.path.abspath(__file__))
raw = open(os.path.join(here, "work", "The_Vaccine_Courier.dat"), "rb").read()
magic, size = raw[:4], struct.unpack("<I", raw[4:8])[0]
body = raw[8:8 + size]
print("magic", magic, "len", size, "trailing", len(raw) - 8 - size)
doc = json.loads(body)
print("top keys", {k: (type(v).__name__, len(v) if hasattr(v, "__len__") else v) for k, v in doc.items()})
for k, v in doc.items():
    if k != "records":
        print(k, "=", str(v)[:2000])
recs = doc["records"]
print(len(recs), "records")
groups = collections.OrderedDict()
for i, r in enumerate(recs):
    sig = (r.get("mode"), tuple(sorted(r)))
    groups.setdefault(sig, []).append(i)
for (mode, keys), idx in groups.items():
    r = recs[idx[0]]
    print("\n== mode:", mode, "| count", len(idx), "| indices", idx[:12])
    for key in keys:
        val = r[key]
        s = json.dumps(val)
        print("  ", key, ":", s if len(s) < 700 else s[:700] + " ...(len %d)" % len(val))
