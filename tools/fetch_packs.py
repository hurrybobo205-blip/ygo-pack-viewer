import json
import os
import time
import urllib.request

P = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(P, "raw", "db")
os.makedirs(OUT, exist_ok=True)

UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36")

main = json.load(open(P + r"\raw\main_packs.json", encoding="utf-8"))
sp = json.load(open(P + r"\raw\sp_packs.json", encoding="utf-8"))
tcg = json.load(open(P + r"\raw\tcg_packs.json", encoding="utf-8"))
periph = json.load(open(P + r"\raw\periph_packs.json", encoding="utf-8"))

packs = ([dict(p, kind="main", region="JP", ident=p["num"]) for p in main]
         + [dict(p, kind="sp", region="JP", ident=p["num"]) for p in sp]
         + [dict(p, kind="periph", region="JP", ident=p["num"]) for p in periph]
         + [dict(p, kind=p["kind"], region="EN", ident=p["ident"], num=p["num"],
                 code=p["code"], name=p["name"], jpName=p.get("jpName", ""), en=p.get("en", ""),
                 date=p["date"], count=p["count"], pid=p["pid"], series=p.get("series"))
            for p in tcg])

json.dump(packs, open(P + r"\raw\packs_all.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("packs total:", len(packs), "JP:", sum(1 for p in packs if p["region"] == "JP"),
      "EN:", sum(1 for p in packs if p["region"] == "EN"))

ok = skip = fail = 0
for n, pack in enumerate(packs, 1):
    path = os.path.join(OUT, f'{pack["pid"]}.html')
    if os.path.exists(path) and os.path.getsize(path) > 20000:
        skip += 1
        continue
    loc = "ja" if pack["region"] == "JP" else "en"
    url = ("https://www.db.yugioh-card.com/yugiohdb/card_search.action"
           f'?ope=1&sess=1&pid={pack["pid"]}&rp=99999&request_locale={loc}')
    for attempt in range(3):
        try:
            req = urllib.request.Request(url, headers={
                "User-Agent": UA,
                "Accept": "text/html,application/xhtml+xml",
                "Accept-Language": "ja,en;q=0.8",
                "Referer": "https://www.db.yugioh-card.com/yugiohdb/",
            })
            with urllib.request.urlopen(req, timeout=90) as r:
                data = r.read()
            if len(data) < 20000:
                raise RuntimeError(f"too small {len(data)}")
            with open(path, "wb") as f:
                f.write(data)
            ok += 1
            if ok % 10 == 0:
                print(f"[{n}/{len(packs)}] fetched {ok} new ...", flush=True)
            break
        except Exception as e:
            if attempt == 2:
                fail += 1
                print(f"[{n}/{len(packs)}] {pack['ident']} FAIL {e}", flush=True)
            else:
                time.sleep(2)
    time.sleep(0.45)

print(f"done ok={ok} skip={skip} fail={fail}")
