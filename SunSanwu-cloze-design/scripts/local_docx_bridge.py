#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""本机适配：替代未安装的 html-to-docx 技能（2026-11-22）。

原链：expand_spans.py → html2docx.py（均在 ~/.workbuddy/skills/html-to-docx/scripts/）
本机：paperevaluation/scripts/prep.py + html2docx.py，实测 A4、小四宋体、
上下 2.54cm／左右 3.18cm，与本技能 docx_post.py 的列宽后处理兼容。

用法：
  python local_docx_bridge.py expand <in.html> <out.html>
  python local_docx_bridge.py docx  <in.html> <out.docx>
"""
import os
import subprocess
import sys

PE = os.path.expanduser("~/.workbuddy/skills/paperevaluation/scripts")
PY = sys.executable


def run(cmd):
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        sys.stderr.write((r.stdout or "") + (r.stderr or ""))
        sys.exit(r.returncode)


def expand(src, dst):
    """prep.py 输出固定为 <原名>_prep.html，这里搬到调用方指定的 dst。"""
    run([PY, os.path.join(PE, "prep.py"), src])
    prep = src.replace(".html", "_prep.html")
    if prep != dst:
        if os.path.exists(dst):
            os.remove(dst)
        os.replace(prep, dst)


def to_docx(src, dst):
    run([PY, os.path.join(PE, "html2docx.py"), src, dst])


if __name__ == "__main__":
    mode, src, dst = sys.argv[1], sys.argv[2], sys.argv[3]
    {"expand": expand, "docx": to_docx}[mode](src, dst)
