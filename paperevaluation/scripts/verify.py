#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
verify.py —— HTML ↔ DOCX 转换自检（零丢字 / 字体 / 页面 / 表格数）

用法：
  python verify.py <源HTML> <输出docx> [<源HTML2> <输出docx2> ...]
  不带参数时：自动配对当前目录下 *_prep.html 与同名 .docx

判据（任一不满足即 FAIL）：
  1. 删空白版差 == 0（多/少只允许列表自动编号造成的极小差异，>0.5% 即报警）
  2. 非宋体 run 数 == 0
  3. 页面 A4（21.0 x 29.7 cm）
  4. HTML 表格数 == DOCX 表格数
"""
import os, sys, re, glob, difflib
from bs4 import BeautifulSoup
from docx import Document
from docx.table import Table
from docx.text.paragraph import Paragraph
from docx.oxml.ns import qn

norm = lambda s: re.sub(r"\s+", " ", s.replace("\u200b", "").replace("\ufeff", "")).strip()
dens = lambda s: re.sub(r"\s+", "", s)

# docx 侧会多出列表项目符号与自动编号，比对前两侧一并剔除
def strip_marks(s):
    s = s.replace("·", "").replace("•", "").replace("●", "").replace("‣", "")
    s = re.sub(r"(?<![\d.])\d{1,2}[.)、](?![\d])", "", s)
    return s


def blocks(doc):
    for ch in doc.element.body.iterchildren():
        if ch.tag.endswith("}p"):
            yield Paragraph(ch, doc)
        elif ch.tag.endswith("}tbl"):
            yield Table(ch, doc)


def pairs_from_args(argv):
    if len(argv) >= 2 and len(argv) % 2 == 0:
        return [(argv[i], argv[i + 1]) for i in range(0, len(argv), 2)]
    out = []
    for h in sorted(glob.glob("*_prep.html")):
        stem = h[:-len("_prep.html")]
        d = stem + ".docx"
        if os.path.exists(d):
            out.append((h, d))
    return out


def check(html_f, docx_f):
    soup = BeautifulSoup(open(html_f, encoding="utf-8").read(), "html.parser")
    for t in soup.find_all(["title", "style", "script"]):
        t.decompose()
    for br in soup.find_all("br"):
        br.replace_with(" ")
    h = norm(soup.get_text(""))
    hd = dens(soup.get_text(""))

    doc = Document(docx_f)
    parts = []
    for b in blocks(doc):
        if isinstance(b, Paragraph):
            parts.append(b.text)
        else:
            for r in b.rows:
                for c in r.cells:
                    parts.append(c.text)
    d = norm("".join(parts))
    dd = dens("".join(parts))

    sm = difflib.SequenceMatcher(None, h, d, autojunk=False)
    lost = len(h) - sum(b.size for b in sm.get_matching_blocks())
    # 真实丢字：HTML 有而 DOCX 无的「非空白」字符数（空白差异不算丢字）
    real_lost = sum(len(h[i1:i2].strip()) for tag, i1, i2, _, _ in sm.get_opcodes()
                    if tag in ("delete", "replace"))
    hd2, dd2 = strip_marks(hd), strip_marks(dd)
    gap = len(hd2) - len(dd2)
    lost_rate = real_lost / max(1, len(h))
    gap_rate = abs(gap) / max(1, len(hd2))

    bad_font = 0
    for p in doc.paragraphs:
        for r in p.runs:
            rPr = r._element.find(qn("w:rPr"))
            if rPr is None:
                continue
            rf = rPr.find(qn("w:rFonts"))
            if rf is None or rf.get(qn("w:eastAsia")) != "宋体":
                bad_font += 1

    sec = doc.sections[0]
    w_cm, h_cm = sec.page_width.cm, sec.page_height.cm
    a4 = abs(w_cm - 21.0) < 0.3 and abs(h_cm - 29.7) < 0.3
    tbl_ok = len(soup.find_all("table")) == len(doc.tables)

    ok = (real_lost == 0) and (gap_rate <= 0.005) and bad_font == 0 and a4 and tbl_ok
    print("[%s] %s" % ("PASS" if ok else "FAIL", os.path.basename(docx_f)))
    print("     HTML %d 字 / DOCX %d 字 | 真实丢字 %d | 删空白版差（已剔列表符号）%d（%.3f%%）"
          % (len(h), len(d), real_lost, gap, gap_rate * 100))
    print("     非宋体 run %d | A4 %s（%.1f x %.1f cm）| 表格 %d vs %d | 段落 %d"
          % (bad_font, "是" if a4 else "否", w_cm, h_cm,
             len(soup.find_all("table")), len(doc.tables), len(doc.paragraphs)))
    if real_lost:
        for tag, i1, i2, _, _ in sm.get_opcodes():
            if tag in ("delete", "replace") and i2 > i1 and h[i1:i2].strip():
                print("     [HTML 有而 DOCX 无] %s" % h[i1:i2][:120])
    if gap_rate > 0.005:
        sm2 = difflib.SequenceMatcher(None, hd2, dd2, autojunk=False)
        for tag, i1, i2, j1, j2 in sm2.get_opcodes():
            if tag in ("delete", "replace") and i2 > i1:
                print("     [HTML 有而 DOCX 无] %s" % hd2[i1:i2][:120])
            if tag in ("insert", "replace") and j2 > j1:
                print("     [DOCX 多出] %s" % dd2[j1:j2][:120])
    return ok


if __name__ == "__main__":
    pairs = pairs_from_args(sys.argv[1:])
    if not pairs:
        sys.exit("用法：python verify.py <源HTML> <输出docx> [更多成对参数]；或把 *_prep.html 与同名 .docx 放在当前目录")
    all_ok = all(check(a, b) for a, b in pairs)
    print("\n总判定：%s" % ("全部通过" if all_ok else "存在失败项，需修复后重新转换"))
    sys.exit(0 if all_ok else 1)
