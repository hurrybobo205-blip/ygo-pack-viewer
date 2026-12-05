import json
import os
import re

P = os.path.dirname(os.path.abspath(__file__))
items = json.load(open(P + r"\raw\catalog.json", encoding="utf-8"))

BRACKET = re.compile(r"\[([A-Z0-9 :'\-\!&.,]+)\]")
MAIN_COUNTS = (80, 81, 85, 90)

# 补充包「期」起始日（第 6 期起）：Konami 的 Series 划分
SERIES_BOUNDS = [
    ("2008-04-01", 6), ("2010-04-01", 7), ("2012-04-01", 8), ("2014-04-01", 9),
    ("2017-04-01", 10), ("2020-04-01", 11), ("2023-04-01", 12), ("2025-04-01", 13)
]


def en_name(name):
    m = BRACKET.search(name)
    return m.group(1).strip() if m else ""


cand = [i for i in items if i["count"] in MAIN_COUNTS and BRACKET.search(i["name"])]
cand.sort(key=lambda x: x["date"])

counts, numbered = {}, []
for i in cand:
    if i["date"] < "2008-04-01":
        continue
    series = 6
    for bound, num in SERIES_BOUNDS:
        if i["date"] >= bound:
            series = num
    pos = counts.get(series, 0) + 1
    counts[series] = pos
    numbered.append(dict(i, num=f"{series}{pos:02d}", series=series, pos=pos, en=en_name(i["name"])))

print("numbered:", len(numbered), "| per series:", counts)

got = {i["code"]: i["num"] for i in numbered}
expect = {"TDGS": "601", "DREV": "701", "REDU": "801", "DUEA": "901", "COTD": "1001",
          "ROTD": "1101", "DUNE": "1201", "DUAD": "1301", "BLZD": "1304",
          "CORI": "1401", "BETB": "1402", "IMPH": "1403", "ALIN": "1208", "CYAC": "1112"}
bad = 0
for k, v in expect.items():
    ok = got.get(k) == v
    bad += 0 if ok else 1
    print(f"  {k}: expect {v}, got {got.get(k)}", "OK" if ok else "MISMATCH")
print("mismatches:", bad)

for i in numbered:
    if i["num"] in ("1301", "1302", "1303", "1304", "1401", "1402", "1403"):
        print(f'  {i["num"]}  {i["code"]}  {i["date"]}  {i["en"]}')

json.dump(numbered, open(P + r"\raw\main_packs.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)

sp = [i for i in items if ("デッキビルドパック" in i["name"]) or ("ブースターSP" in i["name"]) or ("DECK BUILD PACK" in i["name"].upper())]
sp.sort(key=lambda x: x["date"])
sp_out = [dict(i, num=f"SP{idx:02d}") for idx, i in enumerate(sp, 1)]
json.dump(sp_out, open(P + r"\raw\sp_packs.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("\nSP:", len(sp_out), sp_out[0]["num"], sp_out[-1]["num"], sp_out[-1]["code"])

# ---------- 周边包（PP/DP/CP/AC/RV/WPP/UT/LP/CH …）----------
PERIPH = [r"^PP\d+$", r"^\d{2}PP$", r"^DP\d+$", r"^CP[A-Z0-9]+$", r"^AC\d+$", r"^RV\d+$",
          r"^WPP\d+$", r"^UT\d+$", r"^LP[A-Z0-9]*$", r"^\d{2}LP$", r"^LPG\d+$",
          r"^YAS\d+$", r"^DDS\d+$", r"^CH\d+$"]
seen, periph_out = set(), []
for i in sorted(items, key=lambda x: x["date"]):
    code = i.get("code") or ""
    if not code or not any(re.match(pt, code) for pt in PERIPH):
        continue
    if code in seen:
        continue
    seen.add(code)
    periph_out.append(dict(i, num=code, ident=code))

json.dump(periph_out, open(P + r"\raw\periph_packs.json", "w", encoding="utf-8"),
          ensure_ascii=False, indent=1)
print("\n周边包:", len(periph_out), "个 |", sum(i["count"] for i in periph_out), "张")
print("  最新:", [(i["date"], i["code"]) for i in periph_out[-4:]])
