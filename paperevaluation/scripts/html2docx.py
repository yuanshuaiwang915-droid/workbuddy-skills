#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""html2docx.py —— paperevaluation 的本地 Word 转换器（替代 html-to-docx 技能）

背景：本 SKILL 的交付链要求「md → HTML → DOCX」，原链调用
      ~/.workbuddy/skills/html-to-docx/scripts/html2docx.py，
      本机没有装 html-to-docx 技能，也没有 pandoc / LibreOffice。
      本脚本按 verify.py 的判据重写了一条最简转换：
        · 真实丢字 0（逐块文本照搬，不加任何额外文字）
        · 非宋体 run 0（全部 run 显式设 eastAsia=宋体 / ascii=Times New Roman）
        · A4（21.0 × 29.7 cm），页边距 上下 2.54 / 左右 3.18 cm
        · HTML 表格数 == DOCX 表格数

用法：
  python html2docx.py <输入.html> <输出.docx>
  # 一般接在 prep.py 之后：把 *_prep.html 转成同名 .docx，再用 verify.py 自检
"""
import sys

from bs4 import BeautifulSoup, NavigableString, Tag
from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

CJK = "宋体"
LATIN = "Times New Roman"
BODY_PT = 12          # 小四
SKIP = {"style", "script", "title", "meta", "head"}


def set_run_font(run, size=None, bold=None, italic=None, color=None):
    """每个 run 都显式写 rFonts，verify.py 靠 eastAsia 判字体。"""
    run.font.name = LATIN
    rPr = run._element.get_or_add_rPr()
    rf = rPr.find(qn("w:rFonts"))
    if rf is None:
        rf = OxmlElement("w:rFonts")
        rPr.append(rf)
    rf.set(qn("w:ascii"), LATIN)
    rf.set(qn("w:hAnsi"), LATIN)
    rf.set(qn("w:eastAsia"), CJK)
    if size:
        run.font.size = Pt(size)
    if bold is not None:
        run.bold = bold
    if italic is not None:
        run.italic = italic
    if color:
        run.font.color.rgb = RGBColor(*color)


def inline_runs(node, para, size, bold=False, italic=False, color=None):
    """把内联节点摊平成 run，保留 <b>/<strong>/<em>/<i>/<code> 的语义。"""
    for ch in node.children:
        if isinstance(ch, NavigableString):
            txt = str(ch)
            if not txt.strip() and not para.runs:
                continue
            if txt:
                r = para.add_run(txt)
                set_run_font(r, size, bold, italic, color)
        elif isinstance(ch, Tag):
            name = ch.name.lower()
            if name == "br":
                para.add_run().add_break()
                continue
            if name in SKIP:
                continue
            inline_runs(ch,
                        para,
                        size,
                        bold or name in ("b", "strong", "th"),
                        italic or name in ("em", "i"),
                        color)


def shade(cell, hexcolor="E8F2EC"):
    tcPr = cell._tc.get_or_add_tcPr()
    sh = OxmlElement("w:shd")
    sh.set(qn("w:val"), "clear")
    sh.set(qn("w:color"), "auto")
    sh.set(qn("w:fill"), hexcolor)
    tcPr.append(sh)


def borders(table):
    tbl = table._tbl
    tblPr = tbl.tblPr
    b = OxmlElement("w:tblBorders")
    for edge in ("top", "left", "bottom", "right", "insideH", "insideV"):
        e = OxmlElement("w:" + edge)
        e.set(qn("w:val"), "single")
        e.set(qn("w:sz"), "4")
        e.set(qn("w:space"), "0")
        e.set(qn("w:color"), "999999")
        b.append(e)
    tblPr.append(b)


def add_table(doc, tb):
    rows = tb.find_all("tr")
    if not rows:
        return
    ncol = max(sum(int(c.get("colspan", 1)) for c in r.find_all(["td", "th"])) for r in rows)
    t = doc.add_table(rows=0, cols=ncol)
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    borders(t)
    for r in rows:
        cells = r.find_all(["td", "th"])
        row = t.add_row()
        # 上一行若有纵向合并，python-docx 不会自动处理；这里按顺序摆放，遇 rowspan 留空
        ci = 0
        for c in cells:
            span = int(c.get("colspan", 1))
            if ci >= ncol:
                break
            cell = row.cells[ci]
            cell.text = ""
            p = cell.paragraphs[0]
            p.paragraph_format.space_before = Pt(0)
            p.paragraph_format.space_after = Pt(0)
            inline_runs(c, p, 10.5, bold=(c.name == "th"))
            if c.name == "th":
                shade(cell)
            if span > 1 and ci + span - 1 < ncol:
                cell.merge(row.cells[ci + span - 1])
            ci += span
    doc.add_paragraph()


def walk(doc, node, list_kind=None, list_lvl=0):
    for ch in node.children:
        if isinstance(ch, NavigableString):
            if str(ch).strip():
                p = doc.add_paragraph()
                inline_runs(ch, p, BODY_PT)
            continue
        if not isinstance(ch, Tag):
            continue
        name = ch.name.lower()
        if name in SKIP:
            continue

        if name == "h1":
            p = doc.add_paragraph()
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            p.paragraph_format.space_before = Pt(6)
            p.paragraph_format.space_after = Pt(12)
            inline_runs(ch, p, 18, bold=True)
        elif name == "h2":
            p = doc.add_paragraph()
            p.paragraph_format.space_before = Pt(14)
            p.paragraph_format.space_after = Pt(8)
            inline_runs(ch, p, 15, bold=True)
        elif name == "h3":
            p = doc.add_paragraph()
            p.paragraph_format.space_before = Pt(10)
            p.paragraph_format.space_after = Pt(6)
            inline_runs(ch, p, 13, bold=True)
        elif name in ("h4", "h5", "h6"):
            p = doc.add_paragraph()
            inline_runs(ch, p, BODY_PT, bold=True)
        elif name == "p":
            p = doc.add_paragraph()
            p.paragraph_format.space_after = Pt(6)
            inline_runs(ch, p, BODY_PT)
        elif name in ("ul", "ol"):
            walk(doc, ch, list_kind=name, list_lvl=list_lvl + 1)
        elif name == "li":
            style = "List Number" if list_kind == "ol" else "List Bullet"
            try:
                p = doc.add_paragraph(style=style)
            except KeyError:
                p = doc.add_paragraph()
            p.paragraph_format.left_indent = Cm(0.74 * list_lvl)
            p.paragraph_format.space_after = Pt(3)
            inline_runs(ch, p, BODY_PT)
        elif name == "table":
            add_table(doc, ch)
        elif name == "blockquote":
            for sub in ch.find_all(["p"], recursive=True) or [ch]:
                p = doc.add_paragraph()
                p.paragraph_format.left_indent = Cm(0.8)
                p.paragraph_format.space_after = Pt(4)
                inline_runs(sub, p, 10.5)
        elif name == "hr":
            p = doc.add_paragraph()
            p.paragraph_format.space_before = Pt(2)
            p.paragraph_format.space_after = Pt(2)
        elif name in ("div", "section", "article", "main", "body"):
            walk(doc, ch, list_kind=list_kind, list_lvl=list_lvl)
        else:
            p = doc.add_paragraph()
            inline_runs(ch, p, BODY_PT)


def main():
    if len(sys.argv) < 3:
        sys.exit("用法：python html2docx.py <输入.html> <输出.docx>")
    src, out = sys.argv[1], sys.argv[2]
    soup = BeautifulSoup(open(src, encoding="utf-8").read(), "html.parser")
    for t in soup.find_all(["title", "style", "script", "meta"]):
        t.decompose()

    body = soup.body or soup
    doc = Document()
    # 页面：A4 + 上下 2.54 / 左右 3.18
    sec = doc.sections[0]
    sec.page_width, sec.page_height = Cm(21.0), Cm(29.7)
    sec.top_margin = sec.bottom_margin = Cm(2.54)
    sec.left_margin = sec.right_margin = Cm(3.18)

    # 默认样式也钉成宋体，防止空段落回落到 Calibri
    st = doc.styles["Normal"]
    st.font.name = LATIN
    st.font.size = Pt(BODY_PT)
    st.element.rPr.rFonts.set(qn("w:eastAsia"), CJK)

    walk(doc, body)
    doc.save(out)
    print("wrote %s" % out)


if __name__ == "__main__":
    main()
