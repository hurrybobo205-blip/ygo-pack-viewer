import json
import os
import re
from collections import Counter

from lxml import html as LH

P = os.path.dirname(os.path.abspath(__file__))
DB = os.path.join(P, "raw", "db")
CACHE = os.path.join(P, "raw", "parsed_cache.json")

packs = json.load(open(P + r"\raw\packs_all.json", encoding="utf-8"))
cache = {}
if os.path.exists(CACHE):
    try:
        cache = json.load(open(CACHE, encoding="utf-8"))
    except Exception:
        cache = {}

new_cache = {}
all_codes = Counter()
result = []
problems = []
hits = 0


def parse_page(path):
    raw = open(path, encoding="utf-8", errors="replace").read()
    doc = LH.fromstring(raw)
    cards = []
    for r in doc.xpath("//div[contains(concat(' ',normalize-space(@class),' '),' t_row ')]"):
        name_el = r.xpath(".//span[@class='card_name']")
        if not name_el:
            continue
        nm = " ".join(name_el[0].text_content().split())
        codes = []
        for ic in r.xpath(".//div[contains(@class,'icon') and contains(@class,'rarity')]"):
            codes += [x.text_content().strip() for x in ic.xpath(".//p")]
        cards.append({"name": nm, "rar": codes})
    return cards


for pack in packs:
    path = os.path.join(DB, f'{pack["pid"]}.html')
    st = os.stat(path)
    key = f'{pack["pid"]}:{st.st_size}:{int(st.st_mtime)}'
    if key in cache:
        cards = cache[key]
        hits += 1
    else:
        cards = parse_page(path)
    new_cache[key] = cards
    for c in cards:
        all_codes.update(c["rar"])
    result.append(dict(pack, cards=cards))
    if pack.get("count") and len(cards) != pack["count"]:
        problems.append((pack["ident"], f'rows={len(cards)} catalog={pack["count"]}'))

json.dump(new_cache, open(CACHE, "w", encoding="utf-8"), ensure_ascii=False)
json.dump(result, open(P + r"\raw\parsed_packs.json", "w", encoding="utf-8"), ensure_ascii=False)

print("packs parsed:", len(result), "| cache hits:", hits, "| JP:", sum(1 for p in result if p["region"] == "JP"),
      "EN:", sum(1 for p in result if p["region"] == "EN"))
print("rarity codes:", dict(all_codes.most_common()))
print("problems:", len(problems))
for p in problems[:15]:
    print("  ", p)
empty = sum(1 for p in result for c in p["cards"] if not c["rar"])
print("rows without rarity:", empty)
