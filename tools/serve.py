"""在本机起一个局域网服务器，手机连同一个 Wi-Fi 直接打开最新版手机页面。

用法： python serve.py
（会自动先更新一次数据，再用 8765 端口提供服务）
"""
import http.server
import os
import socket
import subprocess
import sys
import urllib.parse
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
PORT = 8765
NAME = "游戏王卡包查询器-手机版.html"


class Handler(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=ROOT, **kwargs)

    def end_headers(self):
        # 不让手机缓存，保证每次打开都是最新；允许 App 跨域拉数据
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Cache-Control", "no-store, max-age=0")
        super().end_headers()

    def log_message(self, *args):
        pass

    PROXY_ALLOW = ("yugioh-wiki.net", "ygocdb.com", "db.yugioh-card.com", "cdn.233.momobako.com")

    def do_GET(self):
        if self.path.startswith("/proxy?"):
            self.handle_proxy()
            return
        super().do_GET()

    def handle_proxy(self):
        qs = urllib.parse.parse_qs(urllib.parse.urlparse(self.path).query)
        url = (qs.get("url") or [""])[0]
        host = urllib.parse.urlparse(url).hostname or ""
        allowed = any(host == a or host.endswith("." + a) for a in self.PROXY_ALLOW)
        if not url.startswith("http") or not allowed:
            self.send_error(403, "host not allowed")
            return
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"})
            with urllib.request.urlopen(req, timeout=25) as r:
                body = r.read()
                ctype = r.headers.get("Content-Type", "text/html; charset=utf-8")
            self.send_response(200)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
        except Exception as e:
            self.send_error(502, "fetch failed: %s" % e)


def lan_ip():
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(("8.8.8.8", 80))
        return s.getsockname()[0]
    except Exception:
        return "127.0.0.1"
    finally:
        s.close()


def main():
    if "--no-update" not in sys.argv:
        print("先更新数据 …")
        subprocess.run([sys.executable, os.path.join(HERE, "update.py"), "--quick"])

    ip = lan_ip()
    path = urllib.parse.quote("/" + NAME)
    print("\n手机和电脑连同一个 Wi-Fi，用手机浏览器打开：")
    print(f"  http://{ip}:{PORT}{path}")
    print(f"电脑本机： http://127.0.0.1:{PORT}{path}")
    print(f"\n在 App 的「更新」里填这个地址： {ip}:{PORT}")
    print("（手机和电脑要在同一个 Wi-Fi；Windows 防火墙弹窗要点允许）")
    print("按 Ctrl+C 停止\n")
    http.server.ThreadingHTTPServer(("0.0.0.0", PORT), Handler).serve_forever()


if __name__ == "__main__":
    main()
