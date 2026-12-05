"""用默认浏览器打开查询器。

桌面页通过本机 8766 端口提供，页面里的 /proxy 接口可以把维基等站点的内容
转发进来（浏览器直接请求会被跨域拦掉，所以必须走这个本地服务）。
"""
import os
import subprocess
import sys
import time
import urllib.parse
import urllib.request
import webbrowser

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
NAME = "游戏王卡包查询器.html"
PORT = 8766
URL = "http://127.0.0.1:%d/%s" % (PORT, urllib.parse.quote(NAME))


def up():
    try:
        with urllib.request.urlopen("http://127.0.0.1:%d/" % PORT, timeout=0.6):
            return True
    except Exception:
        return False


def main():
    if not os.path.exists(os.path.join(ROOT, NAME)):
        print("viewer not found:", NAME)
        return
    if not up():
        flags = getattr(subprocess, "DETACHED_PROCESS", 0) | getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0)
        subprocess.Popen([sys.executable, os.path.join(HERE, "viewer_server.py")],
                         creationflags=flags, close_fds=True)
        for _ in range(50):
            if up():
                break
            time.sleep(0.1)
    if up():
        webbrowser.open(URL)
    else:
        print("本地服务没起来，直接打开文件")
        os.startfile(os.path.join(ROOT, NAME))  # noqa: S606


if __name__ == "__main__":
    main()
