"""把 data.json 注入模板，生成桌面版 + 手机版 + 版本信息（原子写入）。"""
import hashlib
import json
import os
import re
import time

P = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(P)

data = json.load(open(P + r"\data.json", encoding="utf-8"))
payload = json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c")
data_md5 = hashlib.md5(payload.encode("utf-8")).hexdigest()

cards_path = os.path.join(P, "raw", "cards.json")
cards_md5 = ""
if os.path.exists(cards_path):
    h = hashlib.md5()
    with open(cards_path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    cards_md5 = h.hexdigest()

ver, vcode = "2.6", 17
try:
    mf = open(os.path.join(ROOT, "android-build", "app", "AndroidManifest.xml"), encoding="utf-8").read()
    ver = re.search(r'android:versionName="([^"]+)"', mf).group(1)
    vcode = int(re.search(r'android:versionCode="(\d+)"', mf).group(1))
except Exception:
    pass

build = {"updated": data["updated"], "md5": data_md5, "cardsMd5": cards_md5,
         "schema": data.get("schema", 4), "ver": ver, "vcode": vcode}
build_json = json.dumps(build, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c")


def write_atomic(path, text):
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        f.write(text)
    try:
        os.replace(tmp, path)
    except PermissionError:
        with open(path, "w", encoding="utf-8") as f:
            f.write(text)
        os.remove(tmp)


targets = [
    ("template.html", os.path.join(ROOT, "游戏王卡包查询器.html"), {"__DATA_JSON__": payload}),
    ("template-mobile.html", os.path.join(ROOT, "游戏王卡包查询器-手机版.html"),
     {"__DATA_JSON__": payload, "__BUILD_JSON__": build_json}),
]

for tpl_name, out_path, repl in targets:
    tpl = open(os.path.join(P, tpl_name), encoding="utf-8").read()
    for k, v in repl.items():
        tpl = tpl.replace(k, v)
    write_atomic(out_path, tpl)
    print(f"written {out_path}  {os.path.getsize(out_path)/1048576:.2f} MB")

# 版本文件（手机版打开时用它对比，发现更新会重新加载）
write_atomic(os.path.join(ROOT, "版本.json"), build_json + "\n")
# 数据文件（App 发现新版本后直接下载这个）
write_atomic(os.path.join(ROOT, "数据.json"), payload)
print(f"written 数据.json  {os.path.getsize(os.path.join(ROOT, '数据.json'))/1048576:.2f} MB")
print(f"written 版本.json  updated={build['updated']}  md5={data_md5[:12]}…  cards={cards_md5[:12]}…")
print(f"({time.strftime('%Y-%m-%d %H:%M')})  packs={len(data['packs'])} cards={len(data['cards'])}")
