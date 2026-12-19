#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
build_docx.py —— 应用文批改单 JSON → 可编辑 Word（.docx）

版式（王源帅口径 2026-12 定）：
  A4 纵向；Times New Roman ＋ 中文宋体；正文小四（12 pt）；
  固定行距 20 磅；页边距上下 2.54 cm、左右 3.18 cm；全黑，可黑白打印。

两个版本：
  --edition student  （默认）学生版：十节，去掉一切内部工具
  --edition teacher  教师版：学生版十节 ＋ 附录「教师批改底稿」
                      （题型判定、错因标签、四栏取证、评分账目、下一档差什么、讲评建议）

十节（顺序不许动，见 references/report-format.md）：
  ① 顶部标题　② ▶ 得分（总分＋档位＋维度表）　③ ▶ 表现反馈（做得好／待提升）
  ④ ▶ 批改结果（原文＋行内批注）　⑤ ▶ 语言提升　⑥ ▶ 逻辑提升
  ⑦ ▶ 个性化范文　⑧ ▶ 范文　⑨ ▶ 专属语料　⑩ ▶ 背诵清单

  第 ③ 节「表现反馈」与第 ⑩ 节「背诵清单」是王源帅版新增（2026-12-12），
  写法纪律见 references/report-format.md 的「本版新增两节」块。
  PDF 备用通道（make_report_pdf.py）是孙三五原版，**不渲染这两节**。

用法：
  python build_docx.py report.json -o 林勇辰-应用文批改单.docx
  python build_docx.py report.json -o 林勇辰-应用文批改单-教师版.docx --edition teacher

JSON 与 make_report_pdf.py 完全兼容（同一份 JSON 可同时出 docx 和 PDF）。
教师版扩展字段（都可缺省，缺省则该小节不渲染）：
  "feedback": {                       # ③ 表现反馈（缺省则整节不渲染）
    "h": "表现反馈",
    "good_label": "做得好", "improve_label": "待提升",
    "good":    [{"point": "选材真实，写的就在自己学校",
                 "quote": "Last term our school set up a reading corner in the library.",
                 "why": "写的是自己每天路过的地方，细节不靠编，内容这一维才立得住。"}],
    "improve": [{"point": "提意见的口气太硬",
                 "quote": "I think the way is wrong and you shouldn't make groups in this method.",
                 "why": "直接判老师「错」、还用 shouldn't 下指令，读者会觉得被冒犯。",
                 "fix": "把判断句换成方案句（It might be more workable to…）。"}]
  },
  "recite": {                         # ⑩ 背诵清单（缺省则整节不渲染）
    "h": "背诵清单", "note": "抄下来背，□ 背会一条勾一条",
    "checkbox": true,                 # 每条前缀 □，供学生打卡
    "items": [{"type": "语块", "en": "persist in doing sth",
               "zh": "坚持做某事",
               "scene": "说「坚持不下来」时用；本篇 resist on 是错的。",
               "source": "〔本篇纠错〕"}]
  },
  "teacher": {
    "task_type": "思辨型（表 B）· 校报投稿短文",
    "genre": "投稿短文（非书信，不写 Dear Editor）",
    "tags": [["D2 面子威胁", 3, "I think the way is wrong…"],
             ["B4 论据脱节", 2, "Jogging is good for health."]],
    "four_columns": [{"col": "读者", "verdict": "不合格", "quote": "…", "fix": "…"},
                     {"col": "礼貌", "verdict": "合格", "quote": "", "fix": ""}],
    "ledger": {"dims_sum": 11, "total": 11, "word_count": 89, "word_ok": true,
               "penalties": []},
    "next_band": "第四档差 1 分：把第二条理由从「对谁有好处」推到「为什么非这样不可」。",
    "tips": ["当堂改写一句 D2 句", "拓展五法各练一句"]
  }

行内标记（仅 rewrite.paras 使用，与 PDF 通道一致）：
  ~~原词~~  → 黑色删除线（学生写错的，原样照抄）
  ++新词++  → 黑色加粗（改正后的形式）
  {{标签}}  → 细边框方框小标签（无底色、无彩色）

依赖：pip install python-docx
"""

import json
import re
import sys

from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_LINE_SPACING
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt

import layout as L

TOKEN = re.compile(r"(~~.+?~~|\+\+.+?\+\+|\{\{.+?\}\})")


# ────────────────────────── 低层工具 ──────────────────────────
def set_run(r, size=None, bold=False, strike=False, color=None,
            cn=None, en=None, border=False):
    """统一设置一个 run 的中英文字体、字号与修饰。"""
    size = L.SIZE_BODY if size is None else size
    cn = cn or L.CN
    en = en or L.EN
    r.font.size = Pt(size)
    r.font.bold = bold
    r.font.strike = strike
    r.font.color.rgb = color or L.INK
    r.font.name = en
    rpr = r._element.get_or_add_rPr()
    rf = rpr.find(qn("w:rFonts"))
    if rf is None:
        rf = OxmlElement("w:rFonts")
        rpr.insert(0, rf)
    rf.set(qn("w:ascii"), en)
    rf.set(qn("w:hAnsi"), en)
    rf.set(qn("w:eastAsia"), cn)
    rf.set(qn("w:cs"), en)
    if border:
        bdr = OxmlElement("w:bdr")
        bdr.set(qn("w:val"), "single")
        bdr.set(qn("w:sz"), "4")          # 0.5 pt 细线
        bdr.set(qn("w:space"), "1")
        bdr.set(qn("w:color"), "404040")
        rpr.append(bdr)
    return r


def para(doc, text="", size=None, bold=False, align=None, line=None,
         before=None, after=None, color=None, indent_hang=None, keep_next=False):
    """加一个段落。size/bold/color 作用于整段。"""
    p = doc.add_paragraph()
    pf = p.paragraph_format
    pf.line_spacing_rule = WD_LINE_SPACING.EXACTLY
    pf.line_spacing = Pt(line if line is not None else L.LINE_BODY)
    pf.space_before = Pt(before if before is not None else 0)
    pf.space_after = Pt(after if after is not None else L.SPACE_AFTER_BODY)
    if align is not None:
        p.alignment = align
    if indent_hang:
        left, first = indent_hang
        pf.left_indent = Cm(left)
        pf.first_line_indent = Cm(-first)
    if keep_next:
        pf.keep_with_next = True
    if text:
        set_run(p.add_run(text), size=size, bold=bold, color=color)
    return p


def labeled(doc, label, text, size=None, after=None, hang=None):
    """「标签：正文」，标签加粗。正文可含行内标记以外的纯文本。"""
    p = para(doc, "", size=size, after=after, indent_hang=hang)
    set_run(p.add_run(label + "："), size=size, bold=True)
    add_rich(p, text, size=size)
    return p


def add_rich(p, text, size=None):
    """把 ~~删除~~ / ++加粗++ / {{方框标签}} 渲染成 run。"""
    text = str(text)
    pos = 0
    for m in TOKEN.finditer(text):
        if m.start() > pos:
            set_run(p.add_run(text[pos:m.start()]), size=size)
        tok = m.group(0)
        if tok.startswith("~~"):
            set_run(p.add_run(tok[2:-2]), size=size, strike=True)
        elif tok.startswith("++"):
            set_run(p.add_run(tok[2:-2]), size=size, bold=True)
        else:
            set_run(p.add_run(tok[2:-2].strip()),
                    size=L.SIZE_TAG if size is None else size - 3, border=True)
        pos = m.end()
    if pos < len(text):
        set_run(p.add_run(text[pos:]), size=size)
    return p


def h_section(doc, text, note=""):
    """▶ 小节标题（加粗，段后紧跟内容）。"""
    p = para(doc, "", size=L.SIZE_H, before=L.SPACE_BEFORE_H,
             after=L.SPACE_AFTER_H, line=L.LINE_H, keep_next=True)
    set_run(p.add_run("▶ "), size=L.SIZE_H, bold=True)
    set_run(p.add_run(text), size=L.SIZE_H, bold=True)
    if note:
        set_run(p.add_run("（%s）" % note), size=L.SIZE_H - 1.5, bold=False)
    return p


def h2(doc, text):
    """二级小标题（逻辑提升的拓展法名、语料要点标题）。"""
    return para(doc, text, size=L.SIZE_H2, bold=True,
                before=L.SPACE_BEFORE_H2, after=L.SPACE_AFTER_H2,
                line=L.LINE_BODY, keep_next=True)


def _cell_borders(cell, top=None, bottom=None, left=None, right=None):
    tcpr = cell._tc.get_or_add_tcPr()
    borders = OxmlElement("w:tcBorders")
    for tag, val in (("top", top), ("bottom", bottom),
                     ("left", left), ("right", right)):
        el = OxmlElement("w:" + tag)
        if val is None:
            el.set(qn("w:val"), "none")
        else:
            sz, color = val
            el.set(qn("w:val"), "single")
            el.set(qn("w:sz"), str(sz))
            el.set(qn("w:space"), "0")
            el.set(qn("w:color"), color)
        borders.append(el)
    tcpr.append(borders)


def _cell_text(cell, text, bold=False, align=None, size=None, rich=False):
    cell.text = ""
    p = cell.paragraphs[0]
    pf = p.paragraph_format
    pf.line_spacing_rule = WD_LINE_SPACING.EXACTLY
    pf.line_spacing = Pt(L.LINE_TABLE)
    pf.space_before = Pt(1)
    pf.space_after = Pt(1)
    if align is not None:
        p.alignment = align
    size = size or L.SIZE_TABLE
    if rich:
        add_rich(p, text, size=size)
    else:
        set_run(p.add_run(str(text)), size=size, bold=bold)


def _table_widths(table, widths_cm):
    table.autofit = False
    for row in table.rows:
        for i, w in enumerate(widths_cm):
            if i < len(row.cells):
                row.cells[i].width = Cm(w)


def add_field(paragraph, instr):
    """插入 Word 域代码（PAGE / NUMPAGES）。"""
    r = paragraph.add_run()
    fld = OxmlElement("w:fldChar")
    fld.set(qn("w:fldCharType"), "begin")
    r._element.append(fld)
    r2 = paragraph.add_run()
    it = OxmlElement("w:instrText")
    it.set(qn("xml:space"), "preserve")
    it.text = instr
    r2._element.append(it)
    r3 = paragraph.add_run()
    fld2 = OxmlElement("w:fldChar")
    fld2.set(qn("w:fldCharType"), "end")
    r3._element.append(fld2)
    for rr in (r, r2, r3):
        set_run(rr, size=L.SIZE_FOOT, color=L.GREY)


# ────────────────────────── 各节渲染 ──────────────────────────
def build_header(doc, report):
    stu = report.get("student") or {}
    name = (stu.get("name") or "").strip()
    cls = (stu.get("class_no") or "").strip()
    title = report.get("title") or ("%s-批改报告" % name if name else "应用文写作-批改报告")
    para(doc, title, size=L.SIZE_TITLE, bold=True,
         align=WD_ALIGN_PARAGRAPH.CENTER, line=L.LINE_TITLE, after=2)
    meta = "　".join(x for x in (name, cls) if x)
    if meta:
        para(doc, meta, size=L.SIZE_META, color=L.GREY,
             align=WD_ALIGN_PARAGRAPH.CENTER, after=8)


def build_score(doc, report):
    """② 得分：大字总分＋档位 → 维度表（表头白底黑字，表下不加小字）。"""
    sc = report.get("score") or {}
    dims = sc.get("dims") or []
    if not dims:
        return
    h_section(doc, "得分")

    p = para(doc, "", after=6, line=28)
    set_run(p.add_run(str(sc.get("total", "—"))), size=22, bold=True)
    set_run(p.add_run(" / %s" % sc.get("full", 15)), size=14, color=L.GREY)
    if sc.get("band"):
        set_run(p.add_run("　　" + sc["band"]), size=13, bold=True)

    t = doc.add_table(rows=1, cols=4)
    t.alignment = WD_TABLE_ALIGNMENT.LEFT
    heads = ["维度", "满分", "得分", "给分依据"]
    for i, htxt in enumerate(heads):
        c = t.rows[0].cells[i]
        _cell_text(c, htxt, bold=True,
                   align=WD_ALIGN_PARAGRAPH.CENTER if i in (1, 2) else None)
        _cell_borders(c, top=(4, L.RULE), bottom=(8, L.RULE_DARK),
                      left=(4, L.RULE), right=(4, L.RULE))
    for d in dims:
        row = t.add_row()
        _cell_text(row.cells[0], d.get("name", ""), bold=True)
        _cell_text(row.cells[1], d.get("full", ""), align=WD_ALIGN_PARAGRAPH.CENTER)
        _cell_text(row.cells[2], d.get("got", ""), bold=True,
                   align=WD_ALIGN_PARAGRAPH.CENTER)
        _cell_text(row.cells[3], d.get("why", ""), rich=True)
        for c in row.cells:
            _cell_borders(c, top=(4, L.RULE), bottom=(4, L.RULE),
                          left=(4, L.RULE), right=(4, L.RULE))
    _table_widths(t, [L.COL_DIM, L.COL_FULL, L.COL_GOT, L.COL_WHY])
    # 表下到此为止：不写表外加减、不写合计；「表现反馈」另起第 ③ 节，不接在表下
    para(doc, "", after=2)


def build_rewrite(doc, report):
    """③ 批改结果：学生原文照排 ＋ 行内批注（全黑）。"""
    rw = report.get("rewrite")
    if not rw:
        return
    h_section(doc, "批改结果", rw.get("note", ""))
    paras = rw.get("paras") or ([rw["text"]] if rw.get("text") else [])
    for txt in paras:
        p = para(doc, "", after=3)
        add_rich(p, txt)


def build_language(doc, report):
    """④ 语言提升：两行一对，不写修改原因。"""
    lang = report.get("language")
    if not lang or not lang.get("pairs"):
        return
    h_section(doc, lang.get("h", "语言提升"))
    f_from = lang.get("from", "我的原文")
    f_to = lang.get("to", "语言提升")
    for pr in lang["pairs"]:
        labeled(doc, f_from, pr[0], after=1)
        labeled(doc, f_to, pr[1], after=6)


def build_logic(doc, report):
    """⑤ 逻辑提升：二级小标题（拓展法名）＋ 三行一对。"""
    logic = report.get("logic")
    if not logic or not logic.get("groups"):
        return
    h_section(doc, logic.get("h", "逻辑提升"))
    f_from = logic.get("from", "我的原文")
    f_to = logic.get("to", "语言提升")
    f_why = logic.get("why", "修改原因")
    for g in logic["groups"]:
        if g.get("h"):
            h2(doc, g["h"])
        for pr in g.get("pairs") or []:
            labeled(doc, f_from, pr[0], after=1)
            labeled(doc, f_to, pr[1], after=1)
            if len(pr) > 2 and pr[2]:
                labeled(doc, f_why, pr[2], after=6)
            else:
                para(doc, "", after=4)


def build_essay(doc, report, key, default_h):
    """⑥⑦ 两篇范文。"""
    blk = report.get(key)
    if not blk:
        return
    paras = blk.get("paras") or ([blk["text"]] if blk.get("text") else [])
    if not paras:
        return
    h_section(doc, blk.get("h", default_h))
    for txt in paras:
        para(doc, txt, after=2)
    if blk.get("origin"):
        para(doc, blk["origin"], size=L.SIZE_META, color=L.GREY, after=6)


def build_corpus(doc, report):
    """⑧ 专属语料：每点先【词块】再【语料】／【翻译】，编号一一对应。"""
    cp = report.get("corpus")
    if not cp or not cp.get("points"):
        return
    h_section(doc, cp.get("h", "专属语料"))
    for pt in cp["points"]:
        h2(doc, pt.get("h", ""))
        for it in pt.get("items") or []:
            lab = it.get("label", "语料")
            en = it.get("en", "")
            if it.get("origin"):
                en = "〔%s〕%s" % (it["origin"], en)
            labeled(doc, "【%s】" % lab, en, after=1,
                    hang=(2.6, 2.6))
            if it.get("zh"):
                zh_lab = (it.get("zh_label")
                          or (lab.replace("语料", "翻译")
                              if "语料" in lab else lab + "翻译"))
                labeled(doc, "【%s】" % zh_lab, it["zh"], after=4,
                        hang=(2.6, 2.6))


def build_feedback(doc, report):
    """③ 表现反馈：做得好／待提升，每条「做法或问题 —— 原文引文」＋原因（＋方向）。

    写法纪律（与孙三五原版「优点／待提升已停用」不冲突，见 report-format.md）：
      · 每条必须带 quote（原文或事例）与 why（原因），待提升还要带 fix（方向）；
      · 条目标题写「具体做法／具体问题」，不许拿维度名（内容／语言／结构／格式）当标题；
      · 不许把「可写可不写的手法」写成待提升。
    """
    fb = report.get("feedback") or {}
    good = fb.get("good") or []
    imp = fb.get("improve") or []
    if not good and not imp:
        return
    h_section(doc, fb.get("h", "表现反馈"), fb.get("note", ""))
    if good:
        h2(doc, fb.get("good_label", "做得好"))
        for i, it in enumerate(good, 1):
            _fb_item(doc, i, it, with_fix=False)
    if imp:
        h2(doc, fb.get("improve_label", "待提升"))
        for i, it in enumerate(imp, 1):
            _fb_item(doc, i, it, with_fix=True)


def _fb_item(doc, idx, it, with_fix=False):
    """一条反馈：首行「序号＋做法/问题（加粗）—— 原文引文」，其下原因、方向各一行。"""
    point = (it.get("point") or "").strip()
    quote = (it.get("quote") or "").strip()
    why = (it.get("why") or "").strip()
    fix = (it.get("fix") or "").strip()

    p = para(doc, "", after=1, indent_hang=(0.75, 0.75))
    set_run(p.add_run("%d. " % idx), bold=True)
    set_run(p.add_run(point), bold=True)
    if quote:
        set_run(p.add_run("　——　“%s”" % quote))
    if why:
        pw = labeled(doc, it.get("why_label", "原因"), why, after=1)
        pw.paragraph_format.left_indent = Cm(0.75)
    if with_fix and fix:
        pf = labeled(doc, it.get("fix_label", "方向"), fix, after=4)
        pf.paragraph_format.left_indent = Cm(0.75)
    else:
        para(doc, "", after=3)


def build_recite(doc, report):
    """⑩ 背诵清单：每条「□ 序号【类型】英文」＋含义＋场景（＋例句）＋出处。

    与第 ⑨ 节「专属语料」的分工：专属语料管**这道题**怎么写（按写作部位、必配翻译）；
    背诵清单管**以后每一篇**都能带走（按用途、标含义或使用场景），两者不许整句重复。
    """
    rc = report.get("recite") or {}
    items = rc.get("items") or []
    if not items:
        return
    h_section(doc, rc.get("h", "背诵清单"), rc.get("note", ""))
    box = "□ " if rc.get("checkbox", True) else ""
    for i, it in enumerate(items, 1):
        p = para(doc, "", after=1, indent_hang=(0.75, 0.75))
        set_run(p.add_run("%s%d. " % (box, i)), bold=True)
        if it.get("type"):
            set_run(p.add_run("【%s】" % it["type"]), bold=True)
        set_run(p.add_run(it.get("en", "")))
        for key, lab in (("zh", "含义"), ("scene", "场景"), ("eg", "例句")):
            v = (it.get(key) or "").strip()
            if v:
                pp = labeled(doc, lab, v, after=1)
                pp.paragraph_format.left_indent = Cm(0.75)
        if it.get("source"):
            ps = para(doc, "", after=4)
            ps.paragraph_format.left_indent = Cm(0.75)
            set_run(ps.add_run("出处：%s" % it["source"]),
                    size=L.SIZE_META, color=L.GREY)
        else:
            para(doc, "", after=3)


def build_teacher(doc, report):
    """教师版附录：批改底稿（内部工具，学生版绝不出现）。"""
    tc = report.get("teacher")
    if not tc:
        return
    doc.add_page_break()
    para(doc, "教师批改底稿（内部工具，不下发学生）", size=L.SIZE_H, bold=True,
         align=WD_ALIGN_PARAGRAPH.CENTER, after=8)

    if tc.get("task_type") or tc.get("genre"):
        h2(doc, "题型与体裁判定")
        if tc.get("task_type"):
            labeled(doc, "题型", tc["task_type"], after=2)
        if tc.get("genre"):
            labeled(doc, "体裁", tc["genre"], after=6)

    if tc.get("tags"):
        h2(doc, "错因标签（四层十四类 · 只入统计不重复扣分）")
        t = doc.add_table(rows=1, cols=3)
        for i, htxt in enumerate(["标签", "处数", "典型原句"]):
            _cell_text(t.rows[0].cells[i], htxt, bold=True,
                       align=WD_ALIGN_PARAGRAPH.CENTER if i == 1 else None)
            _cell_borders(t.rows[0].cells[i], top=(4, L.RULE),
                          bottom=(8, L.RULE_DARK), left=(4, L.RULE), right=(4, L.RULE))
        for tag in tc["tags"]:
            row = t.add_row()
            _cell_text(row.cells[0], tag[0], bold=True)
            _cell_text(row.cells[1], tag[1], align=WD_ALIGN_PARAGRAPH.CENTER)
            _cell_text(row.cells[2], tag[2] if len(tag) > 2 else "", rich=True)
            for c in row.cells:
                _cell_borders(c, top=(4, L.RULE), bottom=(4, L.RULE),
                              left=(4, L.RULE), right=(4, L.RULE))
        _table_widths(t, [4.2, 1.6, L.CONTENT_W_CM - 5.8])
        para(doc, "", after=4)

    if tc.get("four_columns"):
        h2(doc, "四栏取证（读者／礼貌／共情／信息 · 填「不合格」必须引原句）")
        t = doc.add_table(rows=1, cols=4)
        for i, htxt in enumerate(["栏", "判定", "原句证据", "改法"]):
            _cell_text(t.rows[0].cells[i], htxt, bold=True,
                       align=WD_ALIGN_PARAGRAPH.CENTER if i == 1 else None)
            _cell_borders(t.rows[0].cells[i], top=(4, L.RULE),
                          bottom=(8, L.RULE_DARK), left=(4, L.RULE), right=(4, L.RULE))
        for fc in tc["four_columns"]:
            row = t.add_row()
            _cell_text(row.cells[0], fc.get("col", ""), bold=True)
            _cell_text(row.cells[1], fc.get("verdict", ""),
                       align=WD_ALIGN_PARAGRAPH.CENTER)
            _cell_text(row.cells[2], fc.get("quote", "") or "—", rich=True)
            _cell_text(row.cells[3], fc.get("fix", "") or "—", rich=True)
            for c in row.cells:
                _cell_borders(c, top=(4, L.RULE), bottom=(4, L.RULE),
                              left=(4, L.RULE), right=(4, L.RULE))
        _table_widths(t, [1.6, 1.6, 5.2, L.CONTENT_W_CM - 8.4])
        para(doc, "", after=4)

    if tc.get("ledger"):
        h2(doc, "评分账目（Σ 维度分必须等于实得总分）")
        lg = tc["ledger"]
        labeled(doc, "维度合计", lg.get("dims_sum", ""), after=1)
        labeled(doc, "实得总分", lg.get("total", ""), after=1)
        labeled(doc, "词数", "%s 词（%s）" % (
            lg.get("word_count", "—"),
            "达 80 词标准，表外不减分" if lg.get("word_ok", True) else "不足 80 词"), after=1)
        pens = lg.get("penalties") or []
        labeled(doc, "表外加减", "；".join(pens) if pens else "无", after=6)

    if tc.get("next_band"):
        h2(doc, "下一档差什么（只在本子里算，不写进学生版）")
        para(doc, tc["next_band"], after=6)

    if tc.get("tips"):
        h2(doc, "讲评建议")
        for i, tip in enumerate(tc["tips"], 1):
            para(doc, "%d. %s" % (i, tip), after=2)


# ────────────────────────── 组装 ──────────────────────────
def build(report, edition="student"):
    doc = Document()

    sec = doc.sections[0]
    sec.page_width, sec.page_height = L.PAGE_W, L.PAGE_H
    sec.top_margin, sec.bottom_margin = L.MARGIN_T, L.MARGIN_B
    sec.left_margin, sec.right_margin = L.MARGIN_L, L.MARGIN_R

    st = doc.styles["Normal"]
    st.font.name = L.EN
    st.font.size = Pt(L.SIZE_BODY)
    st.element.rPr.rFonts.set(qn("w:eastAsia"), L.CN)

    cp = doc.core_properties
    cp.title = report.get("title") or L.DOC_TITLE
    cp.author = L.DOC_AUTHOR
    cp.comments = "edition=%s" % edition

    build_header(doc, report)
    build_score(doc, report)
    build_feedback(doc, report)
    build_rewrite(doc, report)
    build_language(doc, report)
    build_logic(doc, report)
    build_essay(doc, report, "essay_personal", "个性化范文")
    build_essay(doc, report, "essay_model", "范文")
    build_corpus(doc, report)
    build_recite(doc, report)

    if edition == "teacher":
        build_teacher(doc, report)

    # 页脚：第 N 页 / 共 M 页
    footer = doc.sections[0].footer
    fp = footer.paragraphs[0]
    fp.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    set_run(fp.add_run("第 "), size=L.SIZE_FOOT, color=L.GREY)
    add_field(fp, " PAGE ")
    set_run(fp.add_run(" 页 / 共 "), size=L.SIZE_FOOT, color=L.GREY)
    add_field(fp, " NUMPAGES ")
    set_run(fp.add_run(" 页"), size=L.SIZE_FOOT, color=L.GREY)

    return doc


def main():
    args = sys.argv[1:]
    if not args:
        print("用法: python build_docx.py report.json -o out.docx [--edition student|teacher]")
        sys.exit(1)
    json_path = args[0]
    out_path = args[args.index("-o") + 1] if "-o" in args else "应用文批改单.docx"
    edition = "student"
    if "--edition" in args:
        edition = args[args.index("--edition") + 1]

    with open(json_path, "r", encoding="utf-8") as f:
        report = json.load(f)

    doc = build(report, edition)
    doc.save(out_path)
    print("已生成: %s　版本=%s　正文 %.1fpt　行距 %.0f 磅"
          % (out_path, edition, L.SIZE_BODY, L.LINE_BODY))


if __name__ == "__main__":
    main()
