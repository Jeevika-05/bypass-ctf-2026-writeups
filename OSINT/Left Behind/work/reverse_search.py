import sys, os, json, time, requests

IMG = sys.argv[1] if len(sys.argv) > 1 else r"work/you_cant_find.png"
OUT = "work/rs"
os.makedirs(OUT, exist_ok=True)

UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36")

def google():
    url = "https://lens.google.com/v3/upload"
    params = {"st": str(int(time.time() * 1000)), "ep": "gisbubb", "re": "df",
              "hl": "en", "vpw": "1280", "vph": "900"}
    with open(IMG, "rb") as f:
        files = {"encoded_image": (os.path.basename(IMG), f, "image/png")}
        r = requests.post(url, params=params, files=files, headers={"User-Agent": UA},
                          allow_redirects=True, timeout=60)
    print("GOOGLE", r.status_code, r.url, len(r.text))
    open(f"{OUT}/google.html", "w", encoding="utf-8", errors="ignore").write(r.text)
    open(f"{OUT}/google.url", "w").write(r.url)
    return r

def bing():
    url = "https://www.bing.com/images/searchbyimage/upload"
    params = {"cbir": "sbi", "imgurl": "", "FORM": "SBIIDP"}
    with open(IMG, "rb") as f:
        files = {"imgurl": (os.path.basename(IMG), f, "image/png")}
        r = requests.post(url, params=params, files=files, headers={"User-Agent": UA},
                          allow_redirects=True, timeout=60)
    print("BING", r.status_code, r.url, len(r.text))
    open(f"{OUT}/bing.html", "w", encoding="utf-8", errors="ignore").write(r.text)
    open(f"{OUT}/bing.url", "w").write(r.url)
    return r

def yandex():
    url = "https://yandex.com/images-apphost/image-download"
    params = {"cbird": "111", "images_avatars_size": "preview"}
    with open(IMG, "rb") as f:
        files = {"upfile": ("blob", f, "image/png")}
        r = requests.post(url, params=params, files=files, headers={"User-Agent": UA},
                          allow_redirects=True, timeout=60)
    print("YANDEX", r.status_code, r.url, r.text[:500])
    open(f"{OUT}/yandex.json", "w", encoding="utf-8").write(r.text)
    return r

for fn in (google, bing, yandex):
    try:
        fn()
    except Exception as e:
        print(fn.__name__, "ERR", repr(e))
