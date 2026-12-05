import json
import os
import re

from lxml import html as LH

P = os.path.dirname(os.path.abspath(__file__))

main = json.load(open(P + r"\raw\main_packs.json", encoding="utf-8"))
sp = json.load(open(P + r"\raw\sp_packs.json", encoding="utf-8"))
main_by_code = {p["code"]: p for p in main}

doc = LH.fromstring(open(P + r"\raw\packs.html", encoding="utf-8").read())
tcg = []
for li in doc.xpath("//div[@id='tcg']//li[contains(@class,'pack')]"):
    spans = [s.text_content().strip() for s in li.xpath("./span")]
    a = li.xpath("./a")
    if len(spans) < 3 or not a:
        continue
    tcg.append(dict(date=spans[0], code=spans[1],
                    count=int(spans[2]) if spans[2].isdigit() else None,
                    name=a[0].text_content().strip(),
                    pid=re.search(r"/pack/(\d+)", a[0].get("href", "")).group(1)))

SKIP = ["CORE BOOSTER PREMIERE", "SNEAK PEEK", "BONUS", "STRUCTURE DECK", "STARTER",
        "SPEED DUEL", "DEMO", "DECKS", "KAIBA SET", "2-PLAYER"]

picked = {}
for t in tcg:
    n = t["name"].upper()
    if any(k in n for k in SKIP):
        continue
    if (t["count"] or 0) < 40:
        continue
    # 主系列补充包：代号与 OCG 数字盒相同，且 90 张以上
    if t["code"] in main_by_code and (t["count"] or 0) >= 90:
        mp = main_by_code[t["code"]]
        # 英文版从 CORI（OCG 1305）起进入 Series 14：TCG1401 / TCG1402 …
        # 之前的英文补充包与日文同号（TCG1301 = DUAD、TCG1304 = BLZD）
        js, jp = mp["series"], mp["pos"]
        if js == 13 and jp >= 5:
            ts, tp = 14, jp - 4
        else:
            ts, tp = js, jp
        num = f"{ts}{tp:02d}"
        key = num + "-EN"
        entry = dict(t, kind="main", region="EN", num=num, ident=key,
                     series=ts, jpName=mp["name"], en=mp["en"])
    else:
        if t["date"] < "2014-01-01":
            continue
        key = t["code"] + "-EN"
        entry = dict(t, kind="tcg", region="EN", num=t["code"], ident=key, series=None,
                     jpName="", en=t["name"])
    old = picked.get(key)
    if old is None or (entry["count"] or 0) > (old["count"] or 0):
        picked[key] = entry

out = sorted(picked.values(), key=lambda x: x["date"])
print("TCG picks:", len(out))
print("main:", sum(1 for x in out if x["kind"] == "main"), "tcg-only:", sum(1 for x in out if x["kind"] == "tcg"))
print("date range:", out[0]["date"], out[-1]["date"])

paired_codes = {x["code"] for x in out if x["kind"] == "main"}
missing = [p["code"] for p in main if p["code"] not in paired_codes]
print("主系列缺 EN 对应:", len(missing), missing[:20])

print("\n--- TCG-only sample ---")
for x in out[:6] + out[-8:]:
    print(f'  {x["num"]:<6} {x["date"]} {x["count"]:>4} {x["name"][:60]}')

json.dump(out, open(P + r"\raw\tcg_packs.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
