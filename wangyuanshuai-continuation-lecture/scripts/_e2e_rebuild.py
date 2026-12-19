#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""端到端验证：用本技能模板重建范式页面，确认模板能承载真实内容。

做法：从范式页面抽七节内容与标题区，套进 assets/template.html，
替换三个占位符，产出重建版，再跑 check_page.py。

用法：
    python scripts/_e2e_rebuild.py <范式页面.html> <输出.html>
"""
import io
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SKILL = os.path.dirname(HERE)


def extract(src):
    h = io.open(src, encoding="utf-8", errors="replace").read()
    h = re.sub(r'\s*data-page-node-id="[^"]*"', "", h)
    h = re.sub(r"<!--pnid:[^>]*-->", "", h)

    def between(start_pat, end_pat):
        m = re.search(start_pat, h)
        if not m:
            return ""
        rest = h[m.end():]
        e = re.search(end_pat, rest)
        return rest[:e.start()] if e else rest

    out = {}
    # 标题区
    m = re.search(r'<div class="wrap titlebar">([\s\S]*?)</div>\s*\n', h)
    out["titlebar"] = m.group(1).strip() if m else ""

    # 七节
    secs = []
    for i in range(1, 8):
        m = re.search(r'<section[^>]*id="s%d"[^>]*>' % i, h)
        if not m:
            secs.append("")
            continue
        rest = h[m.end():]
        e = re.search(r"<section|</body>", rest)
        blk = rest[:e.start()] if e else rest
        blk = blk.rsplit("</section>", 1)[0]
        secs.append(blk.strip())
    out["sections"] = secs

    # 页脚
    m = re.search(r'<div class="footer-note">([\s\S]*?)</div>', h)
    out["footer"] = m.group(1).strip() if m else ""

    # 积木块数据
    m = re.search(r"var BS\s*=\s*(\{)", h)
    if m:
        i = m.end() - 1
        depth = 0
        instr = quote = ""
        esc = False
        while i < len(h):
            ch = h[i]
            if instr:
                if esc:
                    esc = False
                elif ch == "\\":
                    esc = True
                elif ch == quote:
                    instr = False
            else:
                if ch in "\"'":
                    instr, quote = True, ch
                elif ch == "{":
                    depth += 1
                elif ch == "}":
                    depth -= 1
                    if depth == 0:
                        out["bs"] = h[m.end() - 1:i + 1]
                        break
            i += 1
    out.setdefault("bs", "{}")

    # 顶栏短名
    m = re.search(r'<span class="brand">(.*?)</span>', h, re.S)
    out["brand"] = re.sub(r"\s+", " ", m.group(1)).strip() if m else ""

    # 标题
    m = re.search(r"<title>([^<]*)</title>", h)
    out["title"] = m.group(1) if m else "读后续写讲评"
    return out


def build(src, dst):
    d = extract(src)
    tpl = io.open(os.path.join(SKILL, "assets", "template.html"),
                  encoding="utf-8").read()

    # 顶栏短名
    tpl = re.sub(r'(<span class="brand">)[\s\S]*?(</span>)',
                 lambda m: m.group(1) + d["brand"] + m.group(2), tpl, count=1)

    # 标题区
    tpl = re.sub(r'<div class="wrap titlebar">[\s\S]*?</div>\s*(?=\n<!-- ====)',
                 '<div class="wrap titlebar">\n  ' + d["titlebar"] + '\n</div>\n',
                 tpl, count=1)

    # 七节：整体替换 <section id="sN">…</section>
    for i, content in enumerate(d["sections"], 1):
        pat = re.compile(
            r'<section id="s%d">[\s\S]*?\n</section>' % i)
        new = '<section id="s%d">\n%s\n</section>' % (i, content)
        tpl, n = pat.subn(lambda m: new, tpl, count=1)
        if n != 1:
            sys.exit("模板里找不到 section s%d" % i)

    # 页脚
    tpl = re.sub(r'<div class="footer-note">[\s\S]*?</div>',
                 '<div class="footer-note">\n  ' + d["footer"] + '\n</div>',
                 tpl, count=1)

    # 占位符
    tpl = tpl.replace("/*@BLOCKS@*/{}", d["bs"])
    tpl = tpl.replace("/*@ACTCOUNT@*/6", "6")
    tpl = tpl.replace("/*@CKPREFIX@*/'cw-ck-'", "'cw-e2e-'")
    tpl = tpl.replace("<!-- 填写：页面标题 -->", d["title"])

    io.open(dst, "w", encoding="utf-8").write(tpl)
    return dst


if __name__ == "__main__":
    if len(sys.argv) < 3:
        sys.exit(__doc__)
    p = build(sys.argv[1], sys.argv[2])
    print("重建完成：", p)
