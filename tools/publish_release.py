"""把 APK 发到 GitHub Release（含更新日志），走 REST API，不需要 git。

用法：
  python publish_release.py --token ghp_xxx --tag v2.6 --notes CHANGELOG.md --apk ..\\游戏王卡包查询器.apk
  python publish_release.py --token ghp_xxx --tag v2.6 --notes CHANGELOG.md --apk x.apk --name "YGO 卡包查询器 v2.6"
"""
import argparse
import hashlib
import json
import os
import sys
import urllib.error
import urllib.parse
import urllib.request

API = "https://api.github.com"
UPLOAD = "https://uploads.github.com"


def call(method, url, token, payload=None, raw=None, ctype=None, timeout=300):
    headers = {
        "Authorization": "Bearer " + token,
        "Accept": "application/vnd.github+json",
        "User-Agent": "ygo-pack-viewer-release",
        "X-GitHub-Api-Version": "2022-11-28",
    }
    data = None
    if payload is not None:
        data = json.dumps(payload).encode("utf-8")
        headers["Content-Type"] = "application/json"
    if raw is not None:
        data = raw
        headers["Content-Type"] = ctype or "application/octet-stream"
    req = urllib.request.Request(url, data=data, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            body = r.read().decode("utf-8", "replace")
            return r.status, (json.loads(body) if body.strip() else {})
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode("utf-8", "replace")


def notes_for(tag, path):
    if not path or not os.path.exists(path):
        return ""
    text = open(path, encoding="utf-8").read()
    # 取 "## v2.6" 到下一个 "## " 之间的内容
    key = "## " + tag.lstrip("v")
    lines = text.splitlines()
    out, on = [], False
    for ln in lines:
        if ln.startswith("## "):
            on = ln.startswith(key) or ln.startswith("## " + tag)
            continue
        if on:
            out.append(ln)
    return "\n".join(out).strip() or text.strip()[:3000]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--token", default=os.environ.get("GITHUB_TOKEN", ""))
    ap.add_argument("--repo", default="hurrybobo205-blip/ygo-pack-viewer")
    ap.add_argument("--tag", required=True)
    ap.add_argument("--name", default="")
    ap.add_argument("--notes", default="CHANGELOG.md")
    ap.add_argument("--apk", required=True)
    ap.add_argument("--asset-name", default="")
    args = ap.parse_args()

    if not args.token:
        print("缺少 --token")
        return 2
    if not os.path.exists(args.apk):
        print("APK 不存在:", args.apk)
        return 2

    data = open(args.apk, "rb").read()
    sha = hashlib.sha256(data).hexdigest()
    body = notes_for(args.tag, args.notes).rstrip() + "\n\nSHA256: " + sha
    title = args.name or ("YGO 卡包查询器 " + args.tag)

    st, rel = call("POST", f"{API}/repos/{args.repo}/releases", args.token, {
        "tag_name": args.tag, "name": title, "body": body,
        "draft": False, "prerelease": False,
    })
    if st == 422:
        st2, rel = call("GET", f"{API}/repos/{args.repo}/releases/tags/{args.tag}", args.token)
        if st2 != 200:
            print("Release 创建失败:", st, rel)
            return 3
        print("Release 已存在，更新资产")
        call("PATCH", f"{API}/repos/{args.repo}/releases/{rid}", args.token, {"body": body, "name": title})
    elif st != 201:
        print("Release 创建失败:", st, rel)
        return 3
    else:
        print("已创建 Release:", rel.get("html_url"))

    rid = rel["id"]
    asset_name = args.asset_name or ("ygo-pack-viewer-" + args.tag.lstrip("v") + ".apk")
    # 同名资产先删掉，方便重复发布
    st, assets = call("GET", f"{API}/repos/{args.repo}/releases/{rid}/assets", args.token)
    if st == 200 and isinstance(assets, list):
        for a in assets:
            if a.get("name") == asset_name or a.get("name", "").lower().endswith(".apk"):
                call("DELETE", f"{API}/repos/{args.repo}/releases/assets/{a['id']}", args.token)
                print("删除旧资产:", asset_name)

    url = (f"{UPLOAD}/repos/{args.repo}/releases/{rid}/assets?name="
           + urllib.parse.quote(asset_name))
    st, res = call("POST", url, args.token, raw=data, ctype="application/vnd.android.package-archive")
    if st in (200, 201):
        print("已上传:", res.get("name"), round(res.get("size", 0) / 1048576, 2), "MB")
        print("下载地址:", res.get("browser_download_url"))
    else:
        print("上传失败:", st, res)
        return 4
    print("Release 页面:", rel.get("html_url"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
