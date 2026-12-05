import json
import os
import re
from collections import Counter

from lxml import html as LH

P = os.path.dirname(os.path.abspath(__file__))
raw = open(P + r"\raw\packs.html", encoding="utf-8").read()
doc = LH.fromstring(raw)

items = []
for li in doc.xpath("//li[contains(concat(' ',normalize-space(@class),' '),' pack ')]"):
    spans = [s.text_content().strip() for s in li.xpath("./span")]
    a = li.xpath("./a")
    if len(spans) < 3 or not a:
        continue
    date, code, count = spans[0], spans[1], spans[2]
    items.append({
        "date": date,
        "code": code,
        "count": int(count) if count.isdigit() else None,
        "name": a[0].text_content().strip(),
        "pid": re.search(r"/pack/(\d+)", a[0].get("href", "")).group(1),
    })

print("items:", len(items))
print("year range:", min(i["date"] for i in items), max(i["date"] for i in items))

# 数字盒候选：80/81 张、名字带 [EN]
cand = [i for i in items if i["count"] in (80, 81) and re.search(r"\[[A-Z0-9 :'\-!&.,]+\]", i["name"])]
print("\ncount 80/81 with [EN] brackets:", len(cand))
months = Counter(int(i["date"][5:7]) for i in cand)
print("months:", dict(months))
for i in cand[-12:]:
    print(" ", i["date"], i["code"], i["count"], i["name"][:70])

# 2024-2026 所有 80/81 张产品（看干扰项）
print("\n--- 2024+ all with count 80/81 ---")
for i in items:
    if i["count"] in (80, 81) and i["date"] >= "2024-01-01":
        print(" ", i["date"], i["code"], i["count"], i["name"][:70])

print("\n--- DB / SP candidates ---")
for i in items:
    if ("デッキビルドパック" in i["name"]) or ("ブースターSP" in i["name"]) or ("DECK BUILD PACK" in i["name"].upper()):
        print(" ", i["date"], i["code"], i["count"], i["name"][:70])

json.dump(items, open(P + r"\raw\catalog.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("\nsaved catalog.json")
