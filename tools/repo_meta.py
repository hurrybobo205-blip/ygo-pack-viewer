"""设置 GitHub 仓库描述与话题。"""
import json
import os
import sys
import urllib.error
import urllib.request

API = "https://api.github.com"
REPO = "hurrybobo205-blip/ygo-pack-viewer"
DESC = "游戏王 OCG/TCG 卡包查询器：按标号（1307 / TCG1401 / SP23 / 26PP）浏览卡包与单卡，自动更新数据，含安卓 App"
TOPICS = ["yugioh", "ygo", "yu-gi-oh", "card-database", "konami", "ocg", "tcg",
          "android", "webview", "python", "lxml", "offline", "single-file", "apk"]


def call(method, url, token, payload=None):
    headers = {
        "Authorization": "Bearer " + token,
        "Accept": "application/vnd.github+json",
        "User-Agent": "ygo-meta",
        "X-GitHub-Api-Version": "2022-11-28",
    }
    data = None
    if payload is not None:
        data = json.dumps(payload).encode("utf-8")
        headers["Content-Type"] = "application/json"
    req = urllib.request.Request(url, data=data, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            body = r.read().decode("utf-8", "replace")
            return r.status, (json.loads(body) if body.strip() else {})
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode("utf-8", "replace")


def main(token):
    st, res = call("PATCH", f"{API}/repos/{REPO}", token, {
        "description": DESC,
        "has_issues": True,
        "has_wiki": False,
        "has_discussions": False,
        "allow_squash_merge": True,
        "delete_branch_on_merge": True,
    })
    print("描述:", st)

    st, res = call("PUT", f"{API}/repos/{REPO}/topics", token, {"names": TOPICS})
    print("话题:", st, res.get("names") if isinstance(res, dict) else res)

    st, res = call("GET", f"{API}/repos/{REPO}", "")
    if st == 200:
        print("当前描述:", res.get("description"))
        print("话题数:", len(res.get("topics") or []))


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "")
