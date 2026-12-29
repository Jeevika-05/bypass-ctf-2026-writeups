import struct, hashlib, zlib, json, re, sys
from pathlib import Path

BASE = Path(__file__).resolve().parent
WORK = BASE / "work"
WORK.mkdir(exist_ok=True)
ANS_FILE = WORK / "answers.json"

def load_chunks():
    data = (BASE / "work/Sable_Waypoint.png").read_bytes()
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

def inspect_html(seq, html):
    title = re.search(r"<title>(.*?)</title>", html, re.S)
    h2s = re.findall(r"<h2>(.*?)</h2>", html, re.S)
    jsons = re.findall(r'<script[^>]*type=["\']?application/json["\']?[^>]*>(.*?)</script>', html, re.S)
    print(f"=== SEQ {seq:03d} | len={len(html)} | title={title.group(1) if title else '?'} | h2={h2s} | json_blocks={len(jsons)} ===")
    if not jsons:
        print(html[:1500])
    else:
        for i, j in enumerate(jsons):
            obj = json.loads(j)
            print(f"  JSON[{i}] keys={list(obj.keys())}, size={len(j)}")
    # Print pre/instructions
    pres = re.findall(r"<pre>(.*?)</pre>", html, re.S)
    for i, p in enumerate(pres):
        txt = p.replace("&lt;", "<").replace("&gt;", ">").replace("&amp;", "&")
        print(f"  PRE[{i}]: {txt[:500]}")

if __name__ == "__main__":
    chunks = load_chunks()
    answers = json.loads(ANS_FILE.read_text()) if ANS_FILE.exists() else {}
    if "0" not in answers:
        answers["0"] = "DISPATCH-5F3100691AD21B69D9C9035F8BB05A2953848C23088A9C43"
        ANS_FILE.write_text(json.dumps(answers, indent=2))
    seq = 1
    while str(seq - 1) in answers and seq <= 55:
        html_path = WORK / f"rec_{seq:03d}.html"
        if not html_path.exists():
            try:
                html = decrypt(chunks, seq, answers[str(seq - 1)])
            except Exception as e:
                print(f"FAILED decrypting seq {seq} with answer for {seq-1}: {e}")
                break
            html_path.write_text(html, encoding="utf-8")
        else:
            html = html_path.read_text(encoding="utf-8")
        if str(seq) not in answers:
            inspect_html(seq, html)
            break
        seq += 1
    if str(55) in answers:
        print("ALL 55 DECRYPTED! Checking flag...")
