#!/usr/bin/env python3
"""Walk the record chain: decrypt, solve every bulletin, use the answers as the next key.
usage: python run.py     (stops at the first bulletin type that has no solver)"""
import hashlib, html, json, re, sys, time
from records import HERE, decrypt, chunks
from solvers import SOLVERS

DISPATCH = "DISPATCH-01629CC0CE001A579D554B8DF018F5B5DD0F5FD99705ACAD"

def bulletins(doc):
    for art in re.findall(r"<article>(.*?)</article>", doc, re.S):
        title = html.unescape(re.search(r"<h2>(.*?)</h2>", art, re.S).group(1))
        pre = re.search(r"<pre>(.*?)</pre>", art, re.S)
        files = {}
        for block in re.findall(r'<script type="application/json">(.*?)</script>', art, re.S):
            for f in json.loads(block): files[f["name"]] = f["json"] if "json" in f else f
        yield title, html.unescape(pre.group(1)) if pre else "", files, art

def answer_hash(files):
    return next((v["answer_sha256"] for v in files.values() if isinstance(v, dict) and "answer_sha256" in v), None)

def main():
    (HERE/"records").mkdir(exist_ok=True)
    cache_f = HERE/"answers.json"
    cache = json.loads(cache_f.read_text()) if cache_f.exists() else {}
    previous, total = DISPATCH, len(chunks())
    for seq in range(1, total + 1):
        doc = decrypt(seq, previous).decode()        # zlib fails here if the previous answers were wrong
        (HERE/"records"/f"{seq:03d}.html").write_text(doc, encoding="utf8", newline="")
        answers = []
        for title, text, files, art in bulletins(doc):
            key = f"{seq}:{len(answers)}"
            if key not in cache:
                if title not in SOLVERS:
                    print(f"\nrecord {seq}/{total}: no solver for {title!r}\n{text}")
                    for n, v in list(files.items())[:4]: print(n, json.dumps(v)[:500])
                    print("files:", len(files), list(files)[:6])
                    if not files: print(art[:3000])
                    return
                t = time.time(); cache[key] = SOLVERS[title](files, text)
                print(f"record {seq} {title!r}: solved in {time.time()-t:.1f}s")
                want = answer_hash(files)
                if want and hashlib.sha256(cache[key].encode()).hexdigest() != want:
                    print("  HASH MISMATCH", cache[key][:200]); del cache[key]; return
                cache_f.write_text(json.dumps(cache, indent=0))
            answers.append(cache[key])
        if not answers:
            print(f"record {seq} has no bulletins:\n{doc[:3000]}"); return
        previous = "\n".join(answers)
    print("\nterminal answers:\n" + previous)

if __name__ == "__main__":
    main()
