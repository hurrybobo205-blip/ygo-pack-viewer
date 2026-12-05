"""一键刷新：重抓数据并重新生成单文件查询器。

用法：
  python update.py            # 完整更新（含全卡数据）
  python update.py --quick    # 快速更新（7 天内不重复下全卡数据）

需要能访问 ygocdb.com 和 db.yugioh-card.com。
"""
import os
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
CARDS = os.path.join(HERE, "raw", "cards.json")


def cards_fresh(days=7):
    if not os.path.exists(CARDS):
        return False
    return (time.time() - os.path.getmtime(CARDS)) < days * 86400


def main():
    quick = "--quick" in sys.argv
    full_cards = not (quick and cards_fresh())

    steps = [("抓取数据", ["fetch_raw.py"] + ([] if full_cards else ["--catalog-only"])),
             ("解析卡包目录", ["parse_catalog.py"]),
             ("推算 13xx / SPxx 编号", ["build_packlist.py"]),
             ("筛选 TCG 商品", ["build_tcg_list.py"]),
             ("下载官方卡包页（已下载的跳过）", ["fetch_packs.py"]),
             ("解析卡表", ["parse_packs.py"]),
             ("抓取官方新闻（6 小时内不重复）", ["build_news.py"]),
             ("合并卡牌信息", ["build_data.py"]),
             ("生成 HTML", ["build_html.py"])]

    for i, (label, argv) in enumerate(steps, 1):
        print(f"\n=== [{i}/{len(steps)}] {label} ===", flush=True)
        r = subprocess.run([sys.executable, os.path.join(HERE, argv[0])] + argv[1:])
        if r.returncode != 0:
            if argv[0] == "build_news.py":
                print("新闻抓取失败，跳过（不影响其他数据）")
                continue
            print(f"失败：{argv[0]}（退出码 {r.returncode}）")
            return r.returncode
    print("\n完成：游戏王卡包查询器.html 已更新")
    return 0


if __name__ == "__main__":
    sys.exit(main())
