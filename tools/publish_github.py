"""把 repo/ 目录发布到 GitHub（用 Personal Access Token，走 REST API，不需要 git）。

用法：
  python publish_github.py --token ghp_xxx --name ygo-pack-viewer --public
  python publish_github.py --token ghp_xxx --name ygo-pack-viewer --private
  python publish_github.py --name ygo-pack-viewer --dry-run
"""
import argparse
import base64
import json
import os
import sys
import urllib.error
import urllib.parse
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)          # repo 目录
API = "https://api.github.com"
SKIP_DIRS = {".git", "__pycache__"}
SKIP_EXT = {".pyc"}


def call(method, url, token, payload=None):
    data = json.dumps(payload).encode("utf-8") if payload is not None else None
    headers = {
        "Authorization": "Bearer " + token,
        "Accept": "application/vnd.github+json",
        "User-Agent": "ygo-pack-viewer-publisher",
        "X-GitHub-Api-Version": "2022-11-28",
    }
    if data:
        headers["Content-Type"] = "application/json"
    req = urllib.request.Request(url, data=data, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=40) as r:
            body = r.read().decode("utf-8")
            return r.status, (json.loads(body) if body.strip() else {})
    except urllib.error.HTTPError as e:
        body = e.read().decode("utf-8", "replace")
        return e.code, body


def collect(root):
    out = []
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = [d for d in dirnames if d not in SKIP_DIRS]
        for fn in filenames:
            if os.path.splitext(fn)[1].lower() in SKIP_EXT:
                continue
            full = os.path.join(dirpath, fn)
            rel = os.path.relpath(full, root).replace("\\", "/")
            out.append((rel, full))
    return sorted(out)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--token", default=os.environ.get("GITHUB_TOKEN", ""))
    ap.add_argument("--name", default="ygo-pack-viewer")
    ap.add_argument("--private", action="store_true")
    ap.add_argument("--desc", default="遊戯王 OCG/TCG 卡包查询器：按标号查卡包、单卡查询、自动更新数据")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    files = collect(ROOT)
    print(f"待上传 {len(files)} 个文件：")
    for rel, full in files:
        print(f"  {os.path.getsize(full):>8,}  {rel}")
    if args.dry_run:
        return 0

    if not args.token:
        print("\n缺少 token：请先在 GitHub 生成 Personal Access Token（勾 repo 权限）")
        return 2

    st, me = call("GET", API + "/user", args.token)
    if st != 200:
        print("token 校验失败:", st, me)
        return 2
    owner = me["login"]
    print("\n登录身份:", owner)

    st, repo = call("POST", API + "/user/repos", args.token, {
        "name": args.name, "private": bool(args.private), "description": args.desc,
        "has_issues": True, "has_wiki": False, "auto_init": False,
    })
    if st == 201:
        print("已创建仓库:", repo["html_url"])
    elif st == 422:
        print("仓库已存在，直接更新内容")
    else:
        print("创建仓库失败:", st, repo)
        return 3

    ok = fail = 0
    for rel, full in files:
        with open(full, "rb") as f:
            content = base64.b64encode(f.read()).decode("ascii")
        url = f"{API}/repos/{owner}/{args.name}/contents/{urllib.parse.quote(rel)}"
        sha = None
        st, cur = call("GET", url, args.token)
        if st == 200 and isinstance(cur, dict):
            sha = cur.get("sha")
        payload = {"message": f"update {rel}" if sha else f"add {rel}", "content": content}
        if sha:
            payload["sha"] = sha
        st, res = call("PUT", url, args.token, payload)
        if st in (200, 201):
            ok += 1
            print("  ok  ", rel)
        else:
            fail += 1
            print("  FAIL", rel, st, res)
    print(f"\n完成：{ok} 成功 / {fail} 失败")
    print("仓库地址： https://github.com/%s/%s" % (owner, args.name))
    return 0 if fail == 0 else 4


if __name__ == "__main__":
    sys.exit(main())
