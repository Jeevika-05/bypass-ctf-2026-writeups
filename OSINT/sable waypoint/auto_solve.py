import struct, hashlib, zlib, json, re, html as htmllib
from pathlib import Path
import solvers
import solvers2
import solvers3
import solvers4
import solvers5
import solvers6

BASE = Path(__file__).resolve().parent
WORK = BASE / "work"
ANS_FILE = WORK / "answers.json"

def load_chunks():
    data = (WORK / "Sable_Waypoint.png").read_bytes()
    chunks = {}
    pos = 8
    while pos < len(data):
        length = struct.unpack(">I", data[pos:pos+4])[0]
        ctype = data[pos+4:pos+8]
        cdata = data[pos+8:pos+8+length]
        pos += 12 + length
        if ctype == b'aSTr':
            seq = struct.unpack(">I", cdata[:4])[0]
            chunks[seq] = cdata[4:]
        if ctype == b'IEND':
            break
    return chunks

def decrypt(chunks, seq, prev_str):
    ct = chunks[seq]
    h = hashlib.shake_256(b"SW" + struct.pack(">I", seq) + prev_str.encode("utf-8")).digest(len(ct))
    pt = bytes(a ^ b for a, b in zip(ct, h))
    return zlib.decompress(pt).decode("utf-8")

def parse_articles(page_html):
    arts = []
    for m in re.finditer(r"<article>(.*?)</article>", page_html, re.S):
        body = m.group(1)
        h2 = re.search(r"<h2>(.*?)</h2>", body, re.S)
        pre = re.search(r"<pre>(.*?)</pre>", body, re.S)
        scripts = re.findall(r'<script[^>]*type=["\']?application/json["\']?[^>]*>(.*?)</script>', body, re.S)
        files = {}
        for s in scripts:
            arr = json.loads(s)
            if isinstance(arr, list):
                for item in arr:
                    if isinstance(item, dict) and "name" in item:
                        files[item["name"]] = item.get("json", item.get("text", item))
            else:
                files["_raw"] = arr
        arts.append({
            "title": htmllib.unescape(h2.group(1).strip()) if h2 else "?",
            "text": htmllib.unescape(pre.group(1).strip()) if pre else "",
            "files": files,
            "raw": body,
        })
    return arts

def solve_article(art):
    t = art["title"]
    files = art["files"]
    text = art["text"]
    fn_name = "solve_" + re.sub(r"[^a-z0-9]+", "_", t.lower()).strip("_")
    fn = getattr(solvers6, fn_name, None) or getattr(solvers5, fn_name, None) or getattr(solvers4, fn_name, None) or getattr(solvers3, fn_name, None) or getattr(solvers2, fn_name, None) or getattr(solvers, fn_name, None)
    if fn is None:
        return None, fn_name
    # Pass appropriate payload
    if len(files) == 1:
        data = next(iter(files.values()))
        try:
            ans = fn(data, text)
        except TypeError:
            ans = fn(data)
    else:
        try:
            ans = fn(files, text)
        except TypeError:
            ans = fn(files)
    return ans, fn_name

def run():
    chunks = load_chunks()
    answers = json.loads(ANS_FILE.read_text()) if ANS_FILE.exists() else {}
    if "0" not in answers:
        answers["0"] = "DISPATCH-5F3100691AD21B69D9C9035F8BB05A2953848C23088A9C43"
        ANS_FILE.write_text(json.dumps(answers, indent=2))

    for seq in range(1, 56):
        hp = WORK / f"rec_{seq:03d}.html"
        if not hp.exists():
            try:
                page = decrypt(chunks, seq, answers[str(seq - 1)])
            except Exception as e:
                print(f"[STOP] SEQ {seq:03d} decrypt failed with prev answer for {seq-1}: {e}")
                break
            hp.write_text(page, encoding="utf-8")
        else:
            page = hp.read_text(encoding="utf-8")

        if str(seq) in answers:
            continue

        # Check if terminal flag page
        if "BYPASS_CTF{" in page:
            print(f"\n[FLAG FOUND AT SEQ {seq:03d}!]")
            print(page)
            return

        arts = parse_articles(page)
        if not arts:
            print(f"\n[NON-ARTICLE SEQ {seq:03d}] len={len(page)}:")
            print(page[:2000])
            return

        print(f"SEQ {seq:03d}: {[a['title'] for a in arts]}")
        part_ans = []
        missing = []
        for a in arts:
            ans, fn_name = solve_article(a)
            if ans is None:
                missing.append((a, fn_name))
            else:
                part_ans.append(str(ans))
                print(f"  OK {a['title']}: {str(ans)[:80]}{'...' if len(str(ans))>80 else ''}")
        if missing:
            print(f"\n[NEED SOLVERS FOR SEQ {seq:03d}]")
            for a, fn_name in missing:
                print(f"\n--- {a['title']} ({fn_name}) ---")
                print(a["text"])
                for k, v in a["files"].items():
                    s = json.dumps(v)
                    print(f"  FILE {k} (len={len(s)}): {s[:600]}{'...' if len(s)>600 else ''}")
            return

        answers[str(seq)] = "\n".join(part_ans)
        ANS_FILE.write_text(json.dumps(answers, indent=2))

    # After loop: try decrypting terminal payload if seq 55 is solved
    if "55" in answers:
        print("\nAll 55 solved!")

if __name__ == "__main__":
    run()
