# -*- coding: utf-8 -*-
"""把一份 HTML 加入「高二英语 · 试卷讲评站」，并在首页指定分组插入卡片。

用法：
  python add_to_site.py <源HTML> <站点内文件名> <角标> <标题> [来源行] [标签,标签,...] [分组名]

分组名省略时 = 「已讲评试卷」（插在该组列表顶部）；
给出其它分组名时，若该组已存在就插到该组顶部，不存在则在页脚之前**新建一组**（带 .term 标题）。

例：
  python add_to_site.py src.html 高中英语阅读高频词跟读.html "378 词" "高中英语阅读高频词 · 跟读" \
      "6 板块 · 约 40 分钟" "逐词跟读,隐藏释义,背诵计时" "学习工具"

只做本地入站；发布需在登记该 app 的原会话里用 updateExistingApp:true 完成。
"""
import re, shutil, sys, time
from pathlib import Path

SITE = Path(r"D:\2028届高二上\英语讲评站")
IDX = SITE / "index.html"
PROBE = Path(r"C:\Users\hyjhs\WorkBuddy\2026-09-21-17-38-03\_probe.txt")


def build_card(dest_name, tag, h3, source, tags):
    card = ('    <a class="card" href="%s">\n'
            '      <span class="date">%s</span>\n'
            '      <h3>%s</h3>\n' % (dest_name, tag, h3))
    if source:
        card += '      <div class="source">%s</div>\n' % source
    if tags:
        card += '      <div class="tags">%s</div>\n' % "".join("<b>%s</b>" % t.strip() for t in tags)
    card += ('      <div class="go"><strong>进入 →</strong><span>支持手机 / 电脑 / 投屏</span></div>\n'
             '    </a>\n')
    return card


def main():
    if len(sys.argv) < 5:
        sys.exit(__doc__)
    src, dest_name, tag, h3 = sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4]
    source = sys.argv[5] if len(sys.argv) > 5 else ""
    tags = [t for t in (sys.argv[6].split(",") if len(sys.argv) > 6 else []) if t.strip()]
    group = sys.argv[7] if len(sys.argv) > 7 else "已讲评试卷"

    log = []
    if not Path(src).is_file():
        sys.exit("源文件不存在：%s" % src)
    if not IDX.is_file():
        sys.exit("站点首页不存在：%s" % IDX)

    bak = SITE.parent / ("英语讲评站_index备份_%s.html" % time.strftime("%Y%m%d_%H%M%S"))
    shutil.copy2(IDX, bak)
    log.append("首页已备份 → %s" % bak)

    dest = SITE / dest_name
    shutil.copy2(src, dest)
    log.append("已入站：%s（%.1f MB）" % (dest_name, dest.stat().st_size / 1048576))

    html = IDX.read_text(encoding="utf-8")
    if dest_name in html:
        log.append("首页已存在该卡片，跳过插入")
    else:
        card = build_card(dest_name, tag, h3, source, tags)
        m = re.search(r'<div class="term">\s*<h2>%s</h2>[\s\S]*?</div>\s*<nav class="cards">' % re.escape(group), html)
        if m:
            html = html[:m.end()] + "\n" + card + html[m.end():]
            log.append("已插入「%s」组顶部" % group)
        else:
            block = ('\n  <div class="term">\n    <h2>%s</h2>\n    <span></span>\n'
                     '    <small>课堂可直接投屏</small>\n  </div>\n\n'
                     '  <nav class="cards">\n%s  </nav>\n' % (group, card))
            anchor = '  <footer class="foot">'
            assert anchor in html, "首页结构变了，找不到页脚"
            html = html.replace(anchor, block + "\n" + anchor, 1)
            log.append("已新建「%s」组并放入卡片" % group)
        IDX.write_text(html, encoding="utf-8")

    after = IDX.read_text(encoding="utf-8")
    groups = re.findall(r'<div class="term">\s*<h2>(.*?)</h2>', after, re.S)
    log.append("首页分组：%s" % groups)
    cards = re.findall(r'<a class="card" href="([^"]+)">', after)
    missing = [c for c in cards if not (SITE / c).is_file()]
    log.append("卡片共 %d：%s" % (len(cards), "全部有文件" if not missing else "缺失 %s" % missing))
    for c in cards:
        log.append("   %s" % c)
    log.append("站点目录：")
    for f in sorted(SITE.iterdir()):
        if f.is_file():
            log.append("   %12d  %s" % (f.stat().st_size, f.name))

    PROBE.write_text("\n".join(log), encoding="utf-8")
    print("\n".join(log))


if __name__ == "__main__":
    main()
