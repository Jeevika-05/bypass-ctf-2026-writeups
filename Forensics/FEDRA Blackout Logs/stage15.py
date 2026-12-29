# Stage 15: prefix-free lexicon by constraint search, and polynomial-coded stripes
import glob, itertools, json, os, struct, sys, zlib

sys.setrecursionlimit(5000)
ex = json.load(open("stage15/r0/compound-lexicon.json"))["examples"]
long = json.load(open("stage15/r0/long-inscription.json"))


def clash(a, b):
    return a.startswith(b) or b.startswith(a)


def splits(gloss, text, book):
    """Ways to cut text into the words of gloss that agree with the book so far."""
    if not gloss:
        if not text:
            yield {}
        return
    sym = gloss[0]
    for n in (2, 3, 4):
        word = text[:n]
        if len(word) < n:
            break
        if sym in book:
            if book[sym] != word:
                continue
            new = {}
        else:
            if any(clash(word, w) for w in book.values()):
                continue
            new = {sym: word}
        for rest in splits(gloss[1:], text[n:], {**book, **new}):
            yield {**new, **rest}


books = []


def solve(todo, book):
    if len(books) > 20:
        return
    if not todo:
        books.append(book)
        return
    best = None
    for i, e in enumerate(todo):
        opts = list(splits(e["gloss"], e["encoded"], book))
        if best is None or len(opts) < len(best[1]):
            best = i, opts
        if len(opts) <= 1:
            break
    i, opts = best
    for new in opts:
        solve(todo[:i] + todo[i + 1:], {**book, **new})


solve(ex, {})
print("dictionaries found:", len(books))
answers = set()
for book in books:
    back = {w: s for s, w in book.items()}
    text, out = long["encoded"], ""
    while text:
        n = next((n for n in (2, 3, 4) if text[:n] in back), None)
        if not n:
            break
        out += back[text[:n]]
        text = text[n:]
    if not text and len(out) == long["symbol_count"] and zlib.crc32(out.encode()) == long["crc32"]:
        order = json.load(open("stage15/r0/compound-lexicon.json"))["symbols"]
        answers.add((out, tuple(book[s] for s in order)))
assert len(answers) == 1, len(answers)
message, words = answers.pop()
ans0 = message + "|" + ",".join(words)
print(ans0)

card = json.load(open("stage15/r1/rack-card.json"))
P, N = card["field"], card["degree"] + 1
groups = {}
for f in glob.glob("stage15/r1/*.bin"):
    raw = open(f, "rb").read()
    groups.setdefault(raw[:10], []).append((raw[10], struct.unpack(">20H", raw[11:]), os.path.basename(f)[:-4]))


def solve_poly(xs):
    """Inverse of the Vandermonde matrix for these coordinates."""
    M = [[pow(x, k, P) for k in range(N)] + [int(i == k) for k in range(N)] for i, x in enumerate(xs)]
    for c in range(N):
        r = next(r for r in range(c, N) if M[r][c])
        M[c], M[r] = M[r], M[c]
        inv = pow(M[c][c], -1, P)
        M[c] = [v * inv % P for v in M[c]]
        for r in range(N):
            if r != c and M[r][c]:
                M[r] = [(a - M[r][c] * b) % P for a, b in zip(M[r], M[c])]
    return [row[N:] for row in M]


chunks, bad = {}, []
for tag, shards in groups.items():
    for drop in itertools.combinations(range(len(shards)), card["corrupt_per_group"]):
        good = [s for i, s in enumerate(shards) if i not in drop]
        inv = solve_poly([s[0] for s in good[:N]])
        coef = [[sum(inv[k][i] * good[i][1][c] for i in range(N)) % P for c in range(20)] for k in range(N)]
        if all(sum(coef[k][c] * pow(x, k, P) for k in range(N)) % P == v
               for x, vals, _ in good[N:] for c, v in enumerate(vals)):
            frame = bytes(v for row in coef for v in row)
            idx, n = frame[0], frame[1]
            assert zlib.crc32(frame[:2 + n]) == int.from_bytes(frame[2 + n:6 + n], "big")
            chunks[idx] = frame[2:2 + n].decode()
            bad += [shards[i][2] for i in drop]
            break
    else:
        raise SystemExit(f"group {tag} failed")
assert sorted(chunks) == list(range(len(groups)))
ans1 = "".join(chunks[i] for i in sorted(chunks)) + "|" + ",".join(sorted(bad))
print(ans1)
open("prev_s16.txt", "w", newline="").write(ans0 + "\n" + ans1)
