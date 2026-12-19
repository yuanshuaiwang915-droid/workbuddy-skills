# ============================================================
# 模板：读后续写任务单 + 参考答案 Word 生成脚本（技能内置版）
# 用法：换新试题时，复制本脚本到工作区，只改「===== 任务单 A/B/C =====」
#       与「===== 参考答案 =====」四大内容区的文案；helpers 区一般不动。
# 可调常量集中在下方（色板/字体/版宽），改完即可影响全部产物。
# 运行解释器：~/.workbuddy/binaries/python/envs/default/bin/python3
# ============================================================
# -*- coding: utf-8 -*-
"""把《图形化任务单》《参考答案与分层范文》重建为可编辑的 Word 版本。
图形组织器用 Word 原生表格 + 底纹 + 虚线边框实现，保持视觉语义不变：
绿=原文/预填，琥珀=续写/桥接，灰虚线=学生填写。"""
import re
from docx import Document
from docx.shared import Pt, Cm, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

GREEN, LGREEN, AMBER, LAMBER = "3B6D11", "EAF3DE", "854F0B", "FAEEDA"
TEXT, GRAYT, HINT, FGRAY, BGRAY = "2C2C2A", "5F5E5A", "888780", "F7F6F2", "B4B2A9"
CN, EN = "微软雅黑", "Georgia"

def set_run(r, size=10.5, bold=False, color=TEXT, font=CN, italic=False):
    r.font.size = Pt(size); r.font.bold = bold; r.font.italic = italic
    r.font.color.rgb = RGBColor.from_string(color)
    r.font.name = font
    rPr = r._element.get_or_add_rPr()
    rf = rPr.find(qn("w:rFonts"))
    if rf is None:
        rf = OxmlElement("w:rFonts"); rPr.append(rf)
    rf.set(qn("w:eastAsia"), CN if font != EN else CN)

def para(container, parts, size=10.5, color=TEXT, font=CN, align=None,
         space_before=0, space_after=4, line=1.35):
    """parts: str 或 [(text, {bold,color,size,font,italic}), ...]"""
    p = container.add_paragraph()
    p.paragraph_format.space_before = Pt(space_before)
    p.paragraph_format.space_after = Pt(space_after)
    p.paragraph_format.line_spacing = line
    if align: p.alignment = align
    if isinstance(parts, str): parts = [(parts, {})]
    for text, st in parts:
        r = p.add_run(text)
        set_run(r, size=st.get("size", size), bold=st.get("bold", False),
                color=st.get("color", color), font=st.get("font", font),
                italic=st.get("italic", False))
    return p

def p_bottom(p, color=BGRAY, sz=6):
    pPr = p._p.get_or_add_pPr(); pbdr = OxmlElement("w:pBdr")
    b = OxmlElement("w:bottom"); b.set(qn("w:val"), "single")
    b.set(qn("w:sz"), str(sz)); b.set(qn("w:color"), color)
    pbdr.append(b); pPr.append(pbdr)

def sh(cell, hexcolor):
    tcPr = cell._tc.get_or_add_tcPr()
    e = OxmlElement("w:shd"); e.set(qn("w:val"), "clear"); e.set(qn("w:fill"), hexcolor)
    tcPr.append(e)

def borders(cell, color, sz=8, dashed=False):
    tcPr = cell._tc.get_or_add_tcPr(); tb = OxmlElement("w:tcBorders")
    for s in ("top", "left", "bottom", "right"):
        e = OxmlElement(f"w:{s}")
        e.set(qn("w:val"), "dashed" if dashed else "single")
        e.set(qn("w:sz"), str(sz)); e.set(qn("w:color"), color)
        tb.append(e)
    tcPr.append(tb)

def cmargins(cell, t=70, b=70, l=130, r=130):
    tcPr = cell._tc.get_or_add_tcPr(); m = OxmlElement("w:tcMar")
    for tag, v in (("top", t), ("left", l), ("bottom", b), ("right", r)):
        e = OxmlElement(f"w:{tag}"); e.set(qn("w:w"), str(v)); e.set(qn("w:type"), "dxa")
        m.append(e)
    tcPr.append(m)

def box_table(doc, width_cm, fill, border, dashed=False, content=None):
    t = doc.add_table(rows=1, cols=1)
    t.alignment = WD_TABLE_ALIGNMENT.CENTER; t.autofit = False
    t.columns[0].width = Cm(width_cm)
    c = t.cell(0, 0); c.width = Cm(width_cm)
    if fill: sh(c, fill)
    if border: borders(c, border, dashed=dashed)
    cmargins(c)
    if content: content(c)
    return t

def gap(doc, pts=4):
    p = doc.add_paragraph(); p.paragraph_format.space_after = Pt(0)
    p.paragraph_format.space_before = Pt(0)
    r = p.add_run(" "); set_run(r, size=pts)
    return p

def connector(doc, label="↓ so", color=GREEN):
    para(doc, [(label, {"bold": True, "color": color})], size=10,
         align=WD_ALIGN_PARAGRAPH.CENTER, space_after=1)

def step_head(doc, en, zh):
    para(doc, [(en, {"bold": True, "color": GREEN}), ("　" + zh, {"size": 9.5, "color": HINT})],
         size=11.5, space_before=8, space_after=3)

def title_bar(doc, title, tag):
    p = para(doc, [(title, {"bold": True, "size": 16}), ("　　" + tag, {"size": 9, "color": HINT})],
             space_after=2)
    p_bottom(p, GREEN, 14)

def footer(doc, page, total=3):
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(6)
    r1 = p.add_run("读后续写 · The Wildflower Patch".ljust(60))
    set_run(r1, size=8.5, color=HINT)
    r2 = p.add_run(f"{page} / {total}")
    set_run(r2, size=8.5, color=HINT)
    p.alignment = WD_ALIGN_PARAGRAPH.RIGHT

def setup(doc):
    s = doc.sections[0]
    s.page_width, s.page_height = Cm(21), Cm(29.7)
    s.top_margin = s.bottom_margin = Cm(1.5)
    s.left_margin = s.right_margin = Cm(1.5)
    st = doc.styles["Normal"]; st.font.size = Pt(10.5); st.font.name = CN
    st.element.rPr.rFonts.set(qn("w:eastAsia"), CN)

def ruled_lines(doc, n=6):
    def content(cell):
        cell.paragraphs[0]._p.getparent().remove(cell.paragraphs[0]._p)
        for i in range(n):
            p = cell.add_paragraph(); p.paragraph_format.space_after = Pt(16)
            p_bottom(p)
        cell.paragraphs[-1].paragraph_format.space_after = Pt(2)
    box_table(doc, 18, None, BGRAY, content=content)

# ============================================================ 任务单 A
def worksheet_a(doc):
    title_bar(doc, "Continuation Writing · Worksheet A — Restore the Field", "高支持版 · Round 1")
    def task(c):
        para(c, [("Task: ", {"bold": True}), ("Continue the story in two paragraphs (about 150 words in all).", {"italic": True, "font": EN})], space_after=2)
        para(c, [("P1: ", {"bold": True}), ("I walked back to the patch the next morning — this time not with herbicide.", {"italic": True, "font": EN})], space_after=2)
        para(c, [("P2: ", {"bold": True}), ("The next summer, I hurried to the patch and found an old man there, lost in the blossoms.", {"italic": True, "font": EN})], space_after=2)
        para(c, [("Goal: ", {"bold": True, "color": GREEN}), ("Complete the event chain. Every arrow must make sense with so / because.", {"italic": True, "font": EN})], space_after=0)
        para(c, [("任务：用两个段落续写故事（合计约 150 词），段首句已给定；补全情节链，每个箭头都要说得通。", {"size": 9, "color": HINT})], space_after=0)
    box_table(doc, 18, FGRAY, BGRAY, content=task)

    step_head(doc, "Step 1 · Tick what \u201cI\u201d already have, cross out the two that are NOT in the story.", "勾选“我”已经拥有的东西，划掉故事里没有的两项。")
    para(doc, [("☐ a shovel　☐ a packet of native seeds　☐ a field guide　☐ a new lawnmower　☐ planting notes　☐ a box of gloves", {})], font=EN)

    step_head(doc, "Step 2 · Paragraph 1 — complete the chain.", "第 1、2 框已给出；第 3、4 框二选一并写理由；橙色桥接框补全句子。")
    def n1(c):
        para(c, [("GIVEN", {"size": 8.5, "bold": True, "color": GREEN})], space_after=1)
        para(c, [("1. I walked back ... not with herbicide. — I loosened the damaged soil.", {"italic": True, "font": EN})], space_after=0)
    def n2(c):
        para(c, [("2. I planted the native seeds according to the guide.", {"italic": True, "font": EN})], space_after=0)
    def n3(c):
        para(c, [("3. ☐ (a) I marked the surviving plants with small sticks so I would not hurt them.", {})], space_after=2)
        para(c, [("　 ☐ (b) I cut down more trees to make it tidy.", {})], space_after=2)
        para(c, [("　 My choice: ______  Why? ________________________________", {"size": 9.5, "color": GRAYT})], space_after=0)
    def n4(c):
        para(c, [("4. ☐ (a) Every morning I carried water and pulled only the invasive weeds I could name.", {})], space_after=2)
        para(c, [("　 ☐ (b) I waited and did nothing else.", {})], space_after=2)
        para(c, [("　 My choice: ______  Why? ________________________________", {"size": 9.5, "color": GRAYT})], space_after=0)
    box_table(doc, 18, LGREEN, GREEN, content=n1); connector(doc)
    box_table(doc, 18, LGREEN, GREEN, content=n2); connector(doc)
    box_table(doc, 18, FGRAY, BGRAY, content=n3); connector(doc)
    box_table(doc, 18, FGRAY, BGRAY, content=n4)
    connector(doc, "↓  time passes: all summer", AMBER)
    def br(c):
        para(c, [("BRIDGE", {"size": 8.5, "bold": True, "color": AMBER})], space_after=1)
        para(c, [("By the end of the summer, ________________________________", {"font": EN})], space_after=1)
        para(c, [("提示：green shoots？Thompson on his porch？☆ an old photograph of his wife？（☆ 为合理新增）", {"size": 9, "color": HINT})], space_after=0)
    box_table(doc, 18, LAMBER, AMBER, dashed=True, content=br)
    gap(doc, 3)
    t = doc.add_table(rows=1, cols=4); t.alignment = WD_TABLE_ALIGNMENT.CENTER; t.autofit = False
    labels = [("guilty", True), ("？ ? ?", False), ("patient", True), ("hopeful", True)]
    for i, (txt, known) in enumerate(labels):
        c = t.cell(0, i); c.width = Cm(4.5)
        if known: sh(c, LGREEN)
        else: borders(c, GREEN)
        if known: borders(c, GREEN)
        cmargins(c, 40, 40, 80, 80)
        p = c.paragraphs[0]; p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        r = p.add_run(txt); set_run(r, size=10, bold=known, color=GREEN if known else HINT)

    step_head(doc, "Step 3 · Paragraph 2 — complete the chain.", "第 2 框二选一；第 3 框填“回来的事物”（想想 butterfly weed！）；主题句补全。")
    def m1(c):
        para(c, [("GIVEN", {"size": 8.5, "bold": True, "color": GREEN})], space_after=1)
        para(c, [("1. The next summer, I hurried to the patch and found an old man there, lost in the blossoms.", {"italic": True, "font": EN})], space_after=0)
    def m2(c):
        para(c, [("2. ☐ (a) I walked up and apologized again.　☐ (b) I quietly picked a flower for him.", {})], space_after=2)
        para(c, [("　 My choice: ______", {"size": 9.5, "color": GRAYT})], space_after=0)
    def m3(c):
        para(c, [("3. Thompson pointed at the ____________ and ____________ coming back.", {"font": EN})], space_after=1)
        para(c, [("提示：为什么是蝴蝶？——butterfly weed 的名字就是伏笔！", {"size": 9, "color": HINT})], space_after=0)
    def m4(c):
        para(c, [("THEME", {"size": 8.5, "bold": True, "color": GREEN})], space_after=1)
        para(c, [("I finally understood that the land was not ____________ but ____________.", {"font": EN})], space_after=0)
    box_table(doc, 18, LGREEN, GREEN, content=m1); connector(doc)
    box_table(doc, 18, FGRAY, BGRAY, content=m2); connector(doc)
    box_table(doc, 18, FGRAY, BGRAY, content=m3); connector(doc)
    box_table(doc, 18, LGREEN, GREEN, content=m4)

    step_head(doc, "Step 4 · Payoff check — which buried details did your plot use?", "回收检查：勾选你的情节用到的原文线索。")
    para(doc, [("☐ seeds & shovel　☐ the guide　☐ wife's words　☐ butterfly weed　☐ Thompson next door", {})], font=EN)

    step_head(doc, "Step 5 · Plan → Write", "由图成文：按链条写两段，每段开头可用下面的句型提示。")
    para(doc, [("P1 starters: ", {"bold": True, "color": GREEN}), ("The next morning, I ... ｜ Every day for weeks, I ... ｜ By the end of the summer, ...", {"font": EN})], space_after=2)
    para(doc, [("P2 starters: ", {"bold": True, "color": GREEN}), ("Thompson stood quietly among ... ｜ When he saw me, he ... ｜ I finally understood that ...", {"font": EN})], space_after=6)
    def lang(c):
        para(c, [("语料支持 Word Bank（按需取用）", {"bold": True, "color": GREEN})], space_after=3)
        for head, body in [
            ("补救动作：", "loosen the soil 松土 · mark ... with small sticks 标记 · sow / plant the seeds 播种 · water ... every morning 浇水 · pull out the weeds I could name 只拔认得出的杂草"),
            ("时间推进：", "every morning before work · as the weeks passed · little by little · by the end of the summer"),
            ("情感变化：", "guilty 愧疚 → determined 下定决心 → patient 耐心 → hopeful 充满希望"),
            ("人物场景：", "on his porch 在门廊 · patted my shoulder 拍肩 · his eyes soft but sad 目光柔和而忧伤 · an old photograph 一张旧照片"),
            ("可用句型：", "Every morning, I ______ before the sun grew hot. ｜ As the weeks passed, ______ began to ______. ｜ I finally understood that the land was not ______ but ______."),
        ]:
            para(c, [(head, {"bold": True, "color": GREEN}), (body, {})], size=9.5, space_after=2)
    box_table(doc, 18, "FBFDF8", "97C459", dashed=True, content=lang)
    gap(doc, 3)
    ruled_lines(doc, 6)
    footer(doc, 1)

# ============================================================ 任务单 B
def worksheet_b(doc):
    title_bar(doc, "Continuation Writing · Worksheet B — Bridge the Two Summers", "中等支持版 · Round 1")
    def task(c):
        para(c, [("Task: ", {"bold": True}), ("Same as Worksheet A (about 150 words, two paragraphs, same beginnings).", {"italic": True, "font": EN})], space_after=2)
        para(c, [("Goal: ", {"bold": True, "color": GREEN}), ("Build your own chain. Every arrow must survive \"because...?\" or \"so...?\".", {"italic": True, "font": EN})], space_after=0)
        para(c, [("任务：与 A 版相同；自己搭情节链，每个箭头都要说得清因果。", {"size": 9, "color": HINT})], space_after=0)
    box_table(doc, 18, FGRAY, BGRAY, content=task)

    step_head(doc, "Step 1 · List three planted details you WILL use, and where.", "原文埋了至少四条线索，写出你打算用上的三条并注明用在第几段。")
    para(doc, [("1. ____________________ → use it in P□　　2. ____________________ → use it in P□　　3. ____________________ → use it in P□", {"font": EN})])

    step_head(doc, "Step 2 · Paragraph 1 — build the chain.", "第 2 框写第一个补救动作；菱形决策点三选一并写理由；写出第一段最后一句（要能自然跳到明年）。")
    def n1(c):
        para(c, [("1. I walked back to the patch the next morning — this time not with herbicide.", {"italic": True, "font": EN})], space_after=0)
    box_table(doc, 18, LGREEN, GREEN, content=n1); connector(doc)
    def n2(c):
        para(c, [("2. First action: ______________________________________________", {"color": HINT, "italic": True})], space_after=0)
    box_table(doc, 18, None, BGRAY, dashed=True, content=n2); connector(doc)
    def dec(c):
        para(c, [("◆ DECISION — choose ONE & justify", {"size": 9, "bold": True, "color": AMBER})], space_after=2)
        para(c, [("(a) a routine: water / weed / watch　my pick: ___", {"size": 9.5})], space_after=2)
        para(c, [("(b) a setback: dry week? rabbits?　solved by: ______________　my pick: ___", {"size": 9.5})], space_after=2)
        para(c, [("(c) a helper: Thompson watching　my pick: ___", {"size": 9.5})], space_after=2)
        para(c, [("Reason: ____________________________________", {"size": 9.5, "color": GRAYT})], space_after=0)
    box_table(doc, 18, LAMBER, AMBER, content=dec); connector(doc)
    def br(c):
        para(c, [("BRIDGE — P2 jumps one year. End P1 so the jump feels natural.", {"size": 9, "bold": True, "color": AMBER})], space_after=1)
        para(c, [("My last sentence: ________________________________________", {"italic": True, "font": EN})], space_after=0)
    box_table(doc, 18, None, AMBER, dashed=True, content=br)
    gap(doc, 3)
    para(doc, [("P1 feelings:  ", {"bold": True, "color": GREEN}), ("________ ─────▶ ________", {"font": EN}), ("　What caused the change? ______________________", {"size": 9.5, "color": GRAYT})])

    step_head(doc, "Step 3 · Paragraph 2 — build the chain.", "四个空框依次写老人出现之后的事；第 3 框必须有一个证明土地恢复的画面；第 4 框决定收尾方式。")
    def k1(c):
        para(c, [("1. The next summer, I hurried to the patch and found an old man there, lost in the blossoms.", {"italic": True, "font": EN})], space_after=0)
    box_table(doc, 18, LGREEN, GREEN, content=k1); connector(doc)
    def k2(c):
        para(c, [("2. ______________________________________________________", {"color": HINT, "italic": True})], space_after=0)
    box_table(doc, 18, None, BGRAY, dashed=True, content=k2); connector(doc)
    def k3(c):
        para(c, [("3. one image that proves the land is back (wings? bees? new blooms?): ____________", {"color": HINT, "italic": True})], space_after=0)
    box_table(doc, 18, None, BGRAY, dashed=True, content=k3); connector(doc)
    def k4(c):
        para(c, [("4. how the story closes: words / silence / a shared look / her echo? ____________", {"color": HINT, "italic": True})], space_after=0)
    box_table(doc, 18, None, BGRAY, dashed=True, content=k4)
    gap(doc, 3)
    para(doc, [("P2 feelings:  ", {"bold": True, "color": GREEN}), ("________ ─────▶ ________", {"font": EN})])

    step_head(doc, "Step 4 · Self-check before writing.", "动笔前自检四项。")
    for item in ["P1 covers WEEKS, not one morning.", "No \"One year later\" — P2's first line already says it.",
                 "The theme is shown in a picture, not preached.", "At least 3 buried details are paid off."]:
        para(doc, [("☐  ", {"color": GREEN, "bold": True}), (item, {})], space_after=2)

    def lang(c):
        para(c, [("语料支持（策略级，按需取用）", {"bold": True, "color": GREEN})], space_after=3)
        for head, body in [
            ("时间压缩：", "month after month 月复一月 · all through June and July 整个六七月 · when the first buds opened 第一批花苞绽开时"),
            ("衔接递进：", "to one's surprise · little by little · day after day · when at last"),
            ("情感动作化：", "I was sad → his words kept echoing in my ears ｜ I was nervous → I kept checking the patch every day ｜ I was happy → I found myself smiling at every new bud"),
            ("画面点题：", "the bees and butterflies returning · we left the flowers standing · her words came back to me"),
        ]:
            para(c, [(head, {"bold": True, "color": GREEN}), (body, {})], size=9.5, space_after=2)
    box_table(doc, 18, "FBFDF8", "97C459", dashed=True, content=lang)
    gap(doc, 3)
    ruled_lines(doc, 4)
    footer(doc, 2)

# ============================================================ 任务单 C
def worksheet_c(doc):
    title_bar(doc, "Continuation Writing · Worksheet C — Your Own Path Back", "开放式版 · Round 1")
    def task(c):
        para(c, [("Task: ", {"bold": True}), ("Same task, same beginnings, about 150 words. There is more than one good path — choose yours and make it work.", {"italic": True, "font": EN})], space_after=2)
        para(c, [("任务：同一题目、同一段首句、约 150 词；自己规划续写——好路径不止一条。", {"size": 9, "color": HINT})], space_after=0)
    box_table(doc, 18, FGRAY, BGRAY, content=task)

    step_head(doc, "Step 1 · Draw your chain — 3–5 links per paragraph. Label each arrow because / so / then.", "自绘情节链：每个箭头上标注 because／so／then，想清前一环如何导致后一环。")
    def chain_row(doc, given_lines, last_lines, tag):
        t = doc.add_table(rows=1, cols=8)
        t.alignment = WD_TABLE_ALIGNMENT.CENTER; t.autofit = False
        widths = [3.4, 0.8, 3.0, 0.8, 3.0, 0.8, 3.0, 3.2]
        kinds = ["given", "arr", "blank", "arr", "blank", "arr", "blank", "last"]
        for i, (kind, w) in enumerate(zip(kinds, widths)):
            c = t.cell(0, i); c.width = Cm(w)
            p = c.paragraphs[0]; p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            p.paragraph_format.space_before = Pt(4); p.paragraph_format.space_after = Pt(4)
            cmargins(c, 40, 40, 50, 50)
            if kind == "given":
                sh(c, LGREEN); borders(c, GREEN)
                r = p.add_run(given_lines); set_run(r, size=8.5, italic=True, font=EN)
            elif kind == "blank":
                borders(c, BGRAY, dashed=True)
                r = p.add_run(" "); set_run(r, size=9)
            elif kind == "last":
                sh(c, LAMBER); borders(c, AMBER, dashed=True)
                r = p.add_run(last_lines); set_run(r, size=8, color=AMBER)
            else:
                r = p.add_run(tag[i]); set_run(r, size=9, color=HINT)
        return t
    para(doc, [("P1", {"bold": True, "color": GREEN})], space_after=2)
    chain_row(doc, "I walked back ... not with herbicide.", "last link must land so a YEAR can pass", {1: "so?", 3: "so?", 5: "then?"})
    para(doc, [("emotions P1: ______ → ______ → ______ → ______", {"color": HINT})], size=9.5, space_before=2)
    gap(doc, 4)
    para(doc, [("P2", {"bold": True, "color": GREEN})], space_after=2)
    chain_row(doc, "The next summer, I ... an old man, lost in blossoms.", "resolve the apology + land on the theme", {1: "so?", 3: "so?", 5: "then?"})
    para(doc, [("emotions P2: ______ → ______ → ______ → ______", {"color": HINT})], size=9.5, space_before=2)

    step_head(doc, "Step 2 · Answer briefly (one line each).", "各用一行简答：依赖哪些线索／用什么画面点题／为什么比俗套路线好。")
    for q in ["Which buried details from the text will my plot depend on? ______________________",
              "What picture will carry the theme (instead of a lecture)? ______________________",
              "Why is my path better than \"spray again / argue / magic one-week bloom\"? ______________"]:
        para(doc, [("☐  ", {"color": GREEN, "bold": True}), (q, {"font": EN})], space_after=3)

    step_head(doc, "Step 3 · Sketch one different ending, then say why you did not take it.", "再用三个词草拟一个不同结尾，并说明为什么不选它。")
    para(doc, [("Alternative ending in 3 words: ____________　Because: ______________________", {"font": EN})])

    step_head(doc, "Step 4 · Plan → Write", "由图成文：逐环读出声，经得起 because／so 的追问。")
    def lang(c):
        para(c, [("语料支持（功能级，只给功能不给句子）", {"bold": True, "color": GREEN})], space_after=3)
        para(c, [("补救动词：", {"bold": True, "color": GREEN}), ("loosen / sow / water / weed / tend / dig / plant　花开与归来：bloom / blossom / return / come back / stir", {})], size=9.5, space_after=2)
        para(c, [("跨周与跨年：", {"bold": True, "color": GREEN}), ("as the weeks passed ／ by mid-summer ／ when the first buds opened ／ the following June", {})], size=9.5, space_after=2)
        para(c, [("三个功能开关：", {"bold": True, "color": GREEN}), ("① 跨年过渡——P1 结尾停在“夏天的成果”上；② 画面点题——依据 \"Native plants are the land itself.\"；③ 结尾呼应——让亡妻的话 \"Take care of the flowers...\" 在花丛边回响", {})], size=9.5, space_after=0)
    box_table(doc, 18, "FBFDF8", "97C459", dashed=True, content=lang)
    gap(doc, 3)
    ruled_lines(doc, 6)
    footer(doc, 3)

# ============================================================ 参考答案
def answer_para(doc, num, lead, body):
    para(doc, [(f"{num}. ", {"bold": True, "color": GREEN}), (lead, {"bold": True}), (body, {})], size=10.5, space_after=3)

def essay_box(doc, paragraphs):
    def content(c):
        c.paragraphs[0]._p.getparent().remove(c.paragraphs[0]._p)
        for parts in paragraphs:
            para(c, parts, size=10.5, font=EN, space_after=4, line=1.5)
    box_table(doc, 18, "FBFDF8", BGRAY, content=content)

def answers(doc):
    title_bar(doc, "参考答案 · Worksheet A（高支持版）", "教师版 · 勿印给学生")
    answer_para(doc, 1, "Step 1 勾选：", "✓ a shovel、✓ a packet of native seeds、✓ a field guide、✓ planting notes；划掉 ✗ a new lawnmower、✗ a box of gloves。")
    answer_para(doc, 2, "Step 2 第 3 框：", "选 (a) I marked the surviving plants with small sticks。理由示例：Because they are native flowers, not weeds.")
    answer_para(doc, 3, "Step 2 第 4 框：", "选 (a) Every morning I carried water and pulled only the invasive weeds I could name。")
    answer_para(doc, 4, "BRIDGE 桥接框：", "By the end of the summer, little green shoots were standing where I had sprayed.（亦可：… Thompson watched them with me from his porch.）")
    answer_para(doc, 5, "情绪条空缺：", "determined（guilty → determined → patient → hopeful）。")
    answer_para(doc, 6, "Step 3 第 2 框：", "选 (a) I walked up and apologized again（(b) 亦可，但需在后文补出歉意）。")
    answer_para(doc, 7, "Step 3 第 3 框：", "the bees and butterflies coming back（butterfly weed 伏笔）。")
    answer_para(doc, 8, "THEME 主题句：", "…the land was not something to tidy up but something to listen to.")
    answer_para(doc, 9, "Step 4 回收：", "范文用到 4 项（seeds & shovel／guide／butterfly weed／Thompson）；wife's words 未用，A 版不作硬性要求，≥3 项达标。")
    para(doc, [("A 版范文（约 160 词 · 简单句为主，绿色加粗＝语料来源）　参考，非唯一", {"bold": True, "color": GREEN})], space_before=6, space_after=3)
    essay_box(doc, [
        [("P1　", {"bold": True, "color": AMBER}),
         ("I walked back to the patch the next morning — this time not with herbicide. I ", {}),
         ("loosened the damaged soil", {"bold": True, "color": GREEN}),
         (" and ", {}), ("marked the surviving plants with small sticks", {"bold": True, "color": GREEN}),
         (". Then I ", {}), ("planted the native seeds", {"bold": True, "color": GREEN}),
         (" according to the guide. ", {}),
         ("Every morning, I carried water there before the sun grew hot", {"bold": True, "color": GREEN}),
         (". I pulled out only the weeds I could name. ", {}),
         ("As the weeks passed", {"bold": True, "color": GREEN}),
         (", little green shoots began to come up. ", {}),
         ("By the end of the summer", {"bold": True, "color": GREEN}),
         (", the patch was alive again. Old Man Thompson sometimes watched ", {}),
         ("from his porch", {"bold": True, "color": GREEN}),
         (", and one morning he smiled at me and ", {}), ("patted my shoulder", {"bold": True, "color": GREEN}),
         (". I felt ", {}), ("determined", {"bold": True, "color": GREEN}),
         (", no longer just ", {}), ("guilty", {"bold": True, "color": GREEN}), (".", {})],
        [("P2　", {"bold": True, "color": AMBER}),
         ("The next summer, I hurried to the patch and found an old man there, lost in the blossoms. Thompson stood quietly among the orange and purple flowers. I walked up and apologized again. He smiled and pointed at ", {}),
         ("the bees and butterflies coming back", {"bold": True, "color": GREEN}),
         (". His eyes were ", {}), ("soft", {"bold": True, "color": GREEN}),
         (" but no longer sad. I finally understood that the land was not ", {}),
         ("something to tidy up", {"bold": True, "color": GREEN}),
         (" but ", {}), ("something to listen to", {"bold": True, "color": GREEN}),
         (". Together, we left the flowers standing.", {})],
    ])
    para(doc, [("难度定位：", {"bold": True, "color": GREEN}),
               ("全部为简单句或 and 并列句，词汇 95% 来自 A 版词库与句型框架；情感词直接取自情绪条。", {})],
         size=9.5, color=GRAYT, space_before=3)

    doc.add_page_break()
    title_bar(doc, "参考答案 · Worksheet B（中等支持版）", "教师版 · 勿印给学生")
    answer_para(doc, 1, "Step 1 伏笔清单：", "the native seeds → P1；the field guide → P1；the wife's words → P2。（可替换：the shovel、butterfly weed、Thompson next door）")
    answer_para(doc, 2, "P1 首个动作：", "I loosened the damaged soil and planted the native seeds according to the guide.")
    answer_para(doc, 3, "DECISION：", "选 (b) a setback——a dry week made the tiny shoots brown；solved by carrying water morning and evening。理由：A setback makes the year believable and shows patience.")
    answer_para(doc, 4, "BRIDGE 最后一句：", "When the first buds opened in August, Thompson was watching from his porch.")
    answer_para(doc, 5, "P1 情感：", "guilty ─▶ hopeful；变化原因：watching the shoots survive the dry week。")
    answer_para(doc, 6, "P2 第 2 框：", "I began to apologize again, but my voice shook.")
    answer_para(doc, 7, "P2 第 3 框 画面：", "the bees and butterflies returning around the purple spikes.")
    answer_para(doc, 8, "P2 第 4 框 收尾：", "her words came back to me, and we left the flowers standing.（沉默/对视收尾亦可）")
    answer_para(doc, 9, "P2 情感：", "nervous ─▶ relieved（或 awed）。")
    para(doc, [("B 版范文（约 158 词 · 时间状语从句＋show-don't-tell）　参考，非唯一", {"bold": True, "color": GREEN})], space_before=6, space_after=3)
    essay_box(doc, [
        [("P1　", {"bold": True, "color": AMBER}),
         ("I walked back to the patch the next morning — this time not with herbicide. First, I loosened the damaged soil and planted the native seeds according to the guide. For the first weeks nothing happened, and his words kept ", {}),
         ("echoing in my ears", {"bold": True, "color": GREEN}),
         (". Then came a dry week: ", {}), ("to my surprise", {"bold": True, "color": GREEN}),
         (", the tiny shoots began to brown. ", {}), ("Day after day", {"bold": True, "color": GREEN}),
         (" I carried water, morning and evening, until the green returned. ", {}),
         ("Little by little", {"bold": True, "color": GREEN}),
         (", the patch came back to life, and ", {}),
         ("all through June and July", {"bold": True, "color": GREEN}),
         (" I pulled only the weeds I could name. ", {}),
         ("When the first buds opened", {"bold": True, "color": GREEN}),
         (" in August, Thompson was watching from his porch.", {})],
        [("P2　", {"bold": True, "color": AMBER}),
         ("The next summer, I hurried to the patch and found an old man there, lost in the blossoms. For a moment I could not speak; my apology had waited a whole year. ", {}),
         ("When at last", {"bold": True, "color": GREEN}),
         (" I said sorry again, he only pointed at the bees and butterflies returning around us. ", {}),
         ("I found myself smiling", {"bold": True, "color": GREEN}),
         (" at every new bloom. Her words came back to me — take care of the flowers, and they will take care of the land. Together we left the flowers standing.", {})],
    ])
    para(doc, [("难度定位：", {"bold": True, "color": GREEN}),
               ("增加时间状语从句、冒号分号、情感由动作与身体感受承载——全部对应 B 版语料框条目；词汇不超出任务单范围。", {})],
         size=9.5, color=GRAYT, space_before=3)

    doc.add_page_break()
    title_bar(doc, "参考答案 · Worksheet C（开放式版）", "教师版 · 勿印给学生")
    para(doc, [("C 版无标准答案：以下为一份可接受的完整填写示例，仅用于讲评对照。学生链环自洽、伏笔回收、画面点题即视为达标。", {"color": AMBER, "bold": True})], size=10)
    answer_para(doc, 1, "P1 链条：", "loosened the soil & marked every survivor → sowed the mixed seeds between them → weeks of quiet tending → ☆ Thompson handed me an old photograph of his wife → by mid-summer the first orange heads nodded in the wind。箭头：so / then / so / then。")
    answer_para(doc, 2, "P1 情绪：", "guilty → determined → patient → moved。")
    answer_para(doc, 3, "P2 链条：", "old man among the blossoms → I begin to apologize → he shakes his head, points at the butterflies → he echoes his wife's words → we leave the flowers standing。箭头：so / but / so / then。")
    answer_para(doc, 4, "P2 情绪：", "awed → nervous → humbled → at peace。")
    answer_para(doc, 5, "三个简答：", "① 依赖线索：the seeds, the guide, the wife's words, butterfly weed；② 主题画面：butterflies returning + the photograph kept in my guide；③ 更优理由：no magic one-week bloom — time and care make the restoration believable.")
    answer_para(doc, 6, "替代结尾：", "\u201csilence, not speech\u201d——Thompson 什么都不说，只把照片插在花丛边；未选它是因为想让亡妻的话完成主题回响。")
    para(doc, [("C 版范文（约 168 词 · 分词结构＋插入语＋意象收束）　参考，非唯一", {"bold": True, "color": GREEN})], space_before=6, space_after=3)
    essay_box(doc, [
        [("P1　", {"bold": True, "color": AMBER}),
         ("I walked back to the patch the next morning — this time not with herbicide. I knelt, ", {}),
         ("loosened the soil", {"bold": True, "color": GREEN}),
         (", and marked every survivor before I ", {}), ("sowed", {"bold": True, "color": GREEN}),
         (" the mixed seeds between them. Tending the patch became a quiet ritual: I ", {}),
         ("watered", {"bold": True, "color": GREEN}),
         (" before work, weeded by name, and kept the guide open on my knees. ", {}),
         ("As the weeks passed", {"bold": True, "color": GREEN}),
         (", seedlings rose where nothing had lived; by mid-summer the first orange heads nodded in the wind. One evening Thompson came down from his porch and handed me an old photograph — his wife, laughing in a sea of color. I slipped it into my guide.", {})],
        [("P2　", {"bold": True, "color": AMBER}),
         ("The following June", {"bold": True, "color": GREEN}),
         (", I hurried to the patch and found an old man there, lost in the blossoms. He held a blazing star and did not turn around. I began to apologize; he shook his head and nodded at the ", {}),
         ("butterflies coming back", {"bold": True, "color": GREEN}),
         (". \u201cTake care of the flowers,\u201d he said softly, \u201cand they'll take care of the land — and of us.\u201d I understood at last: I had not rebuilt the patch; the patch had rebuilt me. We left the flowers standing.", {})],
    ])
    para(doc, [("难度定位：", {"bold": True, "color": GREEN}),
               ("非谓语与插入语、分号对仗（I had not rebuilt the patch; the patch had rebuilt me）、主题由照片—蝴蝶—亡妻之言三层意象承载；动词与时间表达仍取自 C 版功能词库，组合方式由学生自创。", {})],
         size=9.5, color=GRAYT, space_before=3)

# ============================================================ 生成
import os
base = "/Users/wangwangyu/WorkBuddy/2026-10-26-20-24-35"
d1 = Document(); setup(d1)
worksheet_a(d1); d1.add_page_break()
worksheet_b(d1); d1.add_page_break()
worksheet_c(d1)
p1 = os.path.join(base, "读后续写-野花补救-图形化任务单.docx")
d1.save(p1); print("saved", p1)

d2 = Document(); setup(d2)
answers(d2)
p2 = os.path.join(base, "读后续写-野花补救-参考答案与分层范文.docx")
d2.save(p2); print("saved", p2)
