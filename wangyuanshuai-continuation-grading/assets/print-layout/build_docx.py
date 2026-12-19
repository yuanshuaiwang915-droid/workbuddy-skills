# -*- coding: utf-8 -*-
"""按 sample_data.py 生成两页 A4 的 Word 批改单（黑白打印友好）

版面：A4 210×297，四边各 20mm，版心 170×257mm
  第 1 页  抬头 → 一、评分维度 → 二、错句清单
  第 2 页  三、全文润色（原文 → 润色稿 → 改动对照）

全部字号/行距/列宽在 layout.py，勿在本文件硬编码。
"""
import sys

from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_UNDERLINE
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Mm, Pt, RGBColor

import layout as L
from sample_data import D, parse

OUT = sys.argv[1] if len(sys.argv) > 1 else "sample.docx"

CN = "宋体"
EN = "Times New Roman"
CIRC = "①②③④⑤⑥⑦⑧⑨⑩⑪⑫"

GRAY_D = (0x22, 0x22, 0x22)   # 深灰（副信息）
GRAY_M = (0x44, 0x44, 0x44)   # 中灰
GRAY_L = (0x5A, 0x5A, 0x5A)   # 浅灰（原文）


# ────────────────────────── 低层工具 ──────────────────────────
def set_run(r, size, bold=False, italic=False, color=None, cn=CN, en=EN):
    r.font.size = Pt(size)
    r.font.bold = bold
    r.font.italic = italic
    r.font.name = en
    rPr = r._element.get_or_add_rPr()
    rf = rPr.find(qn("w:rFonts"))
    if rf is None:
        rf = OxmlElement("w:rFonts")
        rPr.append(rf)
    rf.set(qn("w:ascii"), en)
    rf.set(qn("w:hAnsi"), en)
    rf.set(qn("w:eastAsia"), cn)
    if color:
        r.font.color.rgb = RGBColor(*color)
    return r


def no_autospace(pPr):
    for tag in ("w:autoSpaceDE", "w:autoSpaceDN"):
        e = OxmlElement(tag)
        e.set(qn("w:val"), "0")
        pPr.append(e)


def para(container, space_before=0, space_after=0, line=None,
         align=WD_ALIGN_PARAGRAPH.JUSTIFY, left=0, hang=0, keep=False):
    p = container.add_paragraph()
    pf = p.paragraph_format
    pf.space_before = Pt(space_before)
    pf.space_after = Pt(space_after)
    if line is not None:
        pf.line_spacing = line
    pf.alignment = align
    pf.left_indent = Mm(left)
    if hang:
        pf.first_line_indent = Mm(-hang)
    pf.widow_control = False
    if keep:
        pf.keep_with_next = True
    no_autospace(p._element.get_or_add_pPr())
    return p


def pborder(p, edge="bottom", sz=8, color="000000", space=2):
    pPr = p._element.get_or_add_pPr()
    bdr = pPr.find(qn("w:pBdr"))
    if bdr is None:
        bdr = OxmlElement("w:pBdr")
        pPr.append(bdr)
    e = OxmlElement("w:%s" % edge)
    e.set(qn("w:val"), "single")
    e.set(qn("w:sz"), str(sz))       # 1/8 pt
    e.set(qn("w:space"), str(space))
    e.set(qn("w:color"), color)
    bdr.append(e)


def table_borders(tbl):
    tblPr = tbl._tbl.tblPr
    borders = OxmlElement("w:tblBorders")
    for edge in ("top", "left", "bottom", "right", "insideH", "insideV"):
        e = OxmlElement("w:%s" % edge)
        e.set(qn("w:val"), "none")
        e.set(qn("w:sz"), "0")
        borders.append(e)
    tblPr.append(borders)


def cell_border(cell, edge="bottom", sz=4, color="B4B4B4"):
    tcPr = cell._tc.get_or_add_tcPr()
    bd = tcPr.find(qn("w:tcBorders"))
    if bd is None:
        bd = OxmlElement("w:tcBorders")
        tcPr.append(bd)
    e = OxmlElement("w:%s" % edge)
    e.set(qn("w:val"), "single")
    e.set(qn("w:sz"), str(sz))
    e.set(qn("w:space"), "0")
    e.set(qn("w:color"), color)
    bd.append(e)


def cell_margins(tbl, top=0.35, bottom=0.35, left=0, right=2.0):
    tblPr = tbl._tbl.tblPr
    mar = OxmlElement("w:tblCellMar")
    for tag, v in (("top", top), ("left", left), ("bottom", bottom), ("right", right)):
        e = OxmlElement("w:%s" % tag)
        e.set(qn("w:w"), str(int(v * 56.7)))   # mm -> twips
        e.set(qn("w:type"), "dxa")
        mar.append(e)
    tblPr.append(mar)


def fixed_width(tbl, widths):
    tbl.autofit = False
    for row in tbl.rows:
        for i, w in enumerate(widths):
            row.cells[i].width = Mm(w)
    for i, w in enumerate(widths):
        tbl.columns[i].width = Mm(w)


def cant_split(tbl):
    """行不许跨页断开：Word 万一分页位置偏移，也不会把一行劈成两半"""
    for row in tbl.rows:
        trPr = row._tr.get_or_add_trPr()
        if trPr.find(qn("w:cantSplit")) is None:
            trPr.append(OxmlElement("w:cantSplit"))


def cell_para(cell, line):
    p = cell.paragraphs[0]
    pf = p.paragraph_format
    pf.space_before = Pt(0)
    pf.space_after = Pt(0)
    pf.line_spacing = line
    pf.alignment = WD_ALIGN_PARAGRAPH.LEFT
    pf.widow_control = False
    no_autospace(p._element.get_or_add_pPr())
    return p


def section_head(doc, text, note=None, page_break=False):
    """区块标题：左侧粗竖线 + 粗体；note 为右侧小号灰字"""
    p = para(doc, space_before=0 if page_break else L.SEC_BEFORE,
             space_after=L.SEC_AFTER, line=Pt(L.SEC_LH), keep=True)
    pborder(p, "left", sz=32, color="000000", space=5)
    p.paragraph_format.left_indent = Mm(1.8)
    if page_break:
        p.paragraph_format.page_break_before = True
        p.paragraph_format.space_before = Pt(0)
    set_run(p.add_run(text), L.SEC_PT, bold=True)
    if note:
        set_run(p.add_run("　" + note), L.SEC_NOTE_PT, color=GRAY_M)
    return p


def footer(doc, left_text):
    f = doc.sections[0].footer
    p = f.paragraphs[0]
    pf = p.paragraph_format
    pf.space_before = Pt(0)
    pf.space_after = Pt(0)
    pf.alignment = WD_ALIGN_PARAGRAPH.CENTER
    set_run(p.add_run(left_text), L.FOOT_PT, color=GRAY_L)
    set_run(p.add_run("　　第 "), L.FOOT_PT, color=GRAY_L)
    fld = OxmlElement("w:fldSimple")
    fld.set(qn("w:instr"), " PAGE ")
    r = OxmlElement("w:r")
    rPr = OxmlElement("w:rPr")
    sz = OxmlElement("w:sz")
    sz.set(qn("w:val"), str(int(L.FOOT_PT * 2)))
    rPr.append(sz)
    col = OxmlElement("w:color")
    col.set(qn("w:val"), "5A5A5A")
    rPr.append(col)
    r.append(rPr)
    t = OxmlElement("w:t")
    t.text = "1"
    r.append(t)
    fld.append(r)
    p._p.append(fld)
    set_run(p.add_run(" 页 ／ 共 2 页"), L.FOOT_PT, color=GRAY_L)


# ────────────────────────── schema 顺序修正 ──────────────────────────
PPR_ORDER = ["pStyle", "keepNext", "keepLines", "pageBreakBefore", "framePr",
             "widowControl", "numPr", "suppressLineNumbers", "pBdr", "shd", "tabs",
             "suppressAutoHyphens", "kinsoku", "wordWrap", "overflowPunct",
             "topLinePunct", "autoSpaceDE", "autoSpaceDN", "bidi", "adjustRightInd",
             "snapToGrid", "spacing", "ind", "contextualSpacing", "mirrorIndents",
             "suppressOverlap", "jc", "textDirection", "textAlignment",
             "textboxTightWrap", "outlineLvl", "divId", "cnfStyle", "rPr",
             "sectPr", "pPrChange"]

TBLPR_ORDER = ["tblStyle", "tblpPr", "tblOverlap", "bidiVisual", "tblStyleRowBandSize",
               "tblStyleColBandSize", "tblW", "jc", "tblCellSpacing", "tblInd",
               "tblBorders", "shd", "tblLayout", "tblCellMar", "tblLook",
               "tblCaption", "tblDescription"]

W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"


def _reorder(el, order):
    idx = {W + n: i for i, n in enumerate(order)}
    kids = list(el)
    kids.sort(key=lambda e: idx.get(e.tag, 999))
    for k in kids:
        el.remove(k)
    for k in kids:
        el.append(k)


def normalize(doc):
    body = doc.element.body
    for tag, order in (("pPr", PPR_ORDER), ("tblPr", TBLPR_ORDER)):
        for el in body.iter(W + tag):
            _reorder(el, order)
    for tag in ("tblLayout", "tblBorders", "tblCellMar", "pBdr"):
        for el in list(body.iter(W + tag)):
            parent = el.getparent()
            sibs = [c for c in parent if c.tag == el.tag]
            if len(sibs) > 1:
                for extra in sibs[:-1]:
                    parent.remove(extra)


# ────────────────────────── 组装 ──────────────────────────
def build():
    d = D
    doc = Document()
    s = doc.sections[0]
    s.page_width, s.page_height = Mm(L.PAGE_W), Mm(L.PAGE_H)
    s.top_margin = s.bottom_margin = Mm(L.PAD)
    s.left_margin = s.right_margin = Mm(L.PAD)
    s.header_distance = Mm(L.FOOTER_GAP)
    s.footer_distance = Mm(L.FOOTER_GAP)

    st = doc.styles["Normal"]
    st.font.name = EN
    st.font.size = Pt(L.DIM_PT)
    st.element.rPr.rFonts.set(qn("w:eastAsia"), CN)
    st.paragraph_format.space_before = Pt(0)
    st.paragraph_format.space_after = Pt(0)

    footer(doc, "%s　读后续写批改单" % d["name"])

    # ══════════════ 第 1 页 ══════════════
    # ── 抬头（三列无框表格，避免制表位漂移）──
    hd = doc.add_table(rows=1, cols=3)
    table_borders(hd)
    cell_margins(hd, top=0, bottom=2.0, left=0, right=0)
    fixed_width(hd, [46, 50, 74])
    c0, c1, c2 = hd.rows[0].cells
    set_run(cell_para(c0, Pt(L.HEAD_LH)).add_run(d["name"]), L.NAME_PT, bold=True)
    q = cell_para(c1, Pt(L.HEAD_LH))
    set_run(q.add_run("得分 "), L.SCORE_LB_PT, color=GRAY_D)
    set_run(q.add_run("%d" % d["mine"]), L.SCORE_PT, bold=True)
    set_run(q.add_run("／%d" % d["full"]), L.SCORE_FULL_PT, color=GRAY_M)
    r = cell_para(c2, Pt(L.HEAD_LH))
    r.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    set_run(r.add_run("阅卷老师 %g ／ 我判 %g" % (d["pen"], d["mine"])),
            L.META_PT, color=GRAY_M)
    for c in (c0, c1, c2):
        cell_border(c, "bottom", sz=10, color="000000")

    # ── 一、评分维度 ──
    section_head(doc, "一、评分维度")

    for i, (nm, sc, fu, txt) in enumerate(d["dims"]):
        p = para(doc, space_after=L.DIM_AFTER, line=Pt(L.DIM_LS),
                 left=L.DIM_INDENT, hang=L.DIM_INDENT)
        set_run(p.add_run(CIRC[i]), L.DIM_PT)
        set_run(p.add_run(" %s %g/%d" % (nm, sc, fu)), L.DIM_PT, bold=True)
        set_run(p.add_run("　" + txt), L.DIM_PT)

    # ── 二、错句清单 ──
    section_head(doc, "二、错句清单", "%d 条" % len(d["rows"]))

    widths = L.COL_W
    tbl = doc.add_table(rows=1, cols=4)
    tbl.alignment = WD_TABLE_ALIGNMENT.LEFT
    table_borders(tbl)
    cell_margins(tbl, top=L.CELL_TOP, bottom=L.CELL_BOTTOM,
                 left=0, right=L.CELL_RIGHT)
    fixed_width(tbl, widths)

    for i, t in enumerate(["#", "原　句", "改　正", "问题"]):
        c = tbl.rows[0].cells[i]
        cp = cell_para(c, Pt(L.TH_LS))
        set_run(cp.add_run(t), L.TH_PT, bold=True)
        cell_border(c, "bottom", sz=6, color="000000")

    for i, (o, f, why) in enumerate(d["rows"], 1):
        row = tbl.add_row()
        c0, c1, c2, c3 = row.cells
        set_run(cell_para(c0, Pt(L.ERR_LS)).add_run(str(i)), L.ERR_PT, color=GRAY_M)
        set_run(cell_para(c1, Pt(L.ERR_LS)).add_run(o), L.ERR_PT)
        set_run(cell_para(c2, Pt(L.ERR_LS)).add_run(f), L.ERR_PT)
        set_run(cell_para(c3, Pt(L.WHY_LS)).add_run(why), L.WHY_PT, color=GRAY_D)
        for c in (c0, c1, c2, c3):
            cell_border(c, "bottom", sz=3, color="9E9E9E")

    cant_split(tbl)

    cant_split(tbl)

    # ══════════════ 第 2 页 ══════════════
    section_head(doc, "三、全文润色",
                 "%d 词（不含提示句）" % d["fix_words"], page_break=True)

    for idx, blk in enumerate(d["paras"]):
        # 学生原文（灰字 + 细竖线，区分于润色稿）
        p = para(doc, space_before=(2.0 if idx == 0 else L.PARA_BEFORE),
                 space_after=4.2, line=Pt(L.ORI_LS),
                 left=10.4, hang=8.0)
        pborder(p, "left", sz=15, color="8C8C8C", space=6)
        set_run(p.add_run("原文"), L.ORI_LB_PT, bold=True, color=GRAY_M)
        set_run(p.add_run("　" + blk["orig"]), L.ORI_PT, color=GRAY_L)

        # 润色稿
        p = para(doc, space_after=L.PARA_AFTER, line=Pt(L.FIX_LS))
        set_run(p.add_run(blk["stem"]), L.FIX_PT, color=(0x70, 0x70, 0x70))
        set_run(p.add_run(" "), L.FIX_PT)
        for kind, val in parse(blk["text"]):
            if kind == "t":
                set_run(p.add_run(val), L.FIX_PT)
            elif kind == "w":
                r = set_run(p.add_run(val), L.FIX_PT)
                r.font.underline = WD_UNDERLINE.WAVY
            elif kind == "c":
                r = set_run(p.add_run(val), L.FIX_SUP_PT)
                r.font.superscript = True
            else:
                set_run(p.add_run("（%s）" % val), L.FIX_NOTE_PT, color=(0x55, 0x55, 0x55))

    # ── 改动对照 ──
    p = para(doc, space_before=3.2, space_after=3.0, line=Pt(13.4), keep=True)
    set_run(p.add_run("改动对照"), L.CMP_H_PT, bold=True)
    set_run(p.add_run("（圈号与上文波浪线对应）"), L.FIX_NOTE_PT, color=GRAY_M)

    for i, (o, f, why) in enumerate(d["cmp"]):
        p = para(doc, space_after=L.CMP_AFTER, line=Pt(L.CMP_LS),
                 left=L.CMP_INDENT, hang=L.CMP_INDENT)
        set_run(p.add_run(CIRC[i]), L.CMP_PT)
        set_run(p.add_run(" %s " % o), L.CMP_PT, italic=True, color=GRAY_D)
        set_run(p.add_run("→ "), L.CMP_PT, color=GRAY_M)
        set_run(p.add_run(f), L.CMP_PT, bold=True)
        set_run(p.add_run("　" + why), L.CMP_PT, color=GRAY_M)

    normalize(doc)
    doc.save(OUT)
    print("saved", OUT)


if __name__ == "__main__":
    build()
