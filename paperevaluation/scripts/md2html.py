#!/usr/bin/env python3
"""极简 Markdown -> HTML（html-to-docx 白名单友好版）
只产出 html2docx 认识的块级标签：h1-h6 / p / table / blockquote / ul / ol / hr
用法：python md2html.py in.md out.html  [标题]
"""
import re, sys, html as H

src = open(sys.argv[1], encoding="utf-8").read()
out = sys.argv[2]
title = sys.argv[3] if len(sys.argv) > 3 else "文档"

lines = src.split("\n")
body = []
i = 0
n = len(lines)

def inline(t):
    t = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", t)
    # ★ 裸尖括号转义：正文里的 "<12 词""<80%" 之类会被 HTML 解析器当成标签起始，
    #   导致该行剩余文字被静默吞掉（2026-10-03 苏州卷报告实测踩到）。
    #   合法 HTML 标签必以 "/" 或 ASCII 字母开头，其余 < 一律转义。
    t = t.replace("<b>", "\x01").replace("</b>", "\x02")
    t = re.sub(r"<(?![/A-Za-z])", "&lt;", t)
    t = t.replace("\x01", "<b>").replace("\x02", "</b>")
    return t

def para(texts):
    txt = " ".join(x.strip() for x in texts).strip()
    if not txt:
        return
    body.append('<p class="nf">%s</p>' % inline(txt))

while i < n:
    ln = lines[i]
    s = ln.strip()

    # 代码块 -> blockquote 内多行段落
    if s.startswith("```"):
        i += 1
        buf = []
        while i < n and not lines[i].strip().startswith("```"):
            buf.append(lines[i])
            i += 1
        i += 1
        body.append("<blockquote>")
        for b in buf:
            t = b.strip()
            if t:
                body.append('<p class="stl">%s</p>' % inline(H.escape(t)))
        body.append("</blockquote>")
        continue

    # 水平线
    if s in ("---", "***", "___"):
        body.append("<hr/>")
        i += 1
        continue

    # 标题
    m = re.match(r"^(#{1,6})\s+(.*)$", s)
    if m:
        lv = len(m.group(1))
        body.append("<h%d>%s</h%d>" % (lv, inline(m.group(2)), lv))
        i += 1
        continue

    # 表格
    if s.startswith("|") and i + 1 < n and re.match(r"^\|[\s:\-\|]+\|$", lines[i + 1].strip()):
        def cells(row):
            r = row.strip().strip("|")
            return [c.strip() for c in r.split("|")]
        head = cells(lines[i])
        i += 2
        rows = []
        while i < n and lines[i].strip().startswith("|"):
            rows.append(cells(lines[i]))
            i += 1
        body.append("<table>")
        body.append("<tr>" + "".join("<th>%s</th>" % inline(c) for c in head) + "</tr>")
        for r in rows:
            body.append("<tr>" + "".join("<td>%s</td>" % inline(c) for c in r) + "</tr>")
        body.append("</table>")
        continue

    # 引用块
    if s.startswith(">"):
        buf = []
        while i < n and lines[i].strip().startswith(">"):
            buf.append(lines[i].strip().lstrip(">").strip())
            i += 1
        body.append("<blockquote>")
        for b in buf:
            if b:
                body.append('<p class="stl">%s</p>' % inline(b))
        body.append("</blockquote>")
        continue

    # 列表
    if re.match(r"^[-*]\s+", s) or re.match(r"^\d+\.\s+", s):
        ordered = bool(re.match(r"^\d+\.\s+", s))
        tag = "ol" if ordered else "ul"
        body.append("<%s>" % tag)
        while i < n:
            cur = lines[i].strip()
            if ordered and re.match(r"^\d+\.\s+", cur):
                body.append("<li>%s</li>" % inline(re.sub(r"^\d+\.\s+", "", cur)))
                i += 1
            elif (not ordered) and re.match(r"^[-*]\s+", cur):
                body.append("<li>%s</li>" % inline(re.sub(r"^[-*]\s+", "", cur)))
                i += 1
            else:
                break
        body.append("</%s>" % tag)
        continue

    # 普通段落（连续行合并）
    if s:
        buf = [s]
        i += 1
        while i < n:
            cur = lines[i].strip()
            if (not cur) or cur.startswith(("#", "|", ">", "-", "*", "`")) or re.match(r"^\d+\.\s+", cur) or cur in ("---", "***", "___"):
                break
            buf.append(cur)
            i += 1
        para(buf)
        continue

    i += 1

CSS = """
body { font-family: "Songti SC","SimSun",serif; max-width: 880px; margin: 24px auto; padding: 0 20px; line-height: 1.85; color: #1a1a1a; font-size: 17px; }
h1 { text-align:center; font-size:26px; margin:30px 0 6px; }
h2 { font-size:21px; border-left:5px solid #2c6e49; padding-left:10px; margin-top:34px; }
h3 { font-size:18px; color:#2c6e49; margin-top:24px; }
h4 { font-size:17px; margin-top:18px; }
p.sub { text-align:center; color:#555; font-size:15px; margin-bottom:30px; }
table { border-collapse: collapse; width:100%; margin:14px 0; font-size:15px; }
th,td { border:1px solid #999; padding:6px 9px; text-align:left; vertical-align:top; }
th { background:#e8f2ec; }
blockquote { background:#eef4f9; border-left:4px solid #2f5d8a; padding:10px 14px; margin:12px 0; font-size:15.5px; }
blockquote p { margin:3px 0; }
ul,ol { margin:10px 0 10px 22px; }
li { margin:4px 0; font-size:15.5px; }
p { font-size:16px; margin:8px 0; }
hr { border:none; border-top:1px solid #ccc; margin:22px 0; }
"""

doc = """<!DOCTYPE html>
<html lang="zh-CN"><head><meta charset="UTF-8">
<title>%s</title><style>%s</style></head>
<body>
%s
</body></html>
""" % (title, CSS, "\n".join(body))

open(out, "w", encoding="utf-8").write(doc)
print("wrote", out, "| 块数:", len(body))
