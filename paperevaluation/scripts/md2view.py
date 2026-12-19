#!/usr/bin/env python3
"""Markdown -> 阅读版独立 HTML（单文件、带侧栏目录、指令块一键复制、字号可调）
与 md2html.py 的分工：md2html 输出 html-to-docx 白名单 HTML（用于转 Word）；
本脚本输出给人读的单文件 HTML（保留 <pre> 代码块、加导航与复制按钮）。

用法：python md2view.py in.md out.html [标题]
"""
import re, sys, html as H

src = open(sys.argv[1], encoding="utf-8").read()
out = sys.argv[2]
title = sys.argv[3] if len(sys.argv) > 3 else "文档"

lines = src.split("\n")
body = []
toc = []
i = 0
n = len(lines)

def fmt(t):
    """行内格式化：**粗体** / `代码` / 裸尖括号转义"""
    t = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", t)
    # 保护已生成的标签
    t = t.replace("<b>", "\x01").replace("</b>", "\x02")
    t = re.sub(r"<(?![/A-Za-z])", "&lt;", t)
    t = t.replace("\x01", "<b>").replace("\x02", "</b>")
    t = re.sub(r"`([^`]+)`", r'<code class="ic">\1</code>', t)
    return t

def slug(text):
    s = re.sub(r"[^\w\u4e00-\u9fff]+", "-", text).strip("-").lower()
    return s or "sec"

while i < n:
    ln = lines[i]
    s = ln.strip()

    # 代码块 -> <pre>，带复制按钮
    if s.startswith("```"):
        i += 1
        buf = []
        while i < n and not lines[i].strip().startswith("```"):
            buf.append(lines[i])
            i += 1
        i += 1
        while buf and not buf[0].strip():
            buf.pop(0)
        while buf and not buf[-1].strip():
            buf.pop()
        if buf:
            code = H.escape("\n".join(buf))
            body.append(
                '<div class="cmd"><div class="cmdbar"><span class="tag">指令 · 可整段复制</span>'
                '<button class="cp" type="button">复制</button></div>'
                '<pre class="cmdbody">%s</pre></div>' % code
            )
        continue

    if s in ("---", "***", "___"):
        body.append("<hr/>")
        i += 1
        continue

    m = re.match(r"^(#{1,6})\s+(.*)$", s)
    if m:
        lv = len(m.group(1))
        txt = m.group(2)
        sid = slug(txt)
        tid = sid
        k = 2
        while tid in [t[0] for t in toc]:
            tid = "%s-%d" % (sid, k)
            k += 1
        if 2 <= lv <= 3:
            toc.append((tid, txt, lv))
        body.append('<h%d id="%s">%s</h%d>' % (lv, tid, fmt(txt), lv))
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
        body.append('<div class="tw"><table>')
        body.append("<thead><tr>" + "".join("<th>%s</th>" % fmt(c) for c in head) + "</tr></thead><tbody>")
        for r in rows:
            body.append("<tr>" + "".join("<td>%s</td>" % fmt(c) for c in r) + "</tr>")
        body.append("</tbody></table></div>")
        continue

    if s.startswith(">"):
        buf = []
        while i < n and lines[i].strip().startswith(">"):
            buf.append(lines[i].strip().lstrip(">").strip())
            i += 1
        body.append("<blockquote>" + "".join("<p>%s</p>" % fmt(b) for b in buf if b) + "</blockquote>")
        continue

    if re.match(r"^[-*]\s+", s) or re.match(r"^\d+\.\s+", s):
        ordered = bool(re.match(r"^\d+\.\s+", s))
        tag = "ol" if ordered else "ul"
        items = []
        while i < n:
            cur = lines[i].strip()
            if ordered and re.match(r"^\d+\.\s+", cur):
                items.append(re.sub(r"^\d+\.\s+", "", cur))
                i += 1
            elif (not ordered) and re.match(r"^[-*]\s+", cur):
                items.append(re.sub(r"^[-*]\s+", "", cur))
                i += 1
            else:
                break
        body.append("<%s>%s</%s>" % (tag, "".join("<li>%s</li>" % fmt(x) for x in items), tag))
        continue

    if s:
        buf = [s]
        i += 1
        while i < n:
            cur = lines[i].strip()
            if (not cur) or cur.startswith(("#", "|", ">", "-", "*", "`")) or re.match(r"^\d+\.\s+", cur) or cur in ("---", "***", "___"):
                break
            buf.append(cur)
            i += 1
        txt = " ".join(x.strip() for x in buf).strip()
        if txt:
            body.append("<p>%s</p>" % fmt(txt))
        continue

    i += 1

toc_html = "".join(
    '<a class="t%d" href="#%s">%s</a>' % (lv, tid, H.escape(txt))
    for tid, txt, lv in toc
)

CSS = """
:root{--bg:#f7f9f8;--card:#ffffff;--ink:#1f2421;--muted:#5c6b62;--line:#d9e3dd;
--brand:#2c6e49;--brand2:#2f5d8a;--cmd:#f2f6f3;--fs:17px;}
*{box-sizing:border-box}
html{scroll-behavior:smooth}
body{margin:0;background:var(--bg);color:var(--ink);
font-family:"Songti SC","SimSun",-apple-system,"PingFang SC","Microsoft YaHei",serif;
font-size:var(--fs);line-height:1.85}
#side{position:fixed;top:0;left:0;width:270px;height:100vh;overflow:auto;background:#eef4f0;
border-right:1px solid var(--line);padding:18px 14px 60px}
#side h4{margin:2px 0 12px;font-size:15px;color:var(--brand);letter-spacing:1px}
#side a{display:block;padding:6px 8px;margin:1px 0;border-radius:6px;color:#33413a;
text-decoration:none;font-size:13.5px;line-height:1.5}
#side a:hover{background:#dceae1;color:#14301f}
#side a.t3{padding-left:22px;font-size:12.8px;color:#55635b}
#main{margin-left:270px;padding:34px 40px 90px;max-width:1080px}
h1{font-size:30px;text-align:center;margin:6px 0 4px;color:#17301f}
h2{font-size:22px;margin:40px 0 12px;padding:8px 12px;background:#e6f0ea;
border-left:6px solid var(--brand);border-radius:4px}
h3{font-size:19px;margin:26px 0 10px;color:var(--brand)}
h4{font-size:17px;margin:18px 0 8px}
p{margin:9px 0}
hr{border:none;border-top:1px solid var(--line);margin:26px 0}
table{border-collapse:collapse;width:100%;font-size:.9em;background:var(--card);margin:14px 0}
th,td{border:1px solid var(--line);padding:7px 10px;text-align:left;vertical-align:top}
th{background:#e8f2ec;font-weight:600}
tbody tr:nth-child(even){background:#fbfdfc}
blockquote{margin:14px 0;padding:10px 16px;background:#eef4f9;border-left:4px solid var(--brand2);
border-radius:4px;color:#2b3f52}
blockquote p{margin:4px 0}
ul,ol{margin:10px 0 10px 24px;padding:0}
li{margin:5px 0}
code.ic{background:#eef2ef;padding:1px 5px;border-radius:4px;font-size:.92em;
font-family:ui-monospace,Menlo,Consolas,monospace}
.tw{overflow-x:auto}
.cmd{background:var(--card);border:1px solid var(--line);border-radius:10px;margin:16px 0;
box-shadow:0 1px 3px rgba(20,50,35,.06)}
.cmdbar{display:flex;justify-content:space-between;align-items:center;gap:10px;
padding:7px 12px;border-bottom:1px solid var(--line);background:#f3f8f5;border-radius:10px 10px 0 0}
.tag{font-size:12.5px;color:var(--brand);letter-spacing:.5px}
.cp{background:var(--brand);color:#fff;border:none;border-radius:6px;padding:5px 14px;
font-size:13px;cursor:pointer}
.cp:hover{background:#22583a}
.cp.done{background:#8a6d3b}
.cmdbody{margin:0;padding:14px 16px;overflow-x:auto;background:var(--cmd);border-radius:0 0 10px 10px;
font-family:ui-monospace,Menlo,Consolas,monospace;font-size:14px;line-height:1.75;
white-space:pre;color:#20302a}
#top{position:fixed;right:18px;bottom:20px;display:flex;gap:8px;align-items:center;
background:rgba(255,255,255,.95);border:1px solid var(--line);border-radius:30px;padding:6px 12px;
box-shadow:0 2px 10px rgba(20,50,35,.12)}
#top button{border:none;background:#e8f2ec;color:var(--brand);border-radius:20px;
width:32px;height:32px;font-size:16px;cursor:pointer}
#top button:hover{background:#d6e7dd}
#toggle{display:none}
@media (max-width:900px){
  #side{transform:translateX(-100%);transition:.25s;z-index:20;width:78vw}
  #side.open{transform:none}
  #main{margin-left:0;padding:20px 16px 90px}
  #toggle{display:block;position:fixed;left:12px;top:12px;z-index:30;background:var(--brand);
  color:#fff;border:none;border-radius:8px;padding:8px 12px;font-size:15px}
  h1{font-size:24px}
  body{font-size:16px}
}
@media print{
  #side,#top,#toggle{display:none}
  #main{margin:0;padding:0;max-width:none}
  body{font-size:11pt;background:#fff}
  .cmd{break-inside:avoid;box-shadow:none}
  h2{break-after:avoid}
  table{break-inside:auto}
}
"""

JS = """
document.querySelectorAll('.cp').forEach(function(btn){
  btn.addEventListener('click', function(){
    var pre = btn.closest('.cmd').querySelector('.cmdbody');
    var txt = pre.innerText;
    var done = function(){ btn.textContent='已复制'; btn.classList.add('done');
      setTimeout(function(){ btn.textContent='复制'; btn.classList.remove('done'); }, 1600); };
    if (navigator.clipboard && navigator.clipboard.writeText) {
      navigator.clipboard.writeText(txt).then(done, function(){ fallback(txt, done); });
    } else { fallback(txt, done); }
  });
});
function fallback(t, cb){
  var ta = document.createElement('textarea');
  ta.value = t; document.body.appendChild(ta); ta.select();
  try { document.execCommand('copy'); cb(); } catch(e) { alert('复制失败，请手动选择'); }
  document.body.removeChild(ta);
}
var root = document.documentElement;
var size = 17;
function setFs(v){ size = Math.max(13, Math.min(26, v)); root.style.setProperty('--fs', size + 'px'); }
document.getElementById('aminus').onclick = function(){ setFs(size - 1); };
document.getElementById('aplus').onclick  = function(){ setFs(size + 1); };
var tg = document.getElementById('toggle'), sd = document.getElementById('side');
if (tg) { tg.onclick = function(){ sd.classList.toggle('open'); }; }
"""

doc = """<!DOCTYPE html>
<html lang="zh-CN"><head><meta charset="UTF-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>%s</title><style>%s</style></head>
<body>
<nav id="side"><h4>目　录</h4>%s</nav>
<button id="toggle">目录</button>
<main id="main">%s</main>
<div id="top"><button id="aminus" title="缩小字号">A-</button><button id="aplus" title="放大字号">A+</button></div>
<script>%s</script>
</body></html>
""" % (H.escape(title), CSS, toc_html, "\n".join(body), JS)

open(out, "w", encoding="utf-8").write(doc)
print("wrote", out, "| 块数:", len(body), "| 目录项:", len(toc))
