"""本机查看器服务：提供桌面页 + /proxy 转发（绕过浏览器跨域）。"""
import http.server
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from serve import Handler  # noqa: E402

PORT = 8766


def main():
    http.server.ThreadingHTTPServer(("127.0.0.1", PORT), Handler).serve_forever()


if __name__ == "__main__":
    main()
