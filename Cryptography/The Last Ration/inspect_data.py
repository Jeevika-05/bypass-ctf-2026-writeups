import os
import json, collections
p = os.path.join(os.path.dirname(os.path.abspath(__file__)), "quarantine_receipts.json")
d = json.load(open(p))
print("top keys:", list(d.keys()))
print("transmission:", {k: (v[:32]+'...' if len(v)>32 else v) for k,v in d["transmission"].items()})
for i, disp in enumerate(d["dispatchers"]):
    q = disp["field"]; tickets = disp["tickets"]; rec = disp["receipts"]
    cuts = [r[0] for r in rec]
    print(f"\nDispatcher {i}: field={q} bits={q.bit_length()} tickets={len(tickets)} unique={len(set(tickets))} receipts={len(rec)}")
    print("  ticket range:", min(tickets), max(tickets))
    print("  cuts:", collections.Counter(cuts), "total info bits (61-cut):", sum(61-c for c in cuts))
    print("  coeff lens:", set(len(r[2]) for r in rec))
    print("  sample receipt:", rec[0][0], rec[0][1], rec[0][2][:3], rec[0][3])
    # check for repeats, zeros, etc
    zero = sum(1 for r in rec for c in r[2] if c == 0)
    print("  zero coeffs:", zero, "out of", sum(len(r[2]) for r in rec))
    print("  salt range:", min(r[1] for r in rec), max(r[1] for r in rec))
    print("  reading>>cut max bits:", max(r[3].bit_length() for r in rec))
print("\nsha256 fields:", all(isinstance(x,int) for x in d["dispatchers"][0]["tickets"]))
