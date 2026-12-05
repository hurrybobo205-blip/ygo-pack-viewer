"""下载原始数据：百鸽全卡数据、百鸽卡包目录。

用法：
  python fetch_raw.py                 # 全卡数据 + 卡包目录
  python fetch_raw.py --catalog-only  # 只更新卡包目录（快速）
"""
import gzip
import os
import sys
import time
import urllib.request
import zipfile

RAW = os.path.join(os.path.dirname(os.path.abspath(__file__)), "raw")
os.makedirs(RAW, exist_ok=True)

UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36")


def get(url):
    req = urllib.request.Request(url, headers={
        "User-Agent": UA,
        "Accept": "text/html,application/xhtml+xml,application/json,*/*",
        "Accept-Language": "ja,en;q=0.8,zh-CN;q=0.6",
    })
    with urllib.request.urlopen(req, timeout=120) as r:
        data = r.read()
        if r.headers.get("Content-Encoding") == "gzip":
            data = gzip.decompress(data)
        return data


def save(name, data):
    path = os.path.join(RAW, name)
    with open(path, "wb") as f:
        f.write(data)
    print(f"  saved {name}  {len(data):,} bytes")
    return path


def main():
    catalog_only = "--catalog-only" in sys.argv
    t = time.time()

    if not catalog_only:
        print("[1] 百鸽 cards.zip")
        zpath = save("cards.zip", get("https://ygocdb.com/api/v0/cards.zip"))
        with zipfile.ZipFile(zpath) as z:
            with z.open("cards.json") as f:
                save("cards.json", f.read())
        os.remove(zpath)
    else:
        print("[1] 跳过全卡数据（--catalog-only）")

    print("[2] 百鸽卡包目录 /packs")
    save("packs.html", get("https://ygocdb.com/packs"))

    print(f"done in {time.time() - t:.1f}s")


if __name__ == "__main__":
    main()
