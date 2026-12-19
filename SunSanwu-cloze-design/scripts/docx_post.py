#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""DOCX 后处理：①把占位符换成真制表位（行式词表/短语表/句式表）；②按表头分列宽。

为什么需要这一步：html-to-docx 的 add_inline 会把制表符折成空格
（`re.sub(r'[ \\t\\r\\n\\f\\v]+',' ',raw)`），HTML 里写 \\t 无效。做法是在 HTML 里放
占位符 \\ue000（<span class="tab">），转换后由本脚本换成真 tab，并设悬挂缩进——
左列宽度固定、右列换行后仍与第一行对齐，观感是两列但不是表格。

用法：
  python docx_post.py --docx out.docx                 # 默认制表位 5.7cm
  python docx_post.py --docx out.docx --tab-stop 5.2  # 词条较短时收窄
  python docx_post.py --docx out.docx --widths widths.json

制表位取多宽：用 PIL 量最长词条。Times New Roman 10.5pt 下
`knuckleheadism /ˈnʌklhedɪzəm/ n.` ≈ 5.31cm → 取 5.7cm；短语较长时同样实测。
"""
import argparse
import json

import docx
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_TAB_ALIGNMENT
from docx.oxml.ns import qn
from docx.shared import Cm, Pt

MARK = "\ue000"

# 常用表头 → 列宽（cm）。A4、左右各 2.6cm 时正文宽 16.4cm，各行相加应≈16.4。
DEFAULT_WIDTHS = {
    ("篇目", "标题"): [1.2, 4.4, 2.4, 3.8, 2.2, 2.4],
    ("步骤", "内容"): [1.4, 3.2, 7.6, 4.2],
    ("段", "功能"): [1.6, 2.6, 7.4, 4.8],
    ("#", "改动"): [0.9, 3.8, 5.6, 6.1],
    ("原文段", "内容"): [2.2, 4.2, 4.6, 5.4],
    ("项", "为什么错"): [1.0, 10.6, 4.8],
    ("题", "答案"): [1.0, 1.2, 2.4, 2.0, 4.6, 5.2],
    ("题", "答案", 5): [1.0, 1.4, 4.0, 1.2, 4.8],   # 2.3 形态与长度自检（题/答案/字符数/极差/是否独自最值）
    ("题", "形态"): [1.0, 2.0, 4.4, 1.2, 3.6, 4.2],
    ("题", "题型"): [1.0, 1.6, 2.6, 1.6, 4.6, 5.0],
    ("维度", "原文四题"): [2.4, 7.0, 7.0],
    ("课时", "内容"): [2.4, 5.6, 8.4],
    ("卷别", "题号与答案"): [3.2, 5.2, 4.4, 3.6],
    ("文本", "词数"): [4.8, 2.2, 2.2, 2.2, 5.0],
}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--docx", required=True)
    ap.add_argument("--tab-stop", type=float, default=5.7, help="制表位位置（cm）")
    ap.add_argument("--line-spacing", type=float, default=1.42)
    ap.add_argument("--font-size", type=float, default=10.5)
    ap.add_argument("--widths", default=None, help="JSON：{表头首列|次列: [宽...]}")
    ap.add_argument("--total-width", type=float, default=16.4)
    a = ap.parse_args()

    d = docx.Document(a.docx)
    stop = Cm(a.tab_stop)

    n = 0
    for p in d.paragraphs:
        if MARK not in p.text:
            continue
        pf = p.paragraph_format
        pf.left_indent = stop
        pf.first_line_indent = -stop
        pf.space_before = Pt(0)
        pf.space_after = Pt(0)
        pf.line_spacing = a.line_spacing
        pf.tab_stops.add_tab_stop(stop, WD_TAB_ALIGNMENT.LEFT)
        for r in p.runs:
            if MARK in r.text:
                r.text = r.text.replace(MARK, "")
                r.add_tab()
            r.font.size = Pt(a.font_size)
        n += 1
    print(f"制表位行 {n}")

    widths = dict(DEFAULT_WIDTHS)
    if a.widths:
        for k, v in json.load(open(a.widths, encoding="utf-8")).items():
            k1, _, k2 = k.partition("|")
            widths[(k1, k2)] = v

    sized = 0
    for t in d.tables:
        heads = [c.text.strip() for c in t.rows[0].cells]
        key = None
        for k, w in widths.items():
            k1, k2 = k[0], k[1]
            if heads[0] != k1 or len(heads) != len(w) or not heads[1].startswith(k2):
                continue
            if len(k) == 3 and k[2] != len(heads):   # 同表头不同列数（如「题|答案」6 列 / 5 列）
                continue
            key = w
            break
        if key is None:
            cols = len(heads)
            key = [round(a.total_width / cols, 2)] * cols
            print(f"  未匹配表头 {heads[:2]}：按 {cols} 列均分")
        t.alignment = WD_TABLE_ALIGNMENT.CENTER
        t.autofit = False
        for row in t.rows:
            for cell, w in zip(row.cells, key):
                cell.width = Cm(w)
        # 同步 tblGrid 与 tblW：只设 tcW 时 Word 会按旧网格重新分配，列宽等于没设
        grid = t._tbl.tblGrid.findall(qn("w:gridCol"))
        for gc, w in zip(grid, key):
            gc.set(qn("w:w"), str(int(Cm(w).twips)))
        tblW = t._tbl.tblPr.find(qn("w:tblW"))
        if tblW is not None:
            tblW.set(qn("w:type"), "dxa")
            tblW.set(qn("w:w"), str(int(Cm(sum(key)).twips)))
        sized += 1
    print(f"表格 {len(d.tables)} 张，已设列宽 {sized} 张")

    d.save(a.docx)


if __name__ == "__main__":
    main()
