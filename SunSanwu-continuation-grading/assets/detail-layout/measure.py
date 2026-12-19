# -*- coding: utf-8 -*-
"""实测校样的真实分页：Edge 打印成 PDF → 读页数与每页底部余量 → 导出位图

用法：python3 measure.py [html] [pdf]
判据：页数对不对、每页正文最低点与版心下沿（PAGE_H - PAD）还剩多少 mm。
余量 < 3mm 说明贴边，可能被 Word 断行差异顶到下一页。
"""
import os
import subprocess
import sys

import layout as L
import pymupdf as fitz

HTML = sys.argv[1] if len(sys.argv) > 1 else "校样.html"
import tempfile
PDF = sys.argv[2] if len(sys.argv) > 2 else os.path.join(tempfile.gettempdir(), "measure.pdf")
EDGE = r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"
if not os.path.exists(EDGE):
    EDGE = r"C:\Program Files\Microsoft\Edge\Application\msedge.exe"

BOTTOM = L.PAGE_H - L.PAD          # 版心下沿 mm

if os.path.exists(PDF):
    os.remove(PDF)

# 必须用独立 user-data-dir：借用默认 profile 会和用户正在用的 Edge 抢锁，
# 表现为 SIGTRAP（exit 133），而且会去动 Edge 的 Crashpad/缓存文件。
import tempfile
PROFILE = os.path.join(tempfile.gettempdir(), "edge-measure-profile")

subprocess.run([EDGE, "--headless=new", "--disable-gpu", "--no-pdf-header-footer",
                "--no-first-run", "--no-default-browser-check",
                "--user-data-dir=%s" % PROFILE,
                "--print-to-pdf=%s" % PDF, "file://" + os.path.abspath(HTML)],
               stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=True)

doc = fitz.open(PDF)
print("页数 %d（A4 %.0f×%.0f pt）" % (doc.page_count, doc[0].rect.width, doc[0].rect.height))
print("版心下沿 %.0f mm" % BOTTOM)

for i, pg in enumerate(doc):
    blocks = [b for b in pg.get_text("blocks") if b[3] < pg.rect.height - 1]
    if not blocks:
        print("第%d页 空" % (i + 1))
        continue
    ys = [b[3] for b in blocks]
    last = sorted(blocks, key=lambda b: b[3])[-1]
    bottom_mm = max(ys) / 72 * 25.4
    print("第%d页  正文底 %.1f mm  余量 %.1f mm  末块 %r"
          % (i + 1, bottom_mm, BOTTOM - bottom_mm, last[4][:40].replace("\n", " ")))
    png = "/tmp/dp%d.png" % (i + 1)
    pg.get_pixmap(dpi=170).save(png)
    print("   →", png)

print("\nWord 与 Chromium 断行有差异，余量低于 3mm 时建议收 1–2pt 行距或减一处段前距。")
