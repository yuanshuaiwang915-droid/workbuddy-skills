#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
make_report_pdf.py —— 应用文批改报告（学生版）→ 可打印 PDF

版式（2026-11-17 晚十一定稿，全黑白、方框批注、无评语、无优缺点段）：
  ① 顶部居中「姓名-批改报告」
  ② ▶ 得分（大字总分＋档位 → 维度表：维度／满分／得分／给分依据；**表头白底黑字，不许深色底**；
     **表下不加小字，表后不接「优点／待提升」**）
  ③ ▶ 批改结果（要求 80 词，共写 89 词）→ 学生原文全篇，行内批注**全黑**：
       删除线＝学生原词；加粗＝改正；方框小标签＝错因（细边框，无底色）
  ④ ▶ 语言提升（我的原文／语言提升 两行一对，不写修改原因）
  ⑤ ▶ 逻辑提升（二级小标题 → 我的原文／语言提升／修改原因 三行一对）
  ⑥ ▶ 个性化范文（在学生思路上改）
  ⑦ ▶ 范文（教师自撰标准范文）
  ⑧ ▶ 专属语料（要点 N → 【词块】／【语料1】英文／【翻译1】中文；**要点里须有取自第 ⑦ 节范文的可套用句**）
  页脚：右下「第 N 页 / 共 M 页」

正文默认 9.5pt，无衬线（STHeitiSC），与样张一致；自动折行、行距、段距按样张比例。

用法:
  python make_report_pdf.py report.json -o 林勇辰-批改报告.pdf
  python make_report_pdf.py report.json -o out.pdf --size 10

report.json（除 title 外均可缺省）:
{
  "title": "应用文写作",                       # 顶部标题；缺省用「姓名-批改报告」
  "student": {"name": "林勇辰", "class_no": "高三(2)"},

  "score": {                                   # ② 得分（缺省则不渲染本节）
    "total": 11, "full": 15, "band": "第四档（10–12 分）",
    "dims": [                                  # 交际型 4 维、思辨型 5 维，合计＝total
      {"name": "内容要点", "full": 6, "got": 4, "why": "三个要点齐；原因只写兴趣不足，未点「难坚持」"},
      {"name": "语言表达", "full": 5, "got": 3, "why": "……"}
    ],
    "adjust": [],                               # 已停用（80 词即达标，报告不再写表外加减与总账）
    "note": ""
  },

  "pros_cons": {},                             # 已停用（2026-11-17 晚十一）：不渲染，字段留着不报错

  "sections": [],                              # 已停用（旧的三节详述，同样不渲染）

  "rewrite": {
    "note": "共写 89 词",                       # 只报实写词数；不许写「比要求少」「未达 110」之类
    "tail": 2,                                 # 末尾几段捆绑不拆（落款两行＝2；想让结尾句跟落款一起换页就写 3）
    "paras": ["Initially, we held ... improve ~~students~~ ++students'++ {{拼写错误}} English skills. ..."]
  },

  "language": {"h": "语言提升", "from": "我的原文", "to": "语言提升",
               "pairs": [["原句", "升格句"], ["原句", "升格句"]]},

  "logic": {"h": "逻辑提升", "from": "我的原文", "to": "语言提升", "why": "修改原因",
            "groups": [{"h": "逻辑衔接词", "pairs": [["原句", "升格句", "修改原因"]]}]},

  "essay_personal": {"h": "个性化范文", "paras": ["Dear Ms. Green,", "……", "Yours,", "Li Hua"],
                     "origin": "首尾句取用：建议信·篇首①／篇尾①"},
  "essay_model":    {"h": "范文", "paras": ["Dear Ms. Green,", "……", "Yours,", "Li Hua"],
                     "origin": "教师自撰；第 ⑩ 节要点3 的语料即取自本篇"},

  "corpus": {"h": "专属语料",
             "points": [{"h": "要点1：开头段——交代来信目的",
                         "items": [{"label": "词块", "en": "persist in doing sth", "zh": ""},
                                   {"label": "语料1", "en": "……", "zh": "……",
                                    "origin": "建议信·篇首①"}]}]}
}

行内标记（仅 rewrite.paras 使用）:
  ~~原词~~  → 黑色删除线（学生写错的）
  ++新词++  → 黑色加粗（改正后的）
  {{标签}}  → 细边框方框小标签（拼写错误／单复数错误／词性误用／介词错误……）
  全部黑色，不用彩色，便于黑白打印。

依赖: pip install reportlab
"""
"""
【来源】本脚本原样取自 SunSanwu-appliedwriting-grade（作者 sunsanwu 孙三五）。
王源帅版保留其全部功能作为 PDF 备用通道；主产出见同目录 build_docx.py。
"""


import hashlib
import io
import json
import os
import re
import sys
import tempfile

import reportlab
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.cidfonts import UnicodeCIDFont
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen import canvas as pdfcanvas
from reportlab.platypus import (BaseDocTemplate, Frame, KeepTogether, PageTemplate,
                                Paragraph, Spacer, Table, TableStyle)

# ---------------- 字体 ----------------
REG, BOLD = "STSong-Light", "STSong-Light"

# 黑体探测：Mac 原路径优先，Windows 用系统黑体/雅黑（跨平台适配）
def _pick_hei():
    for _p in ("/System/Library/Fonts/STHeiti Medium.ttc",
               r"C:\Windows\Fonts\simhei.ttf",
               r"C:\Windows\Fonts\msyh.ttc"):
        if os.path.exists(_p):
            return _p
    return None

_HEI_L = _pick_hei()                                    # 黑体（简体）——正文与标题
_HEI_B = _HEI_L
_HEI_INDEX = 1 if (_HEI_L and "STHeiti" in _HEI_L) else 0  # Mac TTC 用子字体1，Windows 用0


def _init_fonts():
    """样张是无衬线（黑体），正文／标题都用 STHeitiSC。"""
    global REG, BOLD
    if os.path.exists(_HEI_L):
        try:
            pdfmetrics.registerFont(TTFont("HeiReg", _HEI_L, subfontIndex=_HEI_INDEX))
            pdfmetrics.registerFont(TTFont("HeiBold", _HEI_B, subfontIndex=_HEI_INDEX))
            pdfmetrics.registerFontFamily("HeiReg", normal="HeiReg", bold="HeiBold",
                                          italic="HeiReg", boldItalic="HeiBold")
            pdfmetrics.registerFontFamily("HeiBold", normal="HeiBold", bold="HeiBold",
                                          italic="HeiBold", boldItalic="HeiBold")
            REG, BOLD = "HeiReg", "HeiBold"
            return
        except Exception:
            pass
    pdfmetrics.registerFont(UnicodeCIDFont("STSong-Light"))
    REG = BOLD = "STSong-Light"


_init_fonts()

# ---------------- 版式常量 ----------------
MARGIN_X = 15 * mm
MARGIN_T = 13 * mm
MARGIN_B = 13 * mm
PAGE_W, PAGE_H = A4
CONTENT_W = PAGE_W - 2 * MARGIN_X

INK = colors.HexColor("#111111")
NAVY = colors.HexColor("#1A2B3C")      # ▶ 小节标题
BLUE = colors.HexColor("#2B6CD4")      # 三角标记
GREY = colors.HexColor("#7A7A7A")
RULE = colors.HexColor("#DDDDDD")
INK_H = "#111111"                      # 批注一律黑


def styles(size):
    base = ParagraphStyle(
        "base", fontName=REG, fontSize=size, leading=size * 1.43,
        textColor=INK, wordWrap="CJK", spaceAfter=size * 0.22,
    )
    return {
        "base": base,
        "body": ParagraphStyle("body", parent=base),
        # 顶部标题
        "doc": ParagraphStyle("doc", parent=base, fontName=BOLD, fontSize=size + 5.2,
                              leading=(size + 5.2) * 1.30, alignment=1,
                              spaceAfter=size * 0.55),
        # ▶ 小节标题
        "h": ParagraphStyle("h", parent=base, fontName=BOLD, fontSize=size + 1.1,
                            leading=(size + 1.1) * 1.45, textColor=NAVY, keepWithNext=1,
                            spaceBefore=size * 0.56, spaceAfter=size * 0.22),
        # 旧字段：三节详述（已停用，见 report-format.md 第四节）
        "h2": ParagraphStyle("h2", parent=base, fontName=BOLD, fontSize=size + 0.6,
                             leading=(size + 0.6) * 1.45, textColor=INK,
                             spaceBefore=size * 0.48, spaceAfter=size * 0.08),
        # 二级小标题（逻辑衔接词）
        "h3": ParagraphStyle("h3", parent=base, fontName=BOLD, fontSize=size,
                             leading=size * 1.5, textColor=INK, keepWithNext=1,
                             spaceBefore=size * 0.20, spaceAfter=size * 0.04),
        # 【语料1】悬挂缩进
        "hang": ParagraphStyle("hang", parent=base, leading=size * 1.38,
                               leftIndent=size * 5.1,
                               firstLineIndent=-size * 5.1, spaceAfter=size * 0.06),
        "essay": ParagraphStyle("essay", parent=base, spaceAfter=size * 0.14),
        "meta": ParagraphStyle("meta", parent=base, fontSize=size - 0.6,
                               textColor=GREY, spaceAfter=size * 0.2),
    }


def esc(t):
    return (str(t).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;"))


def cjk_space(t):
    """中英文之间补一个细空格，读起来不粘连。"""
    t = re.sub(r"(?<=[\u4e00-\u9fa5])(?=[A-Za-z0-9])", " ", t)
    t = re.sub(r"(?<=[A-Za-z0-9%?!.,;:])(?=[\u4e00-\u9fa5])", " ", t)
    return t


TOKEN = re.compile(r"(~~.+?~~|\+\+.+?\+\+|\{\{.+?\}\})")

# 方框标签：reportlab 的段落不支持内联边框，改用它支持的 <img>——
# 用 PIL 把「细边框 + 字」画成一张小图，再按原始字号贴回行内。
_TAG_DIR = os.path.join(tempfile.gettempdir(), "awg_tagbox")
_TAG_CACHE = {}
_TAG_SS = 9.0                     # 每 pt 画 9 像素，缩小后自带抗锯齿


def _tag_img(text, size):
    """{{标签}} → 方框图。返回 (路径, 宽 pt, 高 pt)。"""
    key = (text, round(size, 2))
    if key in _TAG_CACHE:
        return _TAG_CACHE[key]
    from PIL import Image, ImageDraw, ImageFont

    fs = size * 0.84                        # 标签字号略小于正文
    pad_x, pad_y, bw = size * 0.16, size * 0.05, 0.42
    side = size * 0.13                      # 图片左右留白：把「框与前后字」的间距画进图里，避免行内空格被吞
    ss = _TAG_SS
    # 跨平台：Mac TTC 用 index=1，Windows TTC/TTF 用 index=0
    _p = _HEI_L or r"C:\Windows\Fonts\simhei.ttf"
    font = ImageFont.truetype(_p, int(round(fs * ss)), index=_HEI_INDEX)
    asc, desc = font.getmetrics()
    bb = font.getbbox(text)
    tw = max(1, bb[2] - bb[0])
    box_w = int(round(tw + 2 * pad_x * ss))
    w = box_w + 2 * int(round(side * ss))
    h = int(round((asc + desc) + 2 * pad_y * ss))
    img = Image.new("RGB", (w, h), "white")
    d = ImageDraw.Draw(img)
    x0 = int(round(side * ss))
    d.rectangle([x0, 0, x0 + box_w - 1, h - 1], outline=(60, 60, 60),
                width=max(1, int(round(bw * ss))))
    d.text((x0 + pad_x * ss - bb[0], pad_y * ss), text, font=font, fill=(17, 17, 17))

    os.makedirs(_TAG_DIR, exist_ok=True)
    path = os.path.join(_TAG_DIR, "%s.png" % hashlib.md5(
        ("%s|%.2f" % (text, size)).encode("utf-8")).hexdigest())
    img.save(path)
    _TAG_CACHE[key] = (path, w / ss, h / ss)
    return _TAG_CACHE[key]


def rich(text, size):
    """行内标记 → 富文本（全黑）：删词删除线 / 新词加粗 / {{标签}} 细边框方框。"""
    text = str(text)
    out, pos = [], 0
    for m in TOKEN.finditer(text):
        if m.start() > pos:
            out.append(esc(text[pos:m.start()]))
        tok = m.group(0)
        if tok.startswith("~~"):
            out.append("<strike>%s</strike>" % esc(tok[2:-2]))
        elif tok.startswith("++"):
            out.append("<b>%s</b>" % esc(tok[2:-2]))
        else:
            # reportlab 5.x 的 CJK 断行器遇行内 <img> 会生成空片而崩溃；
            # 5.x 上改用全角方括号［］（本身就是细线方框、全黑、无底色），
            # 视觉与打印效果等价且规避 bug；老版本仍用 PIL 方框图。
            try:
                _v = int(reportlab.Version.split(".")[0])
            except Exception:
                _v = 4
            if _v >= 5:
                out.append("［%s］" % esc(tok[2:-2].strip()))
            else:
                path, w, h = _tag_img(tok[2:-2].strip(), size)
                out.append('<img src="%s" width="%.2f" height="%.2f" valign="%.2f"/>'
                           % (path, w, h, -size * 0.29))
        pos = m.end()
    if pos < len(text):
        out.append(esc(text[pos:]))
    return "".join(out)


def P(text, st, bold_label=None, label_size=None):
    """「标签：正文」，标签加粗。"""
    body = cjk_space(esc(text)).replace("\n", " ")
    if bold_label:
        body = "<b>%s：</b>%s" % (esc(bold_label), body)
    return Paragraph(body, st)


def h_title(text, note="", size=9.5):
    """▶ 小节标题：蓝色实心三角 + 深色粗体；括号内说明用常规字重。"""
    out = '<font color="#2B6CD4">\u25b6</font> %s' % esc(text)
    if note:
        out += '<font name="%s" size="%.1f">（%s）</font>' % (REG, size + 0.4, esc(note))
    return out


def score_block(report, size):
    """② 得分：大字总分 + 档位 → 维度表（维度／满分／得分／给分依据）→ 表外加减项。"""
    sc = report.get("score") or {}
    dims = sc.get("dims") or []
    if not dims:
        return []

    total = sc.get("total")
    full = sc.get("full", 15)
    band = sc.get("band", "")

    tiny = size - 0.9
    cell = ParagraphStyle("cell", fontName=REG, fontSize=tiny, leading=tiny * 1.30,
                          textColor=INK, wordWrap="CJK", spaceAfter=0)
    cellc = ParagraphStyle("cellc", parent=cell, alignment=1)
    cellb = ParagraphStyle("cellb", parent=cell, fontName=BOLD)
    cellbc = ParagraphStyle("cellbc", parent=cellb, alignment=1)
    head = ParagraphStyle("head", parent=cell, fontName=BOLD, textColor=INK)
    headc = ParagraphStyle("headc", parent=head, alignment=1)

    S = [Paragraph(h_title("得分"), styles(size)["h"])]

    # 大字总分 + 档位
    big = '<font name="%s" size="%.1f" color="#1A2B3C">%s</font>' % (
        BOLD, size + 6.6, esc(total if total is not None else "—"))
    big += '<font name="%s" size="%.1f" color="#7A7A7A"> / %s</font>' % (REG, size + 1.2, esc(full))
    if band:
        big += '　　　<font name="%s" size="%.1f" color="#2B6CD4">%s</font>' % (BOLD, size + 0.8, esc(band))
    line = ParagraphStyle("bigscore", fontName=REG, fontSize=size, leading=(size + 6.6) * 1.22,
                          textColor=INK, wordWrap="CJK", spaceAfter=size * 0.34)
    S.append(Paragraph(big, line))

    # 维度表
    rows = [[Paragraph("维度", head), Paragraph("满分", headc),
             Paragraph("得分", headc), Paragraph("给分依据", head)]]
    for d in dims:
        got, dfull = d.get("got"), d.get("full")
        got_txt = '<font name="%s">%s</font>' % (BOLD, esc(got))
        rows.append([Paragraph(esc(d.get("name", "")), cellb),
                     Paragraph(esc(dfull), cellc),
                     Paragraph(got_txt, cellbc),
                     Paragraph(cjk_space(esc(d.get("why", ""))), cell)])

    tbl = Table(rows, colWidths=[26 * mm, 12 * mm, 12 * mm, CONTENT_W - 50 * mm],
                hAlign="LEFT", repeatRows=1)
    tbl.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.white),
        ("GRID", (0, 0), (-1, -1), 0.4, RULE),
        ("LINEBELOW", (0, 0), (-1, 0), 0.7, colors.HexColor("#8A8A8A")),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#FAFAFA")]),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("LEFTPADDING", (0, 0), (-1, -1), 3.2),
        ("RIGHTPADDING", (0, 0), (-1, -1), 3.2),
        ("TOPPADDING", (0, 0), (-1, -1), 1.8),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 1.8),
    ]))
    S.append(tbl)
    return S


def build_story(report, size):
    st = styles(size)
    S = []

    # ① 顶部标题
    stu = report.get("student") or {}
    name = (stu.get("name") or "").strip()
    title = report.get("title")
    if not title:
        title = "%s-批改报告" % name if name else "应用文写作-批改报告"
    S.append(Paragraph(esc(title), st["doc"]))

    # ② 得分（维度表 + 给分依据）→ 表后直接进批改结果
    #    「优点／待提升」两行已停用：得分表的给分依据已逐维写过，再写一对就是重复
    S.extend(score_block(report, size))

    # ③ 批改结果（学生原文 + 行内批注，全黑）
    rw = report.get("rewrite")
    if rw:
        S.append(KeepTogether([Paragraph(h_title("批改结果", rw.get("note", ""), size),
                                         st["h"])]))
        paras = rw.get("paras") or ([rw["text"]] if rw.get("text") else [])
        tail_n = int(rw.get("tail", 2)) if len(paras) >= 4 else 0   # 落款两行不拆（称呼不算）
        rw_body = st["body"]
        for p in paras[:len(paras) - tail_n]:
            S.append(Paragraph(rich(p, size), rw_body))
        if tail_n:
            tight = ParagraphStyle("rwtail", parent=rw_body, spaceAfter=0)
            S.append(KeepTogether([Paragraph(rich(p, size), tight)
                                   for p in paras[len(paras) - tail_n:]]))

    # ④ 语言提升
    lang = report.get("language")
    if not lang:
        up = [g for g in (report.get("upgrades") or [])
              if g.get("h", "").endswith("语言提升") or g.get("h") == "语言提升"]
        if up:
            lang = {"h": up[0].get("h", "语言提升"),
                    "from": up[0].get("from", "我的原文"),
                    "to": up[0].get("to", "语言提升"),
                    "pairs": up[0].get("pairs")}
    if lang and lang.get("pairs"):
        f_from = lang.get("from", "我的原文")
        f_to = lang.get("to", "语言提升")
        S.append(KeepTogether([Paragraph(h_title(lang.get("h", "语言提升")), st["h"])]))
        for pr in lang["pairs"]:
            S.append(P(pr[0], st["body"], bold_label=f_from))
            S.append(P(pr[1], st["body"], bold_label=f_to))
            S.append(Spacer(1, size * 0.20))

    # ⑤ 逻辑提升（二级小标题 + 三行）
    logic = report.get("logic")
    if logic and logic.get("groups"):
        f_from = logic.get("from", "我的原文")
        f_to = logic.get("to", "语言提升")
        f_why = logic.get("why", "修改原因")
        S.append(KeepTogether([Paragraph(h_title(logic.get("h", "逻辑提升")), st["h"])]))
        for g in logic["groups"]:
            head = [Paragraph(esc(g.get("h", "")), st["h3"])] if g.get("h") else []
            body = []
            for pr in g.get("pairs") or []:
                body.append(P(pr[0], st["body"], bold_label=f_from))
                body.append(P(pr[1], st["body"], bold_label=f_to))
                if len(pr) > 2 and pr[2]:
                    body.append(P(pr[2], st["body"], bold_label=f_why))
                body.append(Spacer(1, size * 0.22))
            S.append(KeepTogether(head + body))

    # ⑥⑦ 两篇范文（个性化范文 + 教师自撰范文，范文必出）
    for key, default_h in (("essay_personal", "个性化范文"), ("essay_model", "范文")):
        blk = report.get(key)
        if not blk:
            continue
        paras = blk.get("paras") or ([blk["text"]] if blk.get("text") else [])
        if not paras:
            continue
        S.append(Paragraph(h_title(blk.get("h", default_h)), st["h"]))
        tail_n = 2 if len(paras) >= 4 else 0     # 落款两行不拆
        for p in paras[:len(paras) - tail_n]:
            S.append(Paragraph(cjk_space(esc(p)), st["essay"]))
        if tail_n:
            tight = ParagraphStyle("tail", parent=st["essay"], spaceAfter=0)
            S.append(KeepTogether([Paragraph(cjk_space(esc(p)), tight)
                                   for p in paras[len(paras) - tail_n:]]))
        if blk.get("origin"):
            S.append(Paragraph(esc(blk["origin"]),
                               ParagraphStyle("org", parent=st["meta"], fontSize=size - 1.1,
                                              leading=(size - 1.1) * 1.42,
                                              spaceBefore=size * 0.1)))

    # ⑧ 专属语料（含取自范文的可套用句，标〔范文〕）
    cp = report.get("corpus")
    if cp and cp.get("points"):
        S.append(KeepTogether([Paragraph(h_title(cp.get("h", "专属语料")), st["h"])]))
        for pt in cp["points"]:
            S.append(Paragraph(esc(pt.get("h", "")), st["h3"]))
            for it in pt.get("items") or []:
                lab = it.get("label", "语料")
                en = cjk_space(esc(it.get("en", "")))
                if it.get("origin"):      # 出处放在句前，避免在句末被切成两行
                    en = '<font name="%s" size="%.1f" color="#7A7A7A">〔%s〕</font>%s' % (
                        REG, size - 1.3, esc(it["origin"]), en)
                S.append(Paragraph("<b>【%s】</b>%s" % (esc(lab), en), st["hang"]))
                if it.get("zh"):
                    zh_lab = (it.get("zh_label")
                              or (lab.replace("语料", "翻译") if "语料" in lab else lab + "翻译"))
                    S.append(Paragraph("<b>【%s】</b>%s" % (esc(zh_lab),
                                                           esc(it["zh"])), st["hang"]))

    return S


class NumberedCanvas(pdfcanvas.Canvas):
    """两遍绘制页脚：第 N 页 / 共 M 页。"""

    def __init__(self, *a, **kw):
        pdfcanvas.Canvas.__init__(self, *a, **kw)
        self._saved = []

    def showPage(self):
        self._saved.append(dict(self.__dict__))
        self._startPage()

    def save(self):
        total = len(self._saved)
        for state in self._saved:
            self.__dict__.update(state)
            self._footer(total)
            pdfcanvas.Canvas.showPage(self)
        pdfcanvas.Canvas.save(self)

    def _footer(self, total):
        self.saveState()
        self.setStrokeColor(RULE)
        self.setLineWidth(0.4)
        self.line(MARGIN_X, MARGIN_B - 4.2 * mm, PAGE_W - MARGIN_X, MARGIN_B - 4.2 * mm)
        self.setFont(REG, 7.6)
        self.setFillColor(GREY)
        self.drawRightString(PAGE_W - MARGIN_X, MARGIN_B - 8.4 * mm,
                             "第 %d 页 / 共 %d 页" % (self._pageNumber, total))
        self.restoreState()


def build(report, size):
    buf = io.BytesIO()
    doc = BaseDocTemplate(
        buf, pagesize=A4,
        leftMargin=MARGIN_X, rightMargin=MARGIN_X,
        topMargin=MARGIN_T, bottomMargin=MARGIN_B,
        title=report.get("title", "应用文批改报告"),
        author=(report.get("student") or {}).get("name", ""),
    )
    frame = Frame(MARGIN_X, MARGIN_B, CONTENT_W,
                  PAGE_H - MARGIN_T - MARGIN_B, id="main",
                  leftPadding=0, rightPadding=0, topPadding=0, bottomPadding=0)
    doc.addPageTemplates([PageTemplate(id="all", frames=[frame])])
    doc.build(build_story(report, size), canvasmaker=NumberedCanvas)
    return buf


def page_count(pdf_bytes):
    try:
        import pymupdf
        return len(pymupdf.open(stream=pdf_bytes, filetype="pdf"))
    except Exception:
        return pdf_bytes.count(b"/Type /Page") - pdf_bytes.count(b"/Type /Pages")


def main():
    if len(sys.argv) < 2:
        print("用法: python make_report_pdf.py report.json -o out.pdf [--size 9.5]")
        sys.exit(1)

    args = sys.argv[1:]
    json_path = args[0]
    out_path = args[args.index("-o") + 1] if "-o" in args else "应用文批改报告.pdf"
    size = 9.5
    if "--size" in args:
        size = float(args[args.index("--size") + 1])

    with open(json_path, "r", encoding="utf-8") as f:
        report = json.load(f)

    buf = build(report, size)
    data = buf.getvalue()
    with open(out_path, "wb") as f:
        f.write(data)

    print("已生成: %s　字号 %.1fpt　共 %d 页" % (out_path, size, page_count(data)))


if __name__ == "__main__":
    main()
