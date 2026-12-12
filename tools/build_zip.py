#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
打包脚本：生成两个 zip，放在仓库根目录
=====================================

    python tools/build_zip.py            # 两个都打
    python tools/build_zip.py --only full
    python tools/build_zip.py --only server

产物
----
ESP32-Wed.zip         完整版：面板 + 转发器 + Python 库 + 固件示例 + 文档
ESP32-Wed-server.zip  本地服务器版：只留跑起来需要的（面板 + 转发器 + 启动脚本）

两个包都排除 .git、__pycache__、*.zip 自身，避免越打越大。
"""

import argparse
import os
import sys
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

FULL_NAME = "ESP32-Wed.zip"
SERVER_NAME = "ESP32-Wed-server.zip"

# 完整版包含的顶层条目（也可以用 -* 形式）
FULL_ITEMS = [
    "index.html",
    "forward.py",
    "start.bat",
    "启动转发.bat",
    "assets",
    "python",
    "examples",
    "tools",
    ".vscode",
    "README.md",
    "LICENSE",
    ".gitignore",
    ".gitattributes",
    ".nojekyll",
]

# 本地服务器版：解压后双击就能跑，不含板子固件与长文档
SERVER_ITEMS = [
    "index.html",
    "forward.py",
    "start.bat",
    "启动转发.bat",
    "assets",
    "LICENSE",
]

SKIP_DIRS = {".git", "__pycache__", ".idea", "node_modules"}
SKIP_SUFFIX = (".pyc", ".pyo", ".zip", ".DS_Store")

SERVER_README = """\
ESP32-Wed · 本地服务器版
========================

这一包只包含「在电脑上起一个本地服务、用浏览器点按钮控制 ESP32」所需的东西。
不需要联网，不需要 pip install，不需要 git。

一、准备
--------
1. 电脑装 Python 3.7 以上（python.org 下载，安装时勾选 Add Python to PATH）
2. 解压本包到任意文件夹（桌面、D 盘都行，路径带中文也没关系）

二、启动
--------
Windows：双击 start.bat（或 启动转发.bat）
macOS / Linux：终端里执行  python3 forward.py --open

看到这样的横幅就成功了：
    本机打开：http://127.0.0.1:8765/
    手机/平板：http://192.168.x.x:8765/

浏览器会自动打开；没打开就手动访问 http://127.0.0.1:8765/

三、用起来
----------
1. 右上角「＋ 新建按钮」
2. 目标地址填板子的地址，例如 http://192.168.4.1:8080/cmd
3. 发送内容填 on / off 之类，保存
4. 点按钮 —— 日志里出现 200 就说明板子收到了

因为页面和转发器是同一个地址（同源），跨域、HTTPS 混合内容这些坑都不存在。
手机上打开「手机/平板」那行的地址，也能控制同一块板子。

四、常用参数
------------
python forward.py --port 9000              换个端口（默认 8765 被占用时用）
python forward.py --target 192.168.4.1:8080  记住板子地址，可用 /send?msg=on 手测
python forward.py --open                   启动后自动开浏览器

五、接不上怎么办
----------------
1. 先 ping 一下板子：ping 192.168.4.1
2. 确认电脑和板子在同一 WiFi / 网段
3. 确认端口对（串口日志里会打印）
4. 浏览器访问 http://板子IP:端口/status，能看到 JSON 说明板子在线
5. 还不行就看黑窗口里的报错，一般会直接写「连不上设备（Connection refused）」

六、想改页面
------------
index.html 是面板，assets/style.css 是样式，assets/app.js 是逻辑，
都是纯静态文件，改完刷新页面即可，不需要编译。

完整文档（含给板子用的 Python 库、固件示例、ESP32-C3 适配）在 GitHub：
https://github.com/lichenyu27/ESP32-Wed
"""


def _walk(rel_path):
    """展开一个顶层条目，产出相对路径。"""
    abs_path = os.path.join(ROOT, rel_path)
    if not os.path.exists(abs_path):
        print("  ! 跳过不存在的条目：%s" % rel_path)
        return
    if os.path.isfile(abs_path):
        yield rel_path
        return
    for dirpath, dirnames, filenames in os.walk(abs_path):
        dirnames[:] = [d for d in dirnames if d not in SKIP_DIRS]
        for fn in filenames:
            if fn.endswith(SKIP_SUFFIX) or fn in SKIP_DIRS:
                continue
            full = os.path.join(dirpath, fn)
            yield os.path.relpath(full, ROOT)


def build(name, items, extra_text=None):
    out_path = os.path.join(ROOT, name)
    if os.path.exists(out_path):
        os.remove(out_path)

    files = []
    for item in items:
        files.extend(_walk(item))
    files = sorted(set(files))

    with zipfile.ZipFile(out_path, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as zf:
        for rel in files:
            zf.write(os.path.join(ROOT, rel), rel)
        if extra_text:
            # 说明文件用 UTF-8 BOM，Windows 记事本打开不乱码
            zf.writestr("使用说明.txt", "\ufeff" + extra_text)

    size = os.path.getsize(out_path)
    print("  ✓ %-24s %6.1f KB  %d 个文件" % (name, size / 1024.0, len(files) + (1 if extra_text else 0)))
    return out_path


def main():
    ap = argparse.ArgumentParser(description="打包 ESP32-Wed")
    ap.add_argument("--only", choices=["full", "server"], help="只打其中一个")
    args = ap.parse_args()

    print("仓库目录：%s" % ROOT)
    if args.only in (None, "full"):
        build(FULL_NAME, FULL_ITEMS)
    if args.only in (None, "server"):
        build(SERVER_NAME, SERVER_ITEMS, SERVER_README)
    return 0


if __name__ == "__main__":
    sys.exit(main())
