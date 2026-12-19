# -*- coding: utf-8 -*-
"""按 data.py 生成「详细版」读后续写批改单 Word（A4，正文 9.5pt）

全部字号/行距/颜色在 layout.py，勿在本文件硬编码。
"""
import sys
from io import BytesIO

from docx import Document
from docx.image.image import Image
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_TAB_ALIGNMENT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Mm, Pt, RGBColor

import layout as L
from data import D, __file__ as DATA_FILE, merged_blocks, split_fix

OUT = sys.argv[1] if len(sys.argv) > 1 else "详细版.docx"

CN = "宋体"
EN = "Times New Roman"

RPR_ORDER = [
    "rStyle", "rFonts", "b", "bCs", "i", "iCs", "caps", "smallCaps", "strike",
    "dstrike", "outline", "shadow", "emboss", "imprint", "noProof", "snapToGrid",
    "vanish", "webHidden", "color", "spacing", "w", "kern", "position", "sz", "szCs",
    "highlight", "u", "effect", "bdr", "shd", "fitText", "vertAlign", "rtl", "cs",
    "em", "lang", "eastAsianLayout", "specVanish", "oMath",
]

PPR_ORDER = [
    "pStyle", "keepNext", "keepLines", "pageBreakBefore", "framePr", "widowControl",
    "numPr", "suppressLineNumbers", "pBdr", "shd", "tabs", "suppressAutoHyphens",
    "kinsoku", "wordWrap", "overflowPunct", "topLinePunct", "autoSpaceDE", "autoSpaceDN",
    "bidi", "adjustRightInd", "snapToGrid", "spacing", "ind", "contextualSpacing",
    "mirrorIndents", "suppressOverlap", "jc", "textDirection", "textAlignment",
    "textboxTightWrap", "outlineLvl", "divId", "cnfStyle", "rPr", "sectPr", "pPrChange",
]

TBLPR_ORDER = [
    "tblStyle", "tblpPr", "tblOverlap", "bidiVisual", "tblStyleRowBandSize",
    "tblStyleColBandSize", "tblW", "jc", "tblCellSpacing", "tblInd", "tblBorders",
    "shd", "tblLayout", "tblCellMar", "tblLook", "tblCaption", "tblDescription",
]

TCPR_ORDER = [
    "cnfStyle", "tcW", "gridSpan", "hMerge", "vMerge", "tcBorders", "shd", "noWrap",
    "tcMar", "textDirection", "tcFitText", "vAlign", "hideMark",
]

TRPR_ORDER = ["cnfStyle", "divId", "gridBefore", "gridAfter", "wBefore", "wAfter",
              "cantSplit", "trHeight", "tblHeader", "tblCellSpacing", "jc", "hidden"]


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
        rPr.insert(0, rf)
    rf.set(qn("w:ascii"), en)
    rf.set(qn("w:hAnsi"), en)
    rf.set(qn("w:eastAsia"), cn)
    if color:
        r.font.color.rgb = RGBColor(*color)
    return r


def run_shade(r, fill):
    if not fill:
        return
    rPr = r._element.get_or_add_rPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), fill)
    rPr.append(shd)


def run_border(r, color):
    rPr = r._element.get_or_add_rPr()
    bdr = OxmlElement("w:bdr")
    bdr.set(qn("w:val"), "single")
    bdr.set(qn("w:sz"), "4")
    bdr.set(qn("w:space"), "0")
    bdr.set(qn("w:color"), color)
    rPr.append(bdr)


def no_autospace(pPr):
    for tag in ("w:autoSpaceDE", "w:autoSpaceDN"):
        e = OxmlElement(tag)
        e.set(qn("w:val"), "0")
        pPr.append(e)


def para(container, before=0, after=0, line=None, align=WD_ALIGN_PARAGRAPH.JUSTIFY,
         left=0, first=0, keep=False):
    p = container.add_paragraph()
    pf = p.paragraph_format
    pf.space_before = Pt(before)
    pf.space_after = Pt(after)
    if line is not None:
        pf.line_spacing = Pt(line)
    pf.alignment = align
    pf.left_indent = Mm(left)
    if first:
        pf.first_line_indent = Mm(first)
    pf.widow_control = False
    if keep:
        # 只用「段中不分页」(keepLines)：段内不跨页，Word 里不显示任何标记
        # 不用 keepNext——它会让 Word 在每个段落左侧印一个黑方块，用户手动排版时碍眼
        pf.keep_together = True
    no_autospace(p._element.get_or_add_pPr())
    return p


def shade_par(p, fill):
    pPr = p._element.get_or_add_pPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), fill)
    pPr.append(shd)


def pborder(p, edge="bottom", sz=6, color="999999", space=4):
    pPr = p._element.get_or_add_pPr()
    bdr = pPr.find(qn("w:pBdr"))
    if bdr is None:
        bdr = OxmlElement("w:pBdr")
        pPr.append(bdr)
    e = OxmlElement("w:%s" % edge)
    e.set(qn("w:val"), "single")
    e.set(qn("w:sz"), str(sz))          # 1/8 pt
    e.set(qn("w:space"), str(space))
    e.set(qn("w:color"), color)
    bdr.append(e)


def normalize(doc):
    """按 schema 重排 pPr / rPr / tblPr / tcPr / trPr 子元素，否则 Word 会报「内容有问题」。"""
    pairs = (("w:pPr", PPR_ORDER), ("w:rPr", RPR_ORDER), ("w:tblPr", TBLPR_ORDER),
             ("w:tcPr", TCPR_ORDER), ("w:trPr", TRPR_ORDER))
    for tag, order in pairs:
        idx = {qn("w:" + n): i for i, n in enumerate(order)}
        for el in doc.element.body.iter(qn(tag)):
            kids = list(el)
            kids.sort(key=lambda c: idx.get(c.tag, 999))
            for c in kids:
                el.remove(c)
            for c in kids:
                el.append(c)


def add_footer(sec):
    p = sec.footer.paragraphs[0]
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    pf = p.paragraph_format
    pf.space_before = Pt(0)
    pf.space_after = Pt(0)

    def w(t, size=8.0, color=(0x77, 0x77, 0x77)):
        set_run(p.add_run(t), size, color=color)

    w("第 ")
    for instr in ("PAGE", "NUMPAGES"):
        fld = OxmlElement("w:fldSimple")
        fld.set(qn("w:instr"), instr)
        r = OxmlElement("w:r")
        rPr = OxmlElement("w:rPr")
        sz = OxmlElement("w:sz")
        sz.set(qn("w:val"), "16")
        rPr.append(sz)
        r.append(rPr)
        t = OxmlElement("w:t")
        t.text = "1"
        r.append(t)
        fld.append(r)
        p._p.append(fld)
        if instr == "PAGE":
            w(" 页 / 共 ")
    w(" 页")


# ────────────────────────── 各类块 ──────────────────────────
def draw_head(doc):
    """页眉一行：姓名 ── 读后续写 ── 得分。中间靠中心制表位，得分靠右制表位。"""
    p = para(doc, after=L.HEAD_AFTER, align=WD_ALIGN_PARAGRAPH.LEFT,
             line=L.HEAD_TITLE_PT * 1.45)
    ts = p.paragraph_format.tab_stops
    ts.add_tab_stop(Mm(L.AVAIL_W / 2), WD_TAB_ALIGNMENT.CENTER)
    ts.add_tab_stop(Mm(L.AVAIL_W), WD_TAB_ALIGNMENT.RIGHT)

    set_run(p.add_run("姓名："), L.HEAD_LB_PT, bold=True, color=L.C_TAG)
    set_run(p.add_run(D.get("name", "")), L.HEAD_NAME_PT, color=L.C_TAG)
    set_run(p.add_run("\t"), L.HEAD_TITLE_PT)
    set_run(p.add_run(D["title"]), L.HEAD_TITLE_PT, bold=True, color=L.C_TAG)
    set_run(p.add_run("\t"), L.HEAD_TITLE_PT)
    set_run(p.add_run("得分："), L.HEAD_LB_PT, bold=True, color=L.C_TAG)
    set_run(p.add_run(D["score"][0]), L.HEAD_SCORE_PT, bold=True, color=L.C_TAG)
    set_run(p.add_run(D["score"][1]), L.HEAD_TAIL_PT, color=L.C_NOTE)

    r = para(doc, before=L.RULE_BEFORE, after=L.RULE_AFTER, line=1.0)
    pborder(r, "bottom", sz=6, color="B7C4D2", space=1)


def draw_h1(doc):
    p = para(doc, after=L.H1_AFTER, align=WD_ALIGN_PARAGRAPH.LEFT, line=L.H1_PT * 1.35)
    set_run(p.add_run(D["title"]), L.H1_PT, bold=True, color=L.C_TAG)

    r = para(doc, before=L.RULE_BEFORE, after=L.RULE_AFTER, line=1.0)
    pborder(r, "bottom", sz=6, color="B7C4D2", space=1)


def draw_score(doc):
    p = para(doc, before=L.TAG_BEFORE, after=L.TAG_AFTER, line=L.SCORE_NUM_PT * 1.25,
             align=WD_ALIGN_PARAGRAPH.LEFT)
    set_run(p.add_run("得分："), L.SCORE_LB_PT, bold=True, color=L.C_LABEL)
    set_run(p.add_run(D["score"][0]), L.SCORE_NUM_PT, bold=True, color=L.C_TAG)
    set_run(p.add_run(" " + D["score"][1]), L.SCORE_TAIL_PT, color=L.C_NOTE)


def draw_tag(doc, text, note=""):
    p = para(doc, before=L.TAG_BEFORE, after=L.TAG_AFTER, line=L.TAG_PT * 1.45,
             align=WD_ALIGN_PARAGRAPH.LEFT, first=L.TAG_PAD_L, keep=True)
    set_run(p.add_run(" "), L.TAG_PT)
    set_run(p.add_run(text), L.TAG_PT, bold=True, color=L.C_TAG)
    if note:
        set_run(p.add_run(" " + note), L.TAG_NOTE_PT, color=L.C_NOTE)
    shade_par(p, L.TAG_BG)


def draw_h2(doc, text):
    p = para(doc, before=L.H2_BEFORE, after=L.H2_AFTER, line=L.H2_PT * 1.5,
             align=WD_ALIGN_PARAGRAPH.LEFT, keep=True)
    set_run(p.add_run("【"), L.H2_PT, bold=True, color=L.C_H2)
    set_run(p.add_run(text), L.H2_PT, bold=True, color=L.C_H2)
    set_run(p.add_run("】"), L.H2_PT, bold=True, color=L.C_H2)


def draw_p(doc, text):
    p = para(doc, after=L.P_AFTER, line=L.BODY_LS)
    set_run(p.add_run(text), L.BODY_PT, color=L.C_BODY)
    return p


def draw_pl(doc, label, text, note="", keep=False):
    p = para(doc, after=L.P_AFTER, line=L.BODY_LS, keep=keep)
    set_run(p.add_run(label), L.BODY_PT, bold=True, color=L.C_LABEL)
    set_run(p.add_run(text), L.BODY_PT, color=L.C_BODY)
    if note:
        set_run(p.add_run(note), L.NOTE_PT, color=L.C_NOTE, cn=CN)
    return p


def draw_pl_pair(doc, l1, t1, l2, t2):
    """一组对照（我的原文／语言提升）放进同一段，用软换行分行。

    段内不跨页（keepLines），整组一起翻页；不必用「与下段同页」，
    那个设置会在每个段落左侧印一个黑方块，用户手动排版时碍眼。
    """
    p = para(doc, after=L.PAIR_AFTER, line=L.BODY_LS, keep=True)
    set_run(p.add_run(l1), L.BODY_PT, bold=True, color=L.C_LABEL)
    set_run(p.add_run(t1), L.BODY_PT, color=L.C_BODY)
    p.add_run().add_break()
    set_run(p.add_run(l2), L.BODY_PT, bold=True, color=L.C_LABEL)
    set_run(p.add_run(t2), L.BODY_PT, color=L.C_BODY)
    return p


def draw_pli(doc, label, text):
    """可套用句式条目：序号＋英文＋一句话用法（段后比正文略紧）。"""
    p = para(doc, after=L.PLI_AFTER, line=L.BODY_LS)
    set_run(p.add_run(label), L.PLI_NUM_PT, bold=True, color=L.C_LABEL)
    set_run(p.add_run(text), L.BODY_PT, color=L.C_BODY)
    return p


def draw_h3_inline(doc, label, text):
    p = para(doc, before=L.H3_BEFORE, after=L.H3_AFTER, line=L.BODY_LS)
    set_run(p.add_run("【%s】" % label), L.H3_PT, bold=True, color=L.C_H3)
    set_run(p.add_run(text), L.BODY_PT, color=L.C_BODY)
    return p


def draw_h3_stand(doc, label):
    p = para(doc, before=L.H3_STAND_BEFORE, after=L.H3_STAND_AFTER, line=L.H3_STAND_PT * 1.4,
             align=WD_ALIGN_PARAGRAPH.LEFT, keep=True)
    set_run(p.add_run(label), L.H3_STAND_PT, bold=True, color=L.C_TAG)
    return p


def draw_en(doc, text):
    p = para(doc, after=L.EN_AFTER, line=L.EN_LS)
    set_run(p.add_run(text), L.EN_PT, color=L.C_BODY)
    return p


def draw_fix(doc, text):
    """在原文上划改：错的划掉＋浅灰底，对的加粗，后接错因小标签。"""
    p = para(doc, after=L.EN_AFTER, line=L.EN_LS)
    for kind, t in split_fix(text):
        if kind == "del":
            r = p.add_run(t)
            set_run(r, L.EN_PT, color=L.C_DEL)
            r.font.strike = True
            run_shade(r, L.DEL_BG)
        elif kind == "ins":
            set_run(p.add_run(t), L.EN_PT, bold=True, color=L.C_INS)
        elif kind == "tagx":
            r = p.add_run(t)
            set_run(r, L.TAGX_PT, color=L.C_TAGX, cn=CN)
            run_border(r, L.TAGX_BORDER)
        else:
            set_run(p.add_run(t), L.EN_PT, color=L.C_BODY)
    return p


# ────────────────────────── 得分维度表 ──────────────────────────
MM2DXA = 56.6929


def table_borders(tbl, color, sz=4):
    b = OxmlElement("w:tblBorders")
    for edge in ("top", "left", "bottom", "right", "insideH", "insideV"):
        e = OxmlElement("w:%s" % edge)
        e.set(qn("w:val"), "single")
        e.set(qn("w:sz"), str(sz))
        e.set(qn("w:space"), "0")
        e.set(qn("w:color"), color)
        b.append(e)
    tbl._tbl.tblPr.append(b)


def cell_margins(tbl, top, bottom, left, right):
    mar = OxmlElement("w:tblCellMar")
    for edge, v in (("top", top), ("left", left), ("bottom", bottom), ("right", right)):
        e = OxmlElement("w:%s" % edge)
        e.set(qn("w:w"), str(int(v * MM2DXA)))
        e.set(qn("w:type"), "dxa")
        mar.append(e)
    tbl._tbl.tblPr.append(mar)


def cell_shade(cell, fill):
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), fill)
    cell._tc.get_or_add_tcPr().append(shd)


def cant_split_row(row):
    row._tr.get_or_add_trPr().append(OxmlElement("w:cantSplit"))


def cell_text(cell, text, bold=False, align=WD_ALIGN_PARAGRAPH.LEFT):
    p = cell.paragraphs[0]
    pf = p.paragraph_format
    pf.space_before = Pt(0)
    pf.space_after = Pt(0)
    pf.line_spacing = Pt(L.DIM_LS)
    pf.alignment = align
    pf.widow_control = False
    no_autospace(p._element.get_or_add_pPr())
    set_run(p.add_run(text), L.DIM_PT, bold=bold, color=L.C_BODY)


def draw_dims(doc, rows, head=("维度", "得分")):
    """得分表：只报各维度得分，原因一律留给评语。一行不跨页。"""
    # 表格不认段前距，用一个小空段把它与得分行托开
    para(doc, before=0, after=0, line=L.DIM_BEFORE)

    cols = L.DIM_COLS
    n = len(cols)
    tbl = doc.add_table(rows=len(rows) + 1, cols=n)
    tbl.autofit = False

    tw = OxmlElement("w:tblW")
    tw.set(qn("w:w"), str(int(sum(cols) * MM2DXA)))
    tw.set(qn("w:type"), "dxa")
    tbl._tbl.tblPr.append(tw)

    lay = OxmlElement("w:tblLayout")
    lay.set(qn("w:type"), "fixed")
    tbl._tbl.tblPr.append(lay)

    table_borders(tbl, L.DIM_BORDER)
    cell_margins(tbl, L.DIM_PAD_V, L.DIM_PAD_V, L.DIM_PAD_H, L.DIM_PAD_H)

    for i, row in enumerate(tbl.rows):
        cant_split_row(row)
        for j, cell in enumerate(row.cells):
            cell.width = Mm(cols[j])
            mid = j == n - 1            # 得分列居中
            if i == 0:
                cell_shade(cell, L.DIM_HEAD_BG)
                cell_text(cell, head[j], bold=True,
                          align=WD_ALIGN_PARAGRAPH.CENTER if mid else WD_ALIGN_PARAGRAPH.LEFT)
            else:
                vals = rows[i - 1]
                cell_text(cell, vals[j], bold=(vals[0] == "合计"),
                          align=WD_ALIGN_PARAGRAPH.CENTER if mid else WD_ALIGN_PARAGRAPH.LEFT)


def draw_photo_fixes(doc, path, alt, rows):
    raw, _ = L.photo_source(path, DATA_FILE)
    image = Image.from_file(BytesIO(raw))
    scale = min((L.PHOTO_W - L.PHOTO_GAP) / image.px_width,
                L.PHOTO_MAX_H / image.px_height)
    tbl = doc.add_table(rows=1, cols=2)
    tbl.autofit = False
    row = tbl.rows[0]
    cant_split_row(row)
    for i, width in enumerate((L.PHOTO_W, L.AVAIL_W - L.PHOTO_W)):
        tbl.columns[i].width = row.cells[i].width = Mm(width)
    cell_margins(tbl, 0, 0, 0, 0)
    photo, notes = row.cells
    p = photo.paragraphs[0]
    p.paragraph_format.right_indent = Mm(L.PHOTO_GAP)
    p.paragraph_format.line_spacing = 1.0  # 图片不能用固定行高，否则会被裁掉
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    shape = p.add_run().add_picture(BytesIO(raw), width=Mm(image.px_width * scale),
                                    height=Mm(image.px_height * scale))
    shape._inline.docPr.set("descr", alt)
    for i, (n, label, original, replacement) in enumerate(rows):
        p = notes.paragraphs[0] if i == 0 else notes.add_paragraph()
        pf = p.paragraph_format
        pf.space_before = Pt(0)
        pf.space_after = Pt(L.P_AFTER)
        pf.line_spacing = Pt(L.BODY_LS)
        p.alignment = WD_ALIGN_PARAGRAPH.LEFT
        set_run(p.add_run(f"{n}. "), L.BODY_PT, bold=True, color=(0xA5, 0x28, 0x28))
        set_run(p.add_run(f"【{label}】 "), L.BODY_PT, bold=True, color=L.C_BODY)
        r = set_run(p.add_run(original), L.BODY_PT, color=L.C_DEL)
        r.font.strike = True
        set_run(p.add_run(" → "), L.BODY_PT, color=L.C_BODY)
        set_run(p.add_run(replacement), L.BODY_PT, bold=True, color=L.C_INS)
    para(doc, line=1.0, after=L.P_AFTER)


def draw_answer_line(doc):
    p = para(doc, after=L.P_AFTER, line=L.ANSWER_LINE_PT, align=WD_ALIGN_PARAGRAPH.LEFT)
    pborder(p, "bottom", sz=4, color=L.ANSWER_LINE_COLOR, space=0)
    pborder(p, "between", sz=4, color=L.ANSWER_LINE_COLOR, space=0)


# ────────────────────────── 主流程 ──────────────────────────
def main():
    doc = Document()

    st = doc.styles["Normal"]
    st.font.name = EN
    st.font.size = Pt(L.BODY_PT)
    rPr = st.element.get_or_add_rPr()
    rf = rPr.find(qn("w:rFonts"))
    if rf is None:
        rf = OxmlElement("w:rFonts")
        rPr.insert(0, rf)
    rf.set(qn("w:ascii"), EN)
    rf.set(qn("w:hAnsi"), EN)
    rf.set(qn("w:eastAsia"), CN)

    sec = doc.sections[0]
    sec.page_width, sec.page_height = Mm(L.PAGE_W), Mm(L.PAGE_H)
    sec.left_margin = sec.right_margin = Mm(L.PAD)
    sec.top_margin = sec.bottom_margin = Mm(L.PAD)
    sec.footer_distance = Mm(L.FOOTER_GAP)
    add_footer(sec)

    # 清掉模板自带的空段落，避免顶部多一行
    for sp in list(doc.paragraphs):
        sp._element.getparent().remove(sp._element)

    draw_head(doc)

    for blk in merged_blocks():
        kind = blk[0]
        if kind == "tag":
            draw_tag(doc, blk[1], blk[2] if len(blk) > 2 else "")
        elif kind == "score":
            draw_score(doc)
        elif kind == "dims":
            draw_dims(doc, blk[1])
        elif kind == "h2":
            draw_h2(doc, blk[1])
        elif kind == "h3":
            if len(blk) > 2:
                draw_h3_inline(doc, blk[1], blk[2])
            else:
                draw_h3_stand(doc, blk[1])
        elif kind == "p":
            draw_p(doc, blk[1])
        elif kind == "pl":
            draw_pl(doc, blk[1], blk[2])
        elif kind == "plp":
            # 一组对照合并成一段（软换行），整组不跨页
            draw_pl_pair(doc, blk[1], blk[2], blk[3], blk[4])
        elif kind == "pli":
            draw_pli(doc, blk[1], blk[2])
        elif kind == "pn":
            draw_pl(doc, blk[1], blk[2], blk[3], keep=True)
        elif kind == "en":
            draw_en(doc, blk[1])
        elif kind == "fix":
            draw_fix(doc, blk[1])
        elif kind == "photo_fixes":
            draw_photo_fixes(doc, *blk[1:])
        elif kind == "answer_line":
            draw_answer_line(doc)
        else:
            raise ValueError("未知块类型 %r" % (kind,))

    # 让 Word 打开时刷新 PAGE / NUMPAGES 域
    uf = OxmlElement("w:updateFields")
    uf.set(qn("w:val"), "true")
    doc.settings.element.append(uf)

    normalize(doc)
    doc.save(OUT)
    print("saved", OUT)


if __name__ == "__main__":
    main()
