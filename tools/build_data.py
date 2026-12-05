import json
import os
import re
import time
import unicodedata

P = os.path.dirname(os.path.abspath(__file__))
cards_raw = json.load(open(P + r"\raw\cards.json", encoding="utf-8"))
packs = json.load(open(P + r"\raw\parsed_packs.json", encoding="utf-8"))

LINE1 = re.compile(r"^\[([^\]]+)\]\s*(.*)$")
LINE2 = re.compile(r"^\[(★|☆|LINK-)(\d+)\]\s*([^ ]+)")


UPDATED_FROM = re.compile(r"\s*\(updated from:.*?\)\s*$", re.I)


def clean_name(s):
    return UPDATED_FROM.sub("", s or "").strip()


def norm(s):
    s = unicodedata.normalize("NFKC", s or "")
    s = s.replace("\u2019", "'").replace("\u2018", "'")
    s = re.sub(r"[\s'\"·・]", "", s)
    return s.lower()


by_jp, by_en = {}, {}
for cid, c in cards_raw.items():
    if c.get("jp_name"):
        by_jp.setdefault(norm(c["jp_name"]), c)
    if c.get("en_name"):
        by_en.setdefault(norm(c["en_name"]), c)


def parse_types(t):
    lines = [ln for ln in (t or "").split("\n") if ln.strip()]
    out = {"cat": "", "sub": [], "race": "", "attr": "", "lv": "", "atk": None, "def": None}
    if not lines:
        return out
    m = LINE1.match(lines[0].strip())
    if m:
        tags = [x for x in m.group(1).split("|") if x]
        out["cat"] = tags[0] if tags else ""
        out["sub"] = tags[1:]
        rest = m.group(2).strip()
        if "/" in rest:
            race, _, attr = rest.partition("/")
            out["race"], out["attr"] = race.strip(), attr.strip()
        elif rest:
            out["sub"].append(rest)
    if len(lines) > 1:
        m2 = LINE2.match(lines[1].strip())
        if m2:
            kind, num, stats = m2.group(1), m2.group(2), m2.group(3)
            out["lv"] = {"★": "★", "☆": "☆", "LINK-": "L-"}[kind] + num
            a, _, d = stats.partition("/")
            out["atk"] = int(a) if a.strip().isdigit() else None
            out["def"] = int(d) if d.strip().isdigit() else None
    return out


index = {}
card_list = []


def card_idx(c, fallback_name=""):
    key = str(c.get("cid")) if c else "name:" + norm(fallback_name)
    if key in index:
        return index[key]
    if c:
        types = parse_types((c.get("text") or {}).get("types", ""))
        cn = c.get("cn_name") or c.get("sc_name") or c.get("jp_name") or fallback_name
        sc = c.get("sc_name") or ""
        entry = {
            "cn": cn,
            "sc": sc if sc != cn else "",
            "jp": c.get("jp_name") or "",
            "en": c.get("en_name") or "",
            "cid": c.get("cid") or 0,
            "pw": c.get("id") or 0,
            "ds": ((c.get("text") or {}).get("desc") or "").replace("\r\n", "\n").strip(),
            **types,
        }
    else:
        entry = {"cn": fallback_name, "sc": "", "jp": "", "en": fallback_name, "cid": 0, "pw": 0,
                 "ds": "", "cat": "", "sub": [], "race": "", "attr": "", "lv": "", "atk": None, "def": None}
    card_list.append(entry)
    idx = len(card_list) - 1
    index[key] = idx
    return idx


miss = {"JP": 0, "EN": 0}
miss_samples = []

out_packs = []
for p in packs:
    region = p.get("region", "JP")
    entries = []
    for c in p["cards"]:
        src = (by_jp if region == "JP" else by_en).get(norm(clean_name(c["name"])))
        if src is None and region == "EN":
            src = by_en.get(norm(clean_name(c["name"]))) or None
        if src is None:
            miss[region] += 1
            if len(miss_samples) < 12:
                miss_samples.append((p["ident"], c["name"]))
        entries.append([card_idx(src, c["name"]), c["rar"]])
    n = p["num"]
    if region == "EN" and p["kind"] == "main":
        n = "TCG" + n
    out_packs.append({
        "id": p.get("ident") or p["num"],
        "n": n,
        "c": p["code"],
        "r": region,
        "k": p["kind"],
        "en": p.get("en") or "",
        "jp": p.get("jpName") or (p["name"] if region == "JP" else ""),
        "d": p["date"],
        "cnt": len(entries),
        "s": p.get("series"),
        "pid": p.get("pid", ""),
        "cards": entries,
    })

# 百鸽里 9 位临时 ID 的卡 = 已公布、未发售
preview_idx = []
for cid, c in cards_raw.items():
    ident = str(c.get("id") or "")
    if len(ident) == 9 and ident.startswith("100"):
        preview_idx.append(card_idx(c))
if preview_idx:
    out_packs.insert(0, {
        "id": "NEW", "n": "新卡", "c": "NEW", "r": "JP", "k": "new",
        "en": "公布的新卡（未发售）", "jp": "公布的新卡",
        "d": time.strftime("%Y-%m-%d"), "cnt": len(preview_idx), "s": None, "pid": "",
        "cards": [[i, []] for i in preview_idx],
    })
    print("preview cards:", len(preview_idx))

# 官方页没有卡（未发售/空页）的卡包不收录
before = len(out_packs)
out_packs = [x for x in out_packs if x["cards"]]
if before != len(out_packs):
    print("dropped empty packs:", before - len(out_packs))

news = []
news_path = P + r"\raw\news.json"
if os.path.exists(news_path):
    try:
        news = json.load(open(news_path, encoding="utf-8"))
    except Exception:
        news = []

data = {
    "schema": 4,
    "updated": time.strftime("%Y-%m-%d"),
    "news": news,
    "packs": out_packs,
    "cards": card_list,
}
path = P + r"\data.json"
json.dump(data, open(path, "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
import os
print("cards:", len(card_list), "packs:", len(out_packs), "size:", round(os.path.getsize(path) / 1048576, 2), "MB")
print("miss:", miss)
for s in miss_samples:
    print("  miss:", s)
desc_chars = sum(len(c["ds"]) for c in card_list)
print("desc chars:", f"{desc_chars:,}")
