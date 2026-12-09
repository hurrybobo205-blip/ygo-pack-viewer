"""抓 KONAMI 官方新闻（CARD 类），标题/摘要机器翻译成中文，输出 raw/news.json。"""
import gzip
import hashlib
import json
import os
import re
import time
import urllib.parse
import urllib.request

from lxml import html as LH

P = os.path.dirname(os.path.abspath(__file__))
OUT = P + r"\raw\news.json"
CACHE = P + r"\raw\news-tr.json"
LIMIT = 12

HEADERS = {
    "User-Agent": ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                   "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"),
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "ja,en-US;q=0.9,en;q=0.8",
    "Accept-Encoding": "gzip, deflate",
    "Referer": "https://www.yugioh-card.com/japan/",
    "sec-ch-ua": '"Chromium";v="131", "Not_A Brand";v="24"',
    "sec-ch-ua-mobile": "?0",
    "sec-ch-ua-platform": '"Windows"',
    "Sec-Fetch-Dest": "document",
    "Sec-Fetch-Mode": "navigate",
    "Sec-Fetch-Site": "cross-site",
}


def get(url, tries=2, timeout=20):
    last = None
    for _ in range(tries):
        try:
            req = urllib.request.Request(url, headers=HEADERS)
            with urllib.request.urlopen(req, timeout=timeout) as r:
                raw = r.read()
                enc = r.headers.get("Content-Encoding", "")
            if enc == "gzip":
                raw = gzip.decompress(raw)
            return raw.decode("utf-8", "replace")
        except Exception as e:
            last = e
            time.sleep(1.0)
    raise last


NO_TRANSLATE = "--no-translate" in __import__("sys").argv


def translate(text, sl="ja"):
    if not text or NO_TRANSLATE:
        return ""
    key = hashlib.md5((sl + "|" + text).encode("utf-8")).hexdigest()
    cache = {}
    if os.path.exists(CACHE):
        try:
            cache = json.load(open(CACHE, encoding="utf-8"))
        except Exception:
            cache = {}
    if key in cache:
        return cache[key]
    try:
        url = ("https://translate.googleapis.com/translate_a/single?client=gtx&sl=" + sl +
               "&tl=zh-CN&dt=t&q=" + urllib.parse.quote(text[:1800]))
        data = json.loads(get(url, 1, 8))
        out = "".join(seg[0] for seg in data[0] if seg and seg[0])
        out = out.strip()
        cache[key] = out
        json.dump(cache, open(CACHE, "w", encoding="utf-8"), ensure_ascii=False)
        time.sleep(0.35)
        return out
    except Exception as e:
        print("translate fail:", e, flush=True)
        return ""


def parse_ocg(html):
    doc = LH.fromstring(html)
    out = []
    for art in doc.xpath("//article"):
        cats = [x.strip() for x in art.xpath(".//span/text()") if x.strip()]
        dates = [x.strip() for x in art.xpath(".//time/text()") if x.strip()]
        links = art.xpath(".//h3//a/@href")
        titles = [x.strip() for x in art.xpath(".//h3//a/text()") if x.strip()]
        if not links or not titles:
            continue
        if (cats[0] if cats else "") != "CARD":
            continue
        out.append({"d": dates[0] if dates else "", "c": "CARD", "t": titles[0],
                    "u": "https://yu-gi-oh.jp" + links[0]})
        if len(out) >= LIMIT:
            break
    return out


def parse_tcg(html):
    out = []
    for m in re.finditer(r'<li class="clear">([\s\S]*?)</li>', html):
        b = m.group(1)
        a = re.search(r'<h4[\s\S]*?<a[^>]*href="([^"]+)"[^>]*>([\s\S]*?)</a>', b)
        if not a or "/news/" not in a.group(1):
            continue
        d = re.search(r'<p class="date">([^<]+)</p>', b)
        title = re.sub(r"<[^>]+>", "", a.group(2)).strip()
        title = re.sub(r"\s+", " ", title)
        href = a.group(1)
        out.append({"d": (d.group(1).strip() if d else ""), "c": "TCG", "t": title,
                    "u": href if href.startswith("http") else "https://www.yugioh-card.com" + href})
        if len(out) >= LIMIT:
            break
    return out


def main():
    force = "--force" in __import__("sys").argv
    if (not force) and os.path.exists(OUT) and (time.time() - os.path.getmtime(OUT) < 6 * 3600):
        print("新闻 6 小时内已抓过，跳过")
        return

    ocg = parse_ocg(get("https://yu-gi-oh.jp/news/"))
    print("OCG CARD 新闻:", len(ocg))
    for it in ocg:
        it["tcn"] = translate(it["t"], "ja")
        it["s"] = ""
        it["scn"] = ""
        print("  ", it["d"], it["t"][:30], "=>", (it["tcn"] or "")[:26], flush=True)

    tcg = parse_tcg(get("https://www.yugioh-card.com/en/news/"))
    print("TCG 新闻:", len(tcg))
    for it in tcg:
        it["tcn"] = translate(it["t"], "en")
        it["s"] = ""
        it["scn"] = ""
        print("  ", it["d"], it["t"][:30], "=>", (it["tcn"] or "")[:26], flush=True)

    json.dump({"ocg": ocg, "tcg": tcg}, open(OUT, "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)
    print("written", OUT, len(ocg), "+", len(tcg))


if __name__ == "__main__":
    main()
