# Stage 2: shared-rig scheduling (branch and bound) and the broken block directory
import glob, hashlib, json, struct, zlib

# record 0: Red Dispatch
j = json.load(open("stage02/r0/schedule.json"))
jobs, crews = j["jobs"], j["crews"]
options = []
for c, crew in enumerate(crews):
    opts = []
    for a in range(14):
        for b in range(14):
            if a == b or j["fees"][c][a] is None or j["fees"][c][b] is None:
                continue
            s1 = max(jobs[a]["earliest"], crew["ready"] + j["initial_travel"][c][a])
            f1 = s1 + jobs[a]["duration"]
            s2 = max(jobs[b]["earliest"], f1 + j["transfer_time"][a][b])
            f2 = s2 + jobs[b]["duration"]
            if f1 > jobs[a]["latest_finish"] or f2 > jobs[b]["latest_finish"]:
                continue
            rig, clash = 0, False
            for x, s, f in ((a, s1, f1), (b, s2, f2)):
                if jobs[x]["equipment"]:
                    bits = ((1 << (f - s)) - 1) << s
                    clash |= bool(rig & bits)
                    rig |= bits
            if not clash:
                cost = (j["fees"][c][a] + j["fees"][c][b] + j["transfer_fee"][a][b]
                        + j["initial_travel"][c][a] * j["travel_charge"])
                opts.append((a, b, cost, (1 << a) | (1 << b), rig))
    options.append(opts)          # already in lexicographic (a, b) order

floor = [0] * 8
for c in range(6, -1, -1):
    floor[c] = floor[c + 1] + min(o[2] for o in options[c])
best = [10 ** 9, None]


def search(c, used, rig, cost, picked):
    if c == 7:
        if cost < best[0]:
            best[:] = [cost, picked]
        return
    for a, b, k, m, r in options[c]:
        if not (used & m or rig & r) and cost + k + floor[c + 1] < best[0]:
            search(c + 1, used | m, rig | r, cost + k, picked + [(a, b)])


search(0, 0, 0, 0, [])
ans0 = "|".join(f"C{c:02}:J{a:02}>J{b:02}" for c, (a, b) in enumerate(best[1])) + f"|{best[0]}"
print(ans0)

# record 1: Broken Directory
card = json.load(open("stage02/r1/directory-card.json"))
blocks = []
for path in sorted(glob.glob("stage02/r1/*.bin")):
    raw = open(path, "rb").read()
    for rev in "AB":
        if rev == "A":
            parent, ordinal, size, crc = struct.unpack_from("<BBHI", raw)
        else:
            crc, ordinal, parent, size = struct.unpack_from(">IBBH", raw)
        body = raw[8:8 + size]
        if len(raw) != 8 + size or size % 2:
            continue
        key = (parent ^ (ordinal * 29)) & 255
        body = bytes(x ^ key for x in body)
        runs = bytearray()
        for i in range(0, size, 2):
            n, v = (body[i], body[i + 1]) if rev == "A" else (body[i + 1], body[i])
            if n == 0:
                break
            runs += bytes([v]) * n
        else:
            plain, prev = bytearray(), 0
            for delta in runs:
                prev ^= delta
                plain.append(prev)
            if zlib.crc32(plain) == crc:
                blocks.append((parent, ordinal, crc, bytes(plain)))
print("valid blocks:", len(blocks))


def walk(pos, tag, parts, crc):
    if pos == card["blocks"]:
        text = b"".join(parts)
        if crc == card["terminal_crc32"] and hashlib.sha256(text).hexdigest() == card["archive_sha256"]:
            return text
        return None
    for parent, ordinal, c, plain in blocks:
        if parent == tag and ordinal == pos % 8:
            found = walk(pos + 1, c & 255, parts + [plain], c)
            if found:
                return found


ans1 = walk(0, 0, [], 0)
print(ans1)
open("prev_s3.txt", "wb").write(ans0.encode() + b"\n" + ans1)
