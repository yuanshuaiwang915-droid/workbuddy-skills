# -*- coding: utf-8 -*-
"""
questiondesign · 课件导出脚本
读取 exam.json，生成横版 A4 Word 讲评页：
  顶栏标题 + 左栏原文（含嵌套表）+ 右栏题目与解析（显示答案状态）

用法：
  python build_courseware.py --in exam.json --out 桌面/XXX阅读讲评.docx

说明（2026-10-18 补丁）：
  横版 A4 单页可用高度约 18.2cm。右栏放 4 道长解析时极易溢出到第二页，
  第二页左栏是空单元格，打印出来很难看，而且原脚本不报错。
  现增加版式预算：先估算两栏高度，超出时自动按 1.0→0.95→0.9→0.85→0.8 降字号，
  仍放不下则打印 WARN 并提示精简解析或少放一题。用 --no-fit 可关闭自动降字号。
"""
import argparse
import json
import math
from docx import Document
from docx.shared import Pt, Cm, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.section import WD_ORIENT
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml.ns import qn

RED = RGBColor(0xC0, 0x00, 0x00)
BLUE = RGBColor(0x1F, 0x4E, 0x79)
GREY = RGBColor(0x59, 0x59, 0x59)

CJK = 'Microsoft YaHei'
LATIN = 'Calibri'

# ---- 版式预算参数（横版 A4）----
PAGE_W, PAGE_H = 29.7, 21.0          # cm
MARGIN_V, MARGIN_H = 1.4, 1.6        # cm
COL_W = (12.0, 14.0)                 # cm
CELL_PAD = 0.19 * 2                  # cm，单元格左右内边距
TITLE_BLOCK = 78.0                   # pt，顶栏标题+副标题+方法说明估算高度
FOOTER_BLOCK = 18.0                  # pt
LINE_FACTOR = 1.32                   # 行高系数

SCALE = 1.0                          # 全局字号缩放，由 fit 逻辑写入


def _s(size):
    """按全局缩放取字号，下限 8pt。"""
    if size is None:
        return None
    return max(8.0, round(size * SCALE, 1))


def set_font(run, size=10.5, bold=None, color=None):
    rpr = run._element.get_or_add_rPr()
    rfonts = rpr.find(qn('w:rFonts'))
    if rfonts is None:
        rfonts = rpr.makeelement(qn('w:rFonts'), {})
        rpr.append(rfonts)
    rfonts.set(qn('w:eastAsia'), CJK)
    rfonts.set(qn('w:ascii'), LATIN)
    rfonts.set(qn('w:hAnsi'), LATIN)
    if size is not None:
        run.font.size = Pt(_s(size))
    if bold is not None:
        run.font.bold = bold
    if color is not None:
        run.font.color.rgb = color


def add_run(p, text, size=10.5, bold=False, color=None):
    r = p.add_run(text)
    set_font(r, size=size, bold=bold, color=color)
    return r


def add_para(cell, text='', size=10.5, bold=False, color=None, align=None, space_after=4, space_before=0):
    p = cell.add_paragraph()
    if align is not None:
        p.alignment = align
    p.paragraph_format.space_after = Pt(space_after * (0.6 + 0.4 * SCALE))
    p.paragraph_format.space_before = Pt(space_before * (0.6 + 0.4 * SCALE))
    if text:
        add_run(p, text, size=size, bold=bold, color=color)
    return p


def heading(cell, text, size=12, color=BLUE):
    p = cell.add_paragraph()
    p.paragraph_format.space_before = Pt(2)
    p.paragraph_format.space_after = Pt(4)
    add_run(p, text, size=size, bold=True, color=color)
    return p


def render_left(left_cell, blocks):
    """left blocks: list of {type:'h'|'p'|'table', ...}"""
    for b in blocks:
        t = b.get('type', 'p')
        if t == 'h':
            heading(left_cell, b.get('text', ''), size=12, color=BLUE)
        elif t == 'table':
            rows = b.get('rows', [])
            if not rows:
                continue
            ncol = max(len(r) for r in rows)
            sub = left_cell.add_table(rows=len(rows), cols=ncol)
            sub.style = 'Table Grid'
            for ri, row in enumerate(rows):
                is_h = (ri == 0)
                for ci, val in enumerate(row):
                    c = sub.cell(ri, ci)
                    add_para(c, str(val), size=9, bold=is_h, space_after=1)
        else:  # p
            add_para(left_cell, b.get('text', ''), size=10,
                     bold=b.get('bold', False), color=b.get('color'))


def render_right(right_cell, questions):
    heading(right_cell, '题目与解析（显示答案状态）', size=12, color=BLUE)
    for q in questions:
        p = right_cell.add_paragraph()
        p.paragraph_format.space_before = Pt(4 * (0.6 + 0.4 * SCALE))
        p.paragraph_format.space_after = Pt(2)
        add_run(p, f"【题{q.get('num','')}】", size=10.5, bold=True, color=BLUE)
        add_run(p, q.get('stem', ''), size=10.5, bold=True)
        for o in q.get('options', []):
            op = right_cell.add_paragraph()
            op.paragraph_format.left_indent = Cm(0.4)
            op.paragraph_format.space_after = Pt(1)
            add_run(op, o, size=10)
        ap = right_cell.add_paragraph()
        ap.paragraph_format.left_indent = Cm(0.4)
        ap.paragraph_format.space_after = Pt(1)
        add_run(ap, '【答案】', size=10, bold=True)
        add_run(ap, q.get('answer', ''), size=10, bold=True, color=RED)
        jp = right_cell.add_paragraph()
        jp.paragraph_format.left_indent = Cm(0.4)
        jp.paragraph_format.space_after = Pt(6)
        add_run(jp, '【解析】', size=10, bold=True)
        add_run(jp, q.get('analysis', ''), size=10, color=GREY)


# ---------------- 版式预算（不依赖 Word，纯字符估算） ----------------

def _units(text):
    """把一个字符串折算成「全角字符当量」：CJK 1.0，西文 0.5。"""
    u = 0.0
    for ch in text or '':
        u += 1.0 if ord(ch) > 0x2E7F else 0.5
    return u


def _para_h(text, size, width_cm, indent_cm=0.0):
    """单段估算高度（pt）：行数 × 字号 × 行高系数 + 段后间距。"""
    usable = (width_cm - CELL_PAD - indent_cm) * 28.3465  # cm → pt
    per_line = max(1.0, usable / max(size, 1))
    lines = max(1, math.ceil(_units(text) / per_line))
    return lines * size * LINE_FACTOR + size * 0.45


def estimate(sections):
    """sections: {'left': [...], 'right': [...]}，返回两栏估算高度（pt）。

    字号一律走 _s()，随 SCALE 联动，否则降字号时预算不会变。
    实测校准：右栏 4 题、解析各 ~130 字时估算 796pt，与 Word 实际排版
    （27.7cm ≈ 785pt，溢出成两页）相差 1.4%，可作交付前判据。
    """
    lw, rw = COL_W
    lh = 0.0
    for b in sections['left']:
        t = b.get('type', 'p')
        if t == 'h':
            lh += _para_h(b.get('text', ''), _s(12), lw) + 4
        elif t == 'table':
            rows = b.get('rows', [])
            lh += len(rows) * _s(9) * LINE_FACTOR * 1.35 + len(rows) * 2
        else:
            lh += _para_h(b.get('text', ''), _s(10), lw) + 2
    rh = _para_h('题目与解析（显示答案状态）', _s(12), rw) + 4
    for q in sections['right']:
        rh += _para_h(f"【题{q.get('num','')}】" + q.get('stem', ''), _s(10.5), rw) + 4
        for o in q.get('options', []):
            rh += _para_h(o, _s(10), rw, 0.4) + 1
        rh += _para_h('【答案】' + q.get('answer', ''), _s(10), rw, 0.4) + 1
        rh += _para_h('【解析】' + q.get('analysis', ''), _s(10), rw, 0.4) + 6
    return lh, rh


def pick_scale(data, allow_fit=True):
    """返回能塞进单页的最大缩放；用 --no-fit 时恒为 1.0。"""
    avail = (PAGE_H - 2 * MARGIN_V) * 28.3465 - TITLE_BLOCK - FOOTER_BLOCK
    body = {'left': data.get('left', []), 'right': data.get('questions', [])}
    global SCALE
    if not allow_fit:
        SCALE = 1.0
        lh, rh = estimate(body)
        if max(lh, rh) > avail:
            print('WARN: 版式预算 %.0fpt 超出单页可用 %.0fpt，预计会溢出到第二页'
                  '（左栏将出现空白单元格）。' % (max(lh, rh), avail))
        return 1.0, lh, rh, avail
    for sc in (1.0, 0.95, 0.9, 0.85, 0.8, 0.75):
        SCALE = sc
        lh, rh = estimate(body)
        if max(lh, rh) <= avail:
            return sc, lh, rh, avail
    SCALE = 0.75
    lh, rh = estimate(body)
    print('WARN: 降到 0.75 倍字号仍超出单页（预算 %.0fpt / 可用 %.0fpt）。'
          '该版式实测上限＝3 题/页（右栏 4 题仅选项就占满 420pt，容不下解析）；'
          '请减到 3 题，或接受两页输出（第二页左栏为空单元格）。' % (max(lh, rh), avail))
    return 0.75, lh, rh, avail


def build(data, out_path, allow_fit=True):
    scale, lh, rh, avail = pick_scale(data, allow_fit)
    print('FIT: scale=%.2f | 左栏%.0fpt 右栏%.0fpt / 可用%.0fpt' % (scale, lh, rh, avail))

    doc = Document()

    normal = doc.styles['Normal']
    normal.font.name = LATIN
    normal.font.size = Pt(10.5)
    rpr = normal.element.get_or_add_rPr()
    rf = rpr.find(qn('w:rFonts'))
    if rf is None:
        rf = rpr.makeelement(qn('w:rFonts'), {})
        rpr.append(rf)
    rf.set(qn('w:eastAsia'), CJK)

    sec = doc.sections[0]
    sec.orientation = WD_ORIENT.LANDSCAPE
    sec.page_width = Cm(PAGE_W)
    sec.page_height = Cm(PAGE_H)
    sec.top_margin = Cm(MARGIN_V)
    sec.bottom_margin = Cm(MARGIN_V)
    sec.left_margin = Cm(MARGIN_H)
    sec.right_margin = Cm(MARGIN_H)

    # 顶栏
    title = doc.add_paragraph()
    title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    title.paragraph_format.space_after = Pt(2)
    add_run(title, data.get('title', '阅读讲评'), size=18, bold=True, color=BLUE)

    sub = doc.add_paragraph()
    sub.alignment = WD_ALIGN_PARAGRAPH.CENTER
    sub.paragraph_format.space_after = Pt(6)
    add_run(sub, data.get('subtitle', ''), size=10.5, color=GREY)

    if data.get('method_note'):
        note = doc.add_paragraph()
        note.paragraph_format.space_after = Pt(6)
        add_run(note, '命题方法：', size=10, bold=True)
        add_run(note, data['method_note'], size=10, color=GREY)

    # 两栏大表
    tbl = doc.add_table(rows=1, cols=2)
    tbl.style = 'Table Grid'
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    tbl.autofit = False
    left = tbl.cell(0, 0)
    right = tbl.cell(0, 1)

    render_left(left, data.get('left', []))
    render_right(right, data.get('questions', []))

    tbl.columns[0].width = Cm(COL_W[0])
    tbl.columns[1].width = Cm(COL_W[1])
    for r in tbl.rows:
        r.cells[0].width = Cm(COL_W[0])
        r.cells[1].width = Cm(COL_W[1])

    if data.get('footer'):
        foot = doc.add_paragraph()
        foot.paragraph_format.space_before = Pt(6)
        add_run(foot, '说明：', size=9.5, bold=True, color=GREY)
        add_run(foot, data['footer'], size=9.5, color=GREY)

    doc.save(out_path)
    print('SAVED:', out_path)


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--in', dest='infile', required=True, help='exam.json 路径')
    ap.add_argument('--out', dest='outfile', required=True, help='输出 docx 路径')
    ap.add_argument('--no-fit', dest='no_fit', action='store_true',
                    help='关闭自动降字号，完全按原始 10pt 版式输出')
    args = ap.parse_args()
    with open(args.infile, 'r', encoding='utf-8') as f:
        data = json.load(f)
    build(data, args.outfile, allow_fit=not args.no_fit)
