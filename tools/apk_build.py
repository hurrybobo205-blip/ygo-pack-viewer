"""用 build-tools + platform 直接编译一个最小 WebView APK（不需要 Gradle）。

前提：apk_fetch_sdk.py 已下载并解压 build-tools 与 platform。
"""
import glob
import os
import shutil
import subprocess
import sys
import zipfile

BASE = os.environ.get("YGO_ANDROID_BUILD", os.path.join(ROOT, "android-sdk"))
APP = os.path.join(ROOT, "android")
OUT = os.path.join(APP, "build")
ROOT = os.path.dirname(P)
JAVA_HOME = os.environ.get("JAVA_HOME", r"C:\Program Files\Java\jdk-20")
JAVA = os.path.join(JAVA_HOME, "bin", "java.exe")
JAVAC = os.path.join(JAVA_HOME, "bin", "javac.exe")
KEYTOOL = os.path.join(JAVA_HOME, "bin", "keytool.exe")


def find(pattern):
    hits = glob.glob(os.path.join(BASE, pattern), recursive=True)
    return hits[0] if hits else None


AAPT2 = find("**/aapt2.exe")
ZIPALIGN = find("**/zipalign.exe")
D8 = find("**/d8.bat")
APKSIGNER = find("**/apksigner.bat")
ANDROID_JAR = find("**/platforms/**/android.jar") or find("**/android.jar")

for name, val in [("aapt2", AAPT2), ("zipalign", ZIPALIGN), ("d8", D8),
                  ("apksigner", APKSIGNER), ("android.jar", ANDROID_JAR)]:
    print(f"{name}: {val}")
    if not val:
        sys.exit(f"缺少 {name}，请先运行 apk_fetch_sdk.py")


def run(cmd, cwd=None):
    print(">", " ".join(cmd))
    r = subprocess.run(cmd, cwd=cwd)
    if r.returncode != 0:
        sys.exit(f"命令失败（{r.returncode}）")


def make_icon():
    from PIL import Image, ImageDraw, ImageFont
    w = 512
    img = Image.new("RGBA", (w, w), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    # 圆角深蓝底 + 金色边框
    d.rounded_rectangle([8, 8, w - 8, w - 8], radius=96, fill=(22, 35, 61, 255), outline=(201, 154, 46, 255), width=12)
    try:
        font = ImageFont.truetype(r"C:\Windows\Fonts\arialbd.ttf", 190)
    except Exception:
        font = ImageFont.load_default()
    text = "YGO"
    box = d.textbbox((0, 0), text, font=font)
    tw, th = box[2] - box[0], box[3] - box[1]
    d.text(((w - tw) / 2 - box[0], (w - th) / 2 - box[1] - 10), text, font=font, fill=(240, 201, 106, 255))
    try:
        f2 = ImageFont.truetype(r"C:\Windows\Fonts\msyh.ttc", 44)
    except Exception:
        f2 = ImageFont.load_default()
    sub = "卡包查询"
    b2 = d.textbbox((0, 0), sub, font=f2)
    d.text(((w - (b2[2] - b2[0])) / 2 - b2[0], w - 150), sub, font=f2, fill=(200, 214, 236, 255))
    os.makedirs(os.path.join(APP, "res", "drawable"), exist_ok=True)
    img.save(os.path.join(APP, "res", "drawable", "icon.png"))


def main():
    os.makedirs(OUT, exist_ok=True)
    for d in ("res_zip", "classes", "dex"):
        shutil.rmtree(os.path.join(OUT, d), ignore_errors=True)
        os.makedirs(os.path.join(OUT, d), exist_ok=True)

    # 1) 图标 + 页面资源
    make_icon()
    os.makedirs(os.path.join(APP, "assets"), exist_ok=True)
    src_html = os.path.join(ROOT, "游戏王卡包查询器-手机版.html")
    shutil.copyfile(src_html, os.path.join(APP, "assets", "index.html"))
    print("assets/index.html:", round(os.path.getsize(os.path.join(APP, "assets", "index.html")) / 1048576, 2), "MB")

    # 2) 编译资源
    res_zip = os.path.join(OUT, "res.zip")
    run([AAPT2, "compile", "--dir", os.path.join(APP, "res"), "-o", res_zip])

    # 3) 链接成 base.apk（含 assets）
    base_apk = os.path.join(OUT, "base.apk")
    run([AAPT2, "link", "-o", base_apk, "-I", ANDROID_JAR,
         "--manifest", os.path.join(APP, "AndroidManifest.xml"),
         "-R", res_zip, "-A", os.path.join(APP, "assets"),
         "--auto-add-overlay", "--min-sdk-version", "21", "--target-sdk-version", "34"])

    # 4) 编译 Java
    classes = os.path.join(OUT, "classes")
    run([JAVAC, "-encoding", "UTF-8", "-source", "8", "-target", "8",
         "-classpath", ANDROID_JAR, "-d", classes,
         ] + [os.path.join(APP, "java", "com", "ygo", "packviewer", f)
              for f in sorted(os.listdir(os.path.join(APP, "java", "com", "ygo", "packviewer")))
              if f.endswith(".java")])

    # 5) dex（要包含内部类，例如 MainActivity）
    dex_dir = os.path.join(OUT, "dex")
    class_files = []
    for root, _dirs, files in os.walk(classes):
        for fn in files:
            if fn.endswith(".class"):
                class_files.append(os.path.join(root, fn))
    print("dex classes:", [os.path.basename(x) for x in class_files])
    run([D8, "--min-api", "21", "--lib", ANDROID_JAR, "--output", dex_dir] + class_files)

    # 6) 把 classes.dex 塞进 apk
    unsigned = os.path.join(OUT, "unsigned.apk")
    shutil.copyfile(base_apk, unsigned)
    with zipfile.ZipFile(unsigned, "a", zipfile.ZIP_DEFLATED) as z:
        z.write(os.path.join(dex_dir, "classes.dex"), "classes.dex")

    # 7) 对齐
    aligned = os.path.join(OUT, "aligned.apk")
    run([ZIPALIGN, "-f", "-p", "4", unsigned, aligned])

    # 8) 调试签名
    ks = os.path.join(OUT, "debug.keystore")
    if not os.path.exists(ks):
        run([KEYTOOL, "-genkeypair", "-v", "-keystore", ks, "-storepass", "android",
             "-keypass", "android", "-alias", "androiddebugkey", "-keyalg", "RSA",
             "-keysize", "2048", "-validity", "10000",
             "-dname", "CN=Android Debug,O=Android,C=US"])

    final = os.path.join(OUT, "YGO-PackViewer.apk")
    run([APKSIGNER, "sign", "--ks", ks, "--ks-pass", "pass:android",
         "--key-pass", "pass:android", "--out", final, aligned])

    run([APKSIGNER, "verify", "--print-certs", final])

    target = os.path.join(ROOT, "游戏王卡包查询器.apk")
    shutil.copyfile(final, target)
    print("\nAPK:", target, round(os.path.getsize(target) / 1048576, 2), "MB")


if __name__ == "__main__":
    main()
