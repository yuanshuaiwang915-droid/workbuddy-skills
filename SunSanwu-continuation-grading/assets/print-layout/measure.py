# -*- coding: utf-8 -*-
"""实测版面：校样 → PDF → 量「正文底部到版心下沿还剩多少毫米」

为什么不用 Word 导 PDF：沙箱拦 Automation（-10004），改用 Edge 打印。
校样与 docx 共用 layout.py，所以字阶/行距/列宽一致；剩下的差异只有
Word 与 Chrome 的断行算法，量出来的余量要留 5mm 以上保险。

用法：python3 measure.py            # 量并出图到 /tmp/p1.png /tmp/p2.png
      python3 measure.py --png 校样  # 另存校样截图到当前目录
"""
import subprocess
import sys

import pymupdf as fitz

import os
import tempfile
EDGE = r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"
if not os.path.exists(EDGE):
    EDGE = r"C:\Program Files\Microsoft\Edge\Application\msedge.exe"
_TMP = tempfile.gettempdir()
PROOF = os.path.join(_TMP, "_proof.html")
PDF = os.path.join(_TMP, "_proof.pdf")
FLOOR_PT = 800          # 页脚之外的分界（页脚绝对定位在底部）


def make_proof():
    s = open("校样.html", encoding="utf-8").read()
    s = s.replace(".pg{width:210mm;height:297mm;", ".pg{width:210mm;min-height:297mm;")
    s = s.replace("page-break-after:always;overflow:hidden;}",
                  "page-break-after:always;overflow:visible;}")
    s = s.replace("</style>", "@page{size:210mm 297mm;margin:0}\n</style>")
    open(PROOF, "w", encoding="utf-8").write(s)


def run():
    make_proof()
    subprocess.run([EDGE, "--headless=new", "--disable-gpu", "--no-pdf-header-footer",
                    "--print-to-pdf=" + PDF, "file://" + PROOF],
                   check=True, capture_output=True)
    doc = fitz.open(PDF)
    print("页数 %d" % doc.page_count)
    ok = doc.page_count == 2
    for i, pg in enumerate(doc):
        blocks = [b for b in pg.get_text("blocks") if b[3] < FLOOR_PT]
        bottom = max(b[3] for b in blocks) / 72 * 25.4
        left = 277.0 - bottom
        print("第 %d 页  正文底 %.1f mm ／ 余量 %.1f mm%s"
              % (i + 1, bottom, left, "  ← 溢出" if left < 0 else ""))
        if left < 0:
            ok = False
        pg.get_pixmap(dpi=170).save("/tmp/p%d.png" % (i + 1))
    return ok


if __name__ == "__main__":
    sys.exit(0 if run() else 1)
