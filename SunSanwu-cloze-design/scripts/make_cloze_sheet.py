#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""出卷：同一份数据出「学生版」与「教师版」两册（可只出一册）。

用法
----
    PY=~/.workbuddy/binaries/python/envs/default/bin/python
    S=~/.workbuddy/skills/SunSanwu-cloze-design
    $PY $S/scripts/make_cloze_sheet.py --data my_cloze.py --out 完形专项.docx --both
    $PY $S/scripts/make_cloze_sheet.py --data my_cloze.py --out 学生版.docx --part student
    $PY $S/scripts/make_cloze_sheet.py --data my_cloze.py --out 教师版.docx --part teacher

两册内容
--------
学生版：篇目表 → 卷面稿（段号蓝色加粗、空位两格 `__N__`）→ 15 组选项 → 边缘词注释。
教师版：答案速查 → 全文主线（情节／情绪／空号）→ 挖空台账 → 逐空解析（四件套＋错项表）
        → 加工台账 → 命题说明。

两道自检：① 转换后「删空白版」逐字比对，差 ≠ 0 即退出码 2；② 完形空位一律两格。
"""
import argparse
import importlib.util
import os
import re
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
PY = sys.executable
# 本机适配（2026-11-22）：未装 html-to-docx 时走 paperevaluation 的转换器；
# 装回原件后自动切回原路径。
H2D_ORIG = os.path.expanduser("~/.workbuddy/skills/html-to-docx/scripts")
H2D = H2D_ORIG if os.path.isdir(H2D_ORIG) else HERE
BRIDGE = H2D != H2D_ORIG
TOK = re.compile(r"[A-Za-z0-9][A-Za-z0-9'’\-]*")
BLANK = re.compile(r"\[\[(\d+)\]\]")

CSS = """body{font-family:'Times New Roman',serif;margin:0;background:#fff;color:#1B3B5A}
.page{max-width:860px;margin:0 auto;padding:26px 34px}
h1{font-size:20pt;text-align:center;margin:0 0 6px}
h2{font-size:15pt;margin:22px 0 8px;border-bottom:1px solid #D7E3EF;padding-bottom:3px}
h3{font-size:13.5pt;margin:18px 0 4px;color:#12304A}
h4{font-size:11.5pt;margin:11px 0 3px;color:#1B3B5A;letter-spacing:.5px}
p{font-size:12pt;line-height:1.62;margin:3px 0}
p.nf{margin:3px 0}
p.l1{margin-left:0.5cm}
p.l2{font-size:11pt;margin-left:0.6cm;color:#40546A}
p.subtitle{text-align:center;font-size:12pt;color:#40546A;margin:2px 0 0}
p.foot{text-align:center;font-size:10.5pt;color:#6B7280;margin:2px 0 14px}
b.blue{color:#1B5E8C}
table{border-collapse:collapse;width:100%;margin:6px 0 10px;font-size:10pt}
th{background:#1B3B5A;color:#fff;font-weight:700;padding:4px 6px;border:1px solid #1B3B5A;text-align:left}
td{padding:4px 6px;border:1px solid #B9C7D6;vertical-align:top}
"""

WIDTHS = {
    "篇|标题": [1.4, 7.6, 3.4, 1.6, 2.4],
    "空|答案": [2.9, 2.5, 2.9, 2.5, 2.9, 2.7],
    "段|情节功能": [1.6, 2.6, 7.0, 3.2, 2.0],
    "空|考点": [1.2, 2.0, 2.6, 1.6, 6.6, 2.4],
    "项|为什么错": [1.0, 10.6, 4.8],
    "#|处理": [0.9, 2.6, 6.4, 6.5],
}


def esc(s):
    return str(s).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def wc(t):
    n = len(BLANK.findall(t))
    return len(TOK.findall(BLANK.sub(" ", t))) + n


def two(s):
    """完形制式：空位一律两格（`___3___` → `__3__`）。"""
    return re.sub(r"_{2,}(\d+)_{2,}", lambda m: "__" + m.group(1) + "__", str(s))


def blanks(p):
    return BLANK.sub(lambda m: "__" + m.group(1) + "__", p)


def strip_lab(s):
    return re.sub(r"^\s*[A-G][.、．)]\s*", "", str(s)).strip()


def letters(n):
    return [chr(ord("A") + i) for i in range(n)]


def P(cls, txt):
    return f'<p class="{cls}">{txt}</p>' if cls else f"<p>{txt}</p>"


def TABLE(head, rows):
    h = "".join(f"<th>{esc(x)}</th>" for x in head)
    body = "".join("<tr>" + "".join(f"<td>{esc(str(x))}</td>" for x in r) + "</tr>" for r in rows)
    return f"<table><thead><tr>{h}</tr></thead><tbody>{body}</tbody></table>"


def load(paths):
    arts = []
    for p in paths:
        spec = importlib.util.spec_from_file_location("clozedata", p)
        m = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(m)
        arts += m.ARTS
    return arts


def overview(arts):
    rows = [[a["no"], a["title"], "完形填空 15 空",
             wc(" ".join(a["adapted"])), len(a["adapted"]), "15"] for a in arts]
    o = ["<h2>篇目</h2>", TABLE(["篇", "标题", "题型", "词数", "段", "空"], rows)]
    return o


# ── 学生版 ────────────────────────────────────────────────────────────
def student(arts):
    o = overview(arts) if len(arts) > 1 else []
    for a in arts:
        o.append(f'<h3>{esc(a["no"])}　{esc(a["title"])}</h3>')
        o.append(P("l2", f'{esc(a["title_cn"])}｜{wc(" ".join(a["adapted"]))} 词／'
                          f'{len(a["adapted"])} 段｜15 空'))
        o.append(P("foot", esc(a.get("cite") or a.get("src") or "")))
        o.append(P("nf", "<b>阅读下面短文，从短文后各题所给的 A、B、C、D 四个选项中，"
                         "选出可以填入空白处的最佳选项。</b>"))
        for i, p in enumerate(a["adapted"], 1):
            o.append(P("l1", f'<b class="blue">P{i}　</b>{esc(two(blanks(p)))}'))
        o.append("<h4>选项</h4>")
        for i, opts in enumerate(a["quiz"]["opts"], 1):
            body = "　".join(f"{lab}. {esc(strip_lab(t))}" for lab, t in zip(letters(len(opts)), opts))
            o.append(P("l1", f"<b>{i}.</b>　{body}"))
        if a.get("notes"):
            o.append(P("nf", "<b>【注释】</b>" + "；".join(
                f'{w}（{pos} {cn}）' for w, pos, cn, eg in a["notes"])))
        if a.get("self_check", {}).get("student_hint"):
            o.append(P("l2", esc(a["self_check"]["student_hint"])))
    return o


# ── 教师版 ────────────────────────────────────────────────────────────
def answer_grid(a):
    ans = a["quiz"]["ans"]
    rows = []
    for start in range(0, 15, 3):
        row = []
        for k in range(start, start + 3):
            if k < len(ans):
                row += [str(k + 1), ans[k]]
            else:
                row += ["", ""]
        rows.append(row)
    return TABLE(["空", "答案", "空", "答案", "空", "答案"], rows)


def main_line(a):
    per = []
    for p in a["adapted"]:
        ns = [int(x) for x in BLANK.findall(p)]
        per.append(f"{ns[0]}–{ns[-1]}" if ns else "—")
    feel = [s.strip() for s in re.split(r"→", a.get("feel", ""))]
    rows = []
    for i, row in enumerate(a.get("struct_rows") or []):
        rows.append([row[0], row[1], row[2], feel[i] if i < len(feel) else "", per[i] if i < len(per) else ""])
    return TABLE(["段", "情节功能", "关键事件（原文要点）", "情绪走向", "空号"], rows)


def teacher(arts):
    o = overview(arts) if len(arts) > 1 else []
    for a in arts:
        o.append(f'<h3>{esc(a["no"])}　{esc(a["title"])}</h3>')
        o.append(P("l2", f'{esc(a["title_cn"])}｜{wc(" ".join(a["adapted"]))} 词／'
                          f'{len(a["adapted"])} 段｜15 空｜{esc(a.get("src", ""))}'))
        o.append("<h4>一、答案速查</h4>")
        o.append(answer_grid(a))
        o.append("<h4>二、全文主线</h4>")
        if a.get("arc"):
            o.append(P("nf", f'<b>情节弧：</b>{esc(a["arc"])}'))
        if a.get("theme"):
            o.append(P("nf", f'<b>主题：</b>{esc(a["theme"])}'))
        if a.get("feel"):
            o.append(P("nf", f'<b>情绪曲线：</b>{esc(a["feel"])}'))
        o.append(main_line(a))
        o.append("<h4>三、挖空台账（每空靠什么定下来）</h4>")
        o.append(TABLE(["空", "考点", "答案", "锚段", "依据", "情节位置"], a.get("ledger") or []))
        o.append("<h4>四、逐空解析</h4>")
        for i, d in enumerate(a["quiz"]["bl"], 1):
            ans, opts = a["quiz"]["ans"][i - 1], a["quiz"]["opts"][i - 1]
            word = strip_lab(opts[letters(len(opts)).index(ans)])
            o.append(P("nf", f'<b>第 {i} 空　{esc(d["kind"])}｜{esc(d["plot"])}｜'
                             f'锚 {esc(d["loc"])}｜答案 {ans}. {esc(word)}</b>'))
            o.append(P("l1", f'定位：{esc(two(d["quote"]))}'))
            o.append(P("nf", f'推理链：{esc(d["chain"])}'))
            o.append(TABLE(["项", "为什么错", "错在哪一类"], d["errs"]))
            o.append(P("nf", f'易错点：{esc(d["trap"])}'))
        o.append("<h4>五、加工台账（原文 → 卷面稿）</h4>")
        o.append(TABLE(["#", "处理", "原稿", "理由"], a.get("cuts") or []))
        o.append("<h4>六、命题说明</h4>")
        if a.get("self_check", {}).get("why"):
            o.append(P("nf", esc(a["self_check"]["why"])))
        for k, lab in (("band", "篇幅带宽"), ("d_layer", "语篇层"), ("phrase_blank", "短语空")):
            v = (a.get("self_check") or {}).get(k)
            if v:
                o.append(P("nf", f"<b>{lab}：</b>{esc(v)}"))
        if a.get("notes"):
            o.append(P("nf", "<b>边缘词注释：</b>" + "；".join(
                f'{w}（{pos} {cn}）' for w, pos, cn, eg in a["notes"])
                + "　—— 注释词不得同时被设空。"))
    return o


def build(arts, mode, out, title, subtitle, foot):
    body = [f"<h1>{esc(title)}</h1>", P("subtitle", esc(subtitle)), P("foot", esc(foot))]
    body += student(arts) if mode == "student" else teacher(arts)
    html = ('<!DOCTYPE html><html lang="zh-CN"><head><meta charset="utf-8">'
            f"<title>{esc(title)}</title><style>{CSS}</style></head>"
            '<body><div class="page">' + "".join(body) + "</div></body></html>")
    open(out, "w", encoding="utf-8").write(html)
    return out


def page_breaks(path, arts):
    """每篇起一页：篇号行（如 `D-1　`）与教师版六个大节前分页。"""
    import docx
    d = docx.Document(path)
    nos = {a["no"] for a in arts}
    n = 0
    for p in d.paragraphs:
        t = p.text.strip()
        if not t:
            continue
        head = t.split("　")[0].strip()
        if head in nos:
            p.paragraph_format.page_break_before = True
            n += 1
    d.save(path)
    return n


def verify(html, docx_path):
    import docx
    from html.parser import HTMLParser

    class T(HTMLParser):
        def __init__(self):
            super().__init__()
            self.out, self.skip = [], False

        def handle_starttag(self, tag, attrs):
            if tag in ("style", "script", "title"):
                self.skip = True
            if tag in ("p", "div", "td", "th", "tr", "h1", "h2", "h3", "h4", "li", "br"):
                self.out.append("\n")

        def handle_endtag(self, tag):
            if tag in ("style", "script", "title"):
                self.skip = False

        def handle_data(self, data):
            if not self.skip:
                self.out.append(data)

    h = T()
    h.feed(open(html, encoding="utf-8").read())
    ht = "".join(h.out)
    d = docx.Document(docx_path)
    parts = [p.text for p in d.paragraphs]
    for t in d.tables:
        for r in t.rows:
            for c in r.cells:
                parts.append(c.text)
    nw = lambda s: re.sub(r"\s+", "", s)
    dt = nw("\n".join(parts))
    diff = len(nw(ht)) - len(dt)
    three = len(re.findall(r"___\d+___", "\n".join(parts)))
    print(f"  删空白版：HTML {len(nw(ht))}｜DOCX {len(dt)}｜差 {diff}｜"
          f"表格 {len(d.tables)} 张｜三格空位 {three} 处（应为 0）")
    return diff == 0 and three == 0


def run(cmd):
    r = subprocess.run(cmd, capture_output=True, text=True)
    out = ((r.stdout or "") + (r.stderr or "")).strip()
    if r.returncode != 0:
        print(out[-1500:])
        sys.exit(r.returncode)


def one(arts, mode, out, title, subtitle, foot, tmp):
    html = os.path.join(tmp, f"{mode}.html")      # 中间产物放临时目录，不留到交付目录
    build(arts, mode, html, title, subtitle, foot)
    prep = os.path.join(tmp, f"prep_{mode}.html")
    if BRIDGE:
        run([PY, os.path.join(HERE, "local_docx_bridge.py"), "expand", html, prep])
        run([PY, os.path.join(HERE, "local_docx_bridge.py"), "docx", prep, out])
    else:
        run([PY, os.path.join(H2D, "expand_spans.py"), html, prep])
        run([PY, os.path.join(H2D, "html2docx.py"), prep, out])
    wf = os.path.join(tmp, "widths.json")
    open(wf, "w", encoding="utf-8").write(__import__("json").dumps(WIDTHS, ensure_ascii=False))
    run([PY, os.path.join(HERE, "docx_post.py"), "--docx", out, "--widths", wf])
    print(f"  分页 {page_breaks(out, arts)} 处")
    ok = verify(prep, out)
    print(f"  自检 {'通过' if ok else '未通过：有丢字或三格空位残留，不许交付'}")
    if not ok:
        sys.exit(2)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", action="append", required=True, help="定义 ARTS 的 .py，可重复")
    ap.add_argument("--out", required=True, help="输出 .docx（--both 时作为命名基准）")
    ap.add_argument("--part", default="both", choices=["both", "student", "teacher"])
    ap.add_argument("--both", action="store_true", help="两册都出（默认行为，写法上更醒目）")
    ap.add_argument("--title", default="高考完形填空专项训练")
    ap.add_argument("--subtitle", default="")
    ap.add_argument("--foot", default="")
    a = ap.parse_args()

    arts = load(a.data)
    tmp = tempfile.mkdtemp(prefix="cloze_")
    outs = []
    if a.part in ("both", "student"):
        outs.append(one(arts, "student", re.sub(r"\.docx$", "-学生版.docx", a.out),
                        a.title, a.subtitle, a.foot, tmp))
    if a.part in ("both", "teacher"):
        outs.append(one(arts, "teacher", re.sub(r"\.docx$", "-教师版.docx", a.out),
                        a.title + "（答案与解析）", a.subtitle, a.foot, tmp))
    print("\n出卷完成：")
    for x in outs:
        print("  ", x)


if __name__ == "__main__":
    main()
