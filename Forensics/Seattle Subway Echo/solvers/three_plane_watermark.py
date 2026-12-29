"""Message bit = parity of the three channel LSBs at each fiducial (coordinate order fixed by the hash)."""
import base64, hashlib


def solve(ev):
    j = ev["observations.json"]
    w, raw = j["width"], base64.b64decode(j["rgb"])
    for swap in (False, True):
        bits = ""
        for a, b in j["fiducials"]:
            x, y = (b, a) if swap else (a, b)
            i = (y * w + x) * 3
            bits += str((raw[i] ^ raw[i + 1] ^ raw[i + 2]) & 1)
        msg = int(bits, 2).to_bytes(len(bits) // 8, "big")
        if hashlib.sha256(msg).hexdigest() == j["answer_sha256"]:
            return msg.decode()
    raise ValueError("checksum mismatch")
