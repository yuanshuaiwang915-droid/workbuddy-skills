# -*- coding: utf-8 -*-
"""
语篇结构 → 彩色思维导图（技能「语篇思维导图」的唯一执行脚本）

只做一件事：把「三行式语篇结构」画成彩色思维导图。不写结构、不解题、不管解析。
结构内容由上游技能 `语篇解读` 产出；没有就先跑它，别在这里现编。

子命令（四进两出）
------------------
1) json   <content.json>  -o OUT   语篇解读的 content.json（passages/parts）
2) html   <a.html> [...]  -o OUT   已含 stl 块的 HTML（paperanalysis 成品或片段），另存新文件
3) text   <a.txt|a.md>    -o OUT   纯文本三行式
4) docx   <a.docx>        -o OUT   语篇解读交付的 Word（按段落还原文本再解析）
5) inject <dir>                    就地注入 part*.html（paperanalysis 批量用，幂等）
6) strip  <dir>                    清掉已注入的导图
7) demo   <子命令> <源> [k] [out]   单张预览

通用选项
  -o/--out OUT      输出目录（默认 ./导图）
  --docx            顺带用 html-to-docx 转 Word（导图以 PNG 插入）
  --scale N         PNG 倍率，默认 2（Word 用；2 倍约 320dpi）
  --no-text         成品 HTML 里只放图，不附三行式原文
  --theme NAME      配色：classic（默认）｜warm

产物
  OUT/index.html（或按篇拆的 篇名.html）＋ OUT/figs/*.png（＋ 同名 docx）

依赖：Pillow（渲染 PNG）；转 docx 还需 python-docx + bs4（html-to-docx 技能已带）
"""
import argparse
import html as H
import json
import os
import re
import shutil
import subprocess
import sys

from PIL import Image, ImageDraw, ImageFont

CONVERTER = os.path.expanduser('~/.workbuddy/skills/html-to-docx/scripts/html2docx.py')
PY = sys.executable

# ============================================================ 字体
FONT_CANDIDATES = [
    # Windows（本机适配：2026-10-18 加入，其余几项为原作者 macOS 路径）
    'C:/Windows/Fonts/msyh.ttc',            # 微软雅黑
    'C:/Windows/Fonts/simhei.ttf',          # 黑体
    'C:/Windows/Fonts/Deng.ttf',            # 等线
    'C:/Windows/Fonts/simsun.ttc',          # 宋体
    # macOS
    '/System/Library/Fonts/Hiragino Sans GB.ttc',
    '/System/Library/Fonts/STHeiti Medium.ttc',
    '/Library/Fonts/Arial Unicode.ttf',
    '/System/Library/Fonts/Supplemental/Songti.ttc',
]
# ★ 粗体单独给一条候选链：msyh.ttc 的 index=1 是「微软雅黑 Light」（更细），
#   直接复用字体文件会把标题越加粗越细，所以 Windows 上必须走 msyhbd.ttc。
BOLD_CANDIDATES = [
    'C:/Windows/Fonts/msyhbd.ttc',
    'C:/Windows/Fonts/simhei.ttf',
    'C:/Windows/Fonts/Dengb.ttf',
    '/System/Library/Fonts/Hiragino Sans GB.ttc',
    '/System/Library/Fonts/STHeiti Medium.ttc',
]
FONT_PATH = next((p for p in FONT_CANDIDATES if os.path.exists(p)), None)
BOLD_PATH = next((p for p in BOLD_CANDIDATES if os.path.exists(p)), FONT_PATH)
if FONT_PATH is None:
    raise SystemExit('未找到中文字体，请改 mindmap.py 的 FONT_CANDIDATES')
FONT_FAMILY_SVG = 'PingFang SC,Hiragino Sans GB,Microsoft YaHei,Heiti SC,sans-serif'
_fc = {}


def font(size, bold=False):
    k = (size, bold)
    if k not in _fc:
        if bold and BOLD_PATH and os.path.exists(BOLD_PATH):
            try:
                _fc[k] = ImageFont.truetype(BOLD_PATH, size, index=0)
                return _fc[k]
            except Exception:
                pass
        try:
            _fc[k] = ImageFont.truetype(FONT_PATH, size, index=(1 if bold else 0))
        except Exception:
            _fc[k] = ImageFont.truetype(FONT_PATH, size, index=0)
    return _fc[k]


def wrap(s, size, maxw, bold=False, limit_lines=None):
    """按像素宽度贪心折行；英文单词不拦腰截断；limit_lines 超出的末行加 …"""
    if not s:
        return ['']
    f = font(size, bold)
    lines, cur = [], ''
    for ch in s:
        if f.getlength(cur + ch) <= maxw or not cur:
            cur += ch
        else:
            m = re.search(r'[A-Za-z0-9]+$', cur)
            if m and re.match(r'[A-Za-z0-9]', ch) and (m.end() - m.start()) < len(cur):
                lines.append(cur[:m.start()].rstrip())
                cur = cur[m.start():] + ch
            else:
                lines.append(cur)
                cur = ch
    if cur:
        lines.append(cur)
    if limit_lines and len(lines) > limit_lines:
        lines = lines[:limit_lines]
        last = lines[-1]
        while last and f.getlength(last + '…') > maxw:
            last = last[:-1]
        lines[-1] = last + '…'
    return lines


# ============================================================ 画布 / 配色
PAD, CENTER_W, GAP_X, CARD_W = 20, 150, 58, 572
CARD_X = PAD + CENTER_W + GAP_X
W = CARD_X + CARD_W + PAD
CARD_PAD_X, CARD_PAD_Y = 16, 13
TITLE_SIZE, BODY_SIZE = 21, 17
LH_TITLE, LH_BODY = 28, 24
CARD_GAP, BOT_GAP, BOT_PAD = 15, 16, 10
CENTER_H_MIN = 104
BG, INK, GREY, LINE_GREY = '#FBFCFE', '#1B3B5A', '#6B7280', '#D6DEE8'

THEMES = {
    'classic': [('#2563EB', '#EFF6FF'), ('#059669', '#ECFDF5'), ('#D97706', '#FFFBEB'),
                ('#7C3AED', '#F5F3FF'), ('#0891B2', '#ECFEFF'), ('#DB2777', '#FDF2F8')],
    'warm': [('#C2410C', '#FFF7ED'), ('#B45309', '#FFFBEB'), ('#15803D', '#F0FDF4'),
             ('#BE123C', '#FFF1F2'), ('#4338CA', '#EEF2FF'), ('#0F766E', '#F0FDFA')],
}
THEME = THEMES['classic']


# ============================================================ 解析：统一成 Block
# Block = {'head': 篇/段标题, 'chain': 骨架链, 'gist': 大意, 'rings': [{'label','evidence','inner'}]}

RE_P = re.compile(r'<p class="(stl|l1|l2|l3)">(.*?)</p>', re.S)
RE_HEAD = re.compile(r'<h[1-6][^>]*>(.*?)</h[1-6]>', re.S)


def clean(s):
    return H.unescape(re.sub(r'<[^>]+>', '', s)).strip()


def short_head(head):
    """长标题 → 中心节点副标题，如 '（一）B 篇｜一个家长的读书会' → 'B 篇'"""
    h = re.sub(r'^[一二三四五六七八九十]+、\s*', '', head)
    h = h.split('｜')[0].strip()
    h = re.sub(r'^\s*\d+\.\s*', '', h)
    h = re.sub(r'^（\d+）\s*', '', h)
    h = re.sub(r'^（[一二三四五六七八九十]）\s*', '', h)
    h = re.sub(r'\s*[（(].*?[)）]\s*$', '', h).strip()
    h = re.sub(r'[·\s]+答案.*$', '', h)
    h = h.replace('（', '(').replace('）', ')')
    return (h[:15] + '…') if len(h) > 16 else (h or '语篇')


def parse_html(text):
    """paperanalysis / 语篇解读 风格 HTML → [(pos, Block)]，pos 为 stl 的 <p 起点"""
    out = []
    for m in re.finditer(r'<p class="stl">', text):
        pos, i = m.start(), m.start()
        chain, gist, rings, cur = '', '', [], None
        while True:
            pm = RE_P.match(text, i)
            if not pm:
                break
            cls, raw = pm.group(1), clean(pm.group(2))
            i = pm.end()
            if cls == 'stl':
                chain = re.sub(r'^语篇结构[：:]\s*', '', raw)
            elif cls == 'l2':
                if cur is None and not rings:
                    gist = raw
                elif cur is not None:
                    cur['inner'] = raw
            elif cls == 'l1':
                cur = {'label': raw, 'evidence': '', 'inner': ''}
                rings.append(cur)
            elif cls == 'l3' and cur is not None:
                cur['evidence'] = raw
            gap = text[i:i + 120]
            if not re.match(r'\s*<p class="(?:l1|l2|l3)">', gap):
                break
            i += len(gap) - len(gap.lstrip())
        if not rings:
            continue
        heads = [clean(hm.group(1)) for hm in RE_HEAD.finditer(text[:pos])]
        head = next((h for h in reversed(heads)
                     if '语篇结构' not in h and h), heads[-1] if heads else '')
        out.append((pos, {'head': head, 'chain': chain, 'gist': gist, 'rings': rings}))
    return out


RE_LINE_STL = re.compile(r'^\s*语篇结构[：:]\s*(.+)$')
RE_LINE_GIST = re.compile(r'^\s*大意[：:]\s*(.+)$')
RE_LINE_L1 = re.compile(r'^\s*([①-⑩]|\d+[.、)]?)\s*\S*｜\s*\S+')
RE_LINE_L3 = re.compile(r'^\s*证据[｜|]\s*(.*)$')
RE_LINE_L2_IN = re.compile(r'^\s*段内[｜|]\s*(.*)$')


def parse_text(text):
    """纯文本三行式 → [Block]；往上找最近的非空行当标题"""
    lines = [l.rstrip() for l in text.splitlines()]
    blocks, cur, head = [], None, ''
    for ln in lines:
        s = ln.strip()
        m = RE_LINE_STL.match(s)
        if m:
            cur = {'head': head, 'chain': m.group(1).strip(), 'gist': '', 'rings': []}
            blocks.append(cur)
            head = ''
            continue
        if cur is None:
            if s and '语篇结构思维导图' not in s:   # 跳过导图图题等噪声行
                head = s
            continue
        m = RE_LINE_GIST.match(s)
        if m:
            cur['gist'] = m.group(1).strip()
            continue
        if RE_LINE_L1.match(s):
            cur['rings'].append({'label': s, 'evidence': '', 'inner': ''})
            continue
        m = RE_LINE_L3.match(s)
        if m and cur['rings']:
            cur['rings'][-1]['evidence'] = m.group(1).strip()
            continue
        m = RE_LINE_L2_IN.match(s)
        if m and cur['rings']:
            cur['rings'][-1]['inner'] = m.group(1).strip()
            continue
        if s.startswith(('证据', '段内')) and cur['rings']:
            key = 'evidence' if s.startswith('证据') else 'inner'
            cur['rings'][-1][key] = s.split('｜', 1)[-1].split('|', 1)[-1].strip()
    return [b for b in blocks if b['rings']]


def parse_json(path):
    """语篇解读 content.json → [Block]"""
    data = json.load(open(path, encoding='utf-8'))
    out = []
    for p in data.get('passages', []):
        out.append({
            'head': p.get('head', ''),
            'chain': re.sub(r'^语篇结构[：:]\s*', '', p.get('structure', '')),
            'gist': p.get('gist', ''),
            'rings': [{'label': q.get('head', ''),
                       'evidence': q.get('evidence', ''),
                       'inner': q.get('intra', '')} for q in p.get('parts', [])],
        })
    return data.get('title', '语篇结构思维导图'), data.get('subtitle', ''), out


def parse_docx(path):
    from docx import Document
    txt = '\n'.join(p.text for p in Document(path).paragraphs)
    return parse_text(txt)


# ============================================================ 布局
def build_layout(block, uid):
    chain = re.sub(r'[。.]\s*$', '', block['chain'])
    sub = short_head(block['head'])
    rings = block['rings']
    n = len(rings)
    tw = CARD_W - CARD_PAD_X * 2 - 34
    bw = CARD_W - CARD_PAD_X * 2 - 4
    cards = []
    for i, r in enumerate(rings):
        color, light = THEME[i % len(THEME)]
        label = re.sub(r'^\s*([①-⑩]|\d+[.、)])\s*', '', r['label'])
        ev = re.sub(r'^证据(关键词)?[｜|]\s*', '', r['evidence'])
        inn = re.sub(r'^段内[｜|]\s*', '', r['inner'])
        if len(inn) > 132:
            inn = inn[:131] + '…'
        t = wrap(label, TITLE_SIZE, tw, bold=True, limit_lines=2)
        e = wrap('证据：' + ev, BODY_SIZE, bw, limit_lines=3)
        k = wrap('段内：' + inn, BODY_SIZE, bw, limit_lines=6)
        h = (CARD_PAD_Y * 2 + LH_TITLE * len(t) + 4 + LH_BODY * len(e) + 2
             + LH_BODY * len(k))
        cards.append(dict(color=color, light=light, num=i + 1, t=t, e=e, i=k, h=h, y=0))
    col_h = sum(c['h'] for c in cards) + CARD_GAP * (n - 1)
    center_h = max(CENTER_H_MIN, min(col_h, 150))
    y0 = PAD + max(0, (center_h - col_h) / 2)
    for c in cards:
        c['y'] = y0
        y0 += c['h'] + CARD_GAP
    bot = wrap('骨架链：' + chain, BODY_SIZE, W - PAD * 2 - 24, limit_lines=2)
    bot_h = BOT_PAD * 2 + LH_BODY * len(bot)
    body_h = max(col_h, center_h)
    return dict(uid=uid, w=W, h=int(PAD + body_h + BOT_GAP + bot_h + PAD), sub=sub, n=n,
                center=dict(x=PAD, y=PAD + (body_h - center_h) / 2, w=CENTER_W, h=center_h),
                cards=cards, bot=bot, bot_y=PAD + body_h + BOT_GAP, bot_h=bot_h)


def _bezier(p0, p1, p2, p3, steps=36):
    pts = []
    for k in range(steps + 1):
        t = k / steps
        mt = 1 - t
        pts.append((mt ** 3 * p0[0] + 3 * mt * mt * t * p1[0] + 3 * mt * t * t * p2[0] + t ** 3 * p3[0],
                    mt ** 3 * p0[1] + 3 * mt * mt * t * p1[1] + 3 * mt * t * t * p2[1] + t ** 3 * p3[1]))
    return pts


def _link(L, c):
    cx = L['center']['x'] + L['center']['w']
    cy = L['center']['y'] + L['center']['h'] / 2
    ty = c['y'] + min(26, c['h'] / 2)
    return _bezier((cx, cy), (cx + 40, cy), (CARD_X - 40, ty), (CARD_X - 4, ty))


# ============================================================ 渲染
def esc(s):
    return str(s).replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')


def render_svg(L):
    u = L['uid']
    o = ['<svg xmlns="http://www.w3.org/2000/svg" class="mm-svg" viewBox="0 0 %d %d" '
         'width="%d" height="%d" font-family="%s">'
         % (L['w'], L['h'], L['w'], L['h'], FONT_FAMILY_SVG)]
    o.append('<defs>')
    for i, c in enumerate(L['cards']):
        o.append('<clipPath id="cp%s-%d"><rect x="%d" y="%d" width="%d" height="%d" rx="12"/></clipPath>'
                 % (u, i, CARD_X, c['y'], CARD_W, c['h']))
    o.append('</defs>')
    o.append('<rect width="%d" height="%d" rx="10" fill="%s" stroke="%s"/>'
             % (L['w'], L['h'], BG, LINE_GREY))
    for c in L['cards']:
        d = 'M ' + ' L '.join('%.1f,%.1f' % p for p in _link(L, c))
        o.append('<path d="%s" fill="none" stroke="%s" stroke-width="2.6" '
                 'stroke-linecap="round" opacity="0.9"/>' % (d, c['color']))
    ce = L['center']
    o.append('<rect x="%d" y="%.1f" width="%d" height="%.1f" rx="12" fill="%s"/>'
             % (ce['x'], ce['y'], ce['w'], ce['h'], INK))
    o.append('<text x="%.1f" y="%.1f" font-size="22" font-weight="bold" fill="#fff" '
             'text-anchor="middle">语篇结构</text>' % (ce['x'] + ce['w'] / 2, ce['y'] + 40))
    o.append('<text x="%.1f" y="%.1f" font-size="15" fill="#BFD3E6" text-anchor="middle">%s</text>'
             % (ce['x'] + ce['w'] / 2, ce['y'] + 66, esc(L['sub'])))
    o.append('<text x="%.1f" y="%.1f" font-size="13" fill="#8FAAC4" text-anchor="middle">%d 环</text>'
             % (ce['x'] + ce['w'] / 2, ce['y'] + 88, L['n']))
    for i, c in enumerate(L['cards']):
        o.append('<rect x="%d" y="%d" width="%d" height="%d" rx="12" fill="%s" stroke="%s"/>'
                 % (CARD_X, c['y'], CARD_W, c['h'], c['light'], c['color']))
        o.append('<g clip-path="url(#cp%s-%d)"><rect x="%d" y="%d" width="7" height="%d" fill="%s"/></g>'
                 % (u, i, CARD_X, c['y'], c['h'], c['color']))
        o.append('<circle cx="%d" cy="%d" r="12" fill="%s"/>'
                 % (CARD_X + CARD_PAD_X + 11, c['y'] + 24, c['color']))
        o.append('<text x="%d" y="%d" font-size="14" font-weight="bold" fill="#fff" '
                 'text-anchor="middle">%d</text>'
                 % (CARD_X + CARD_PAD_X + 11, c['y'] + 29, c['num']))
        ty = c['y'] + CARD_PAD_Y + 20
        for ln in c['t']:
            o.append('<text x="%d" y="%d" font-size="%d" font-weight="bold" fill="%s">%s</text>'
                     % (CARD_X + CARD_PAD_X + 32, ty, TITLE_SIZE, INK, esc(ln)))
            ty += LH_TITLE
        ty += 4
        for ln in c['e']:
            o.append('<text x="%d" y="%d" font-size="%d" fill="%s">%s</text>'
                     % (CARD_X + CARD_PAD_X, ty, BODY_SIZE, c['color'], esc(ln)))
            ty += LH_BODY
        ty += 2
        for ln in c['i']:
            o.append('<text x="%d" y="%d" font-size="%d" fill="%s">%s</text>'
                     % (CARD_X + CARD_PAD_X, ty, BODY_SIZE, GREY, esc(ln)))
            ty += LH_BODY
    o.append('<rect x="%d" y="%d" width="%d" height="%d" rx="8" fill="#EEF3F9" stroke="%s"/>'
             % (PAD, L['bot_y'], W - PAD * 2, L['bot_h'], LINE_GREY))
    by = L['bot_y'] + BOT_PAD + 17
    for ln in L['bot']:
        o.append('<text x="%d" y="%d" font-size="%d" fill="%s">%s</text>'
                 % (PAD + 12, by, BODY_SIZE, INK, esc(ln)))
        by += LH_BODY
    o.append('</svg>')
    return '\n'.join(o)


def render_png(L, path, scale=2):
    img = Image.new('RGB', (L['w'] * scale, L['h'] * scale), '#FFFFFF')
    d = ImageDraw.Draw(img)

    def R(xy, r, fill=None, outline=None, width=1):
        d.rounded_rectangle([v * scale for v in xy], radius=r * scale,
                            fill=fill, outline=outline, width=width * scale)

    R((0, 0, L['w'], L['h']), 10, fill=BG, outline=LINE_GREY)
    for c in L['cards']:
        d.line([(p[0] * scale, p[1] * scale) for p in _link(L, c)],
               fill=c['color'], width=int(2.6 * scale), joint='curve')
    ce = L['center']
    R((ce['x'], ce['y'], ce['x'] + ce['w'], ce['y'] + ce['h']), 12, fill=INK)
    cx = (ce['x'] + ce['w'] / 2) * scale
    d.text((cx, (ce['y'] + 22) * scale), '语篇结构', font=font(22, True), fill='#FFFFFF', anchor='ma')
    d.text((cx, (ce['y'] + 50) * scale), L['sub'], font=font(15), fill='#BFD3E6', anchor='ma')
    d.text((cx, (ce['y'] + 74) * scale), '%d 环' % L['n'], font=font(13), fill='#8FAAC4', anchor='ma')
    for c in L['cards']:
        R((CARD_X, c['y'], CARD_X + CARD_W, c['y'] + c['h']), 12,
          fill=c['light'], outline=c['color'])
        d.rectangle([CARD_X * scale, c['y'] * scale,
                     (CARD_X + 7) * scale, (c['y'] + c['h']) * scale], fill=c['color'])
        bx, by0 = (CARD_X + CARD_PAD_X + 11) * scale, (c['y'] + 24) * scale
        d.ellipse([bx - 12 * scale, by0 - 12 * scale, bx + 12 * scale, by0 + 12 * scale],
                  fill=c['color'])
        d.text((bx, by0), str(c['num']), font=font(14, True), fill='#FFFFFF', anchor='mm')
        ty = (c['y'] + CARD_PAD_Y + 4) * scale
        ft, fb = font(TITLE_SIZE, True), font(BODY_SIZE)
        for ln in c['t']:
            d.text(((CARD_X + CARD_PAD_X + 32) * scale, ty), ln, font=ft, fill=INK)
            ty += LH_TITLE * scale
        ty += 4 * scale
        for ln in c['e']:
            d.text(((CARD_X + CARD_PAD_X) * scale, ty), ln, font=fb, fill=c['color'])
            ty += LH_BODY * scale
        ty += 2 * scale
        for ln in c['i']:
            d.text(((CARD_X + CARD_PAD_X) * scale, ty), ln, font=fb, fill=GREY)
            ty += LH_BODY * scale
    R((PAD, L['bot_y'], W - PAD, L['bot_y'] + L['bot_h']), 8,
      fill='#EEF3F9', outline=LINE_GREY)
    by = (L['bot_y'] + BOT_PAD) * scale
    for ln in L['bot']:
        d.text(((PAD + 12) * scale, by), ln, font=font(BODY_SIZE), fill=INK)
        by += LH_BODY * scale
    img.save(path)
    return path


# ============================================================ 成品拼装
CSS = """
body{font-family:"宋体",serif;font-size:12pt;line-height:1.8;color:#1a1a1a;
     max-width:900px;margin:0 auto;padding:28px 32px;}
h1{font-family:"黑体",sans-serif;font-size:21pt;text-align:center;border-bottom:3px solid #1f6fb2;
   padding-bottom:10px;margin-bottom:4px;}
h2{font-family:"黑体",sans-serif;font-size:15.5pt;color:#1f6fb2;border-left:5px solid #1f6fb2;
   padding-left:10px;margin-top:30px;}
p{margin:7px 0;}
p.subtitle{text-align:center;font-size:11pt;color:#666;margin-top:0;}
p.stl{background:#eef4fb;border-left:3px solid #7aa9d6;padding:4px 10px;font-size:12pt;}
p.l1{font-size:12pt;margin-left:0.5cm;color:#1f6fb2;border-bottom:1px dotted #b9cfe3;
     padding-bottom:2px;font-weight:bold;}
p.l2{font-size:11pt;margin-left:1.15cm;}
p.l3{font-size:10.5pt;margin-left:1.15cm;color:#666;}
div.mm{margin:12px 0 6px;text-align:center;}
div.mm svg.mm-svg{max-width:100%;height:auto;display:inline-block;}
p.mmcap{font-size:10pt;color:#666;text-align:center;margin:2px 0 10px;}
"""


def safe_name(s):
    """文件名去掉全角括号等会被系统改名的字符"""
    s = re.sub(r'[（）【】「」《》/\\:*?"<>|]', '', str(s)).strip()
    return s or '语篇结构思维导图'


def block_html(b, svg, png_rel, with_text=True):
    """一篇：标题 + 导图 +（可选）三行式原文"""
    o = []
    if b.get('head'):
        o.append('<h2>%s</h2>' % esc(b['head']))
    o.append('<div class="mm" data-png="%s">%s</div>' % (png_rel, svg))
    o.append('<p class="mmcap">图：%s 语篇结构思维导图</p>' % esc(short_head(b.get('head', ''))))
    if with_text:
        if b.get('chain'):
            o.append('<p class="stl">语篇结构：%s</p>' % esc(b['chain']))
        if b.get('gist'):
            o.append('<p class="l2">大意：%s</p>' % esc(b['gist']))
        for r in b['rings']:
            o.append('<p class="l1">%s</p>' % esc(r['label']))
            if r['evidence']:
                o.append('<p class="l3">证据｜%s</p>' % esc(r['evidence']))
            if r['inner']:
                o.append('<p class="l2">段内｜%s</p>' % esc(r['inner']))
    return '\n'.join(o)


def build_out(blocks, out_dir, title='语篇结构思维导图', subtitle='',
              with_text=True, scale=2, split=False, docx=False):
    os.makedirs(os.path.join(out_dir, 'figs'), exist_ok=True)
    pieces, made = [], []
    for i, b in enumerate(blocks, 1):
        uid = 'b%02d' % i
        L = build_layout(b, uid)
        png = 'figs/mm_%s.png' % uid
        render_png(L, os.path.join(out_dir, png), scale=scale)
        pieces.append((b, block_html(b, render_svg(L), png, with_text), uid))
        made.append((short_head(b.get('head', '')), len(b['rings'])))
    files = []
    if split:
        for b, piece, uid in pieces:
            nm = safe_name(short_head(b.get('head', '')) or uid) + '.html'
            fp = os.path.join(out_dir, nm)
            open(fp, 'w', encoding='utf-8').write(
                '<!DOCTYPE html>\n<html lang="zh-CN">\n<meta charset="utf-8">\n<title>%s</title>\n'
                '<style>%s</style>\n%s\n' % (esc(short_head(b.get('head', ''))), CSS, piece))
            files.append(fp)
    else:
        fp = os.path.join(out_dir, 'index.html')
        body = '\n<hr/>\n'.join(p for _, p, _ in pieces)
        open(fp, 'w', encoding='utf-8').write(
            '<!DOCTYPE html>\n<html lang="zh-CN">\n<meta charset="utf-8">\n<title>%s</title>\n'
            '<style>%s</style>\n<h1>%s</h1>\n%s\n%s\n'
            % (esc(title), CSS, esc(title),
               ('<p class="subtitle">%s</p>' % esc(subtitle)) if subtitle else '', body))
        files.append(fp)
    if docx:
        for f in files:
            if os.path.exists(CONVERTER):
                subprocess.run([PY, CONVERTER, os.path.abspath(f)], check=False)
    return files, made


# ============================================================ inject（就地）
def strip_text(s):
    s = re.sub(r'<div class="mm"[^>]*>.*?</div>\s*\n', '', s, flags=re.S)
    s = re.sub(r'<p class="mmcap">.*?</p>\s*\n', '', s, flags=re.S)
    return s


MM_CSS = """
div.mm{margin:12px 0 6px;text-align:center;}
div.mm svg.mm-svg{max-width:100%;height:auto;display:inline-block;}
p.mmcap{font-size:10pt;color:#666;text-align:center;margin:2px 0 10px;}
"""


def ensure_css(head_file):
    """inject 模式只补导图相关 CSS，绝不覆盖原有 body/h1 样式"""
    s = open(head_file, encoding='utf-8').read()
    if 'div.mm{' in s:
        return False
    i = s.rfind('</style>')
    if i < 0:
        return False
    open(head_file, 'w', encoding='utf-8').write(s[:i] + MM_CSS + s[i:])
    return True


def cmd_inject(d, scale=2):
    rel, fig_dir = 'figs', os.path.join(d, 'figs')
    total = 0
    for f in sorted(os.listdir(d)):
        if not re.match(r'part\d+_.*\.html$', f):
            continue
        p = os.path.join(d, f)
        src = strip_text(open(p, encoding='utf-8').read())
        blocks = parse_html(src)
        if not blocks:
            continue
        os.makedirs(fig_dir, exist_ok=True)
        ins = []
        for k, (pos, b) in enumerate(blocks, 1):
            uid = '%s_%d' % (os.path.splitext(f)[0].split('_')[0], k)
            L = build_layout(b, uid)
            png = 'mm_%s.png' % uid
            render_png(L, os.path.join(fig_dir, png), scale=scale)
            ins.append((pos,
                        '<div class="mm" data-png="%s/%s">%s</div>\n'
                        '<p class="mmcap">图：%s 语篇结构思维导图</p>\n'
                        % (rel, png, render_svg(L), esc(short_head(b['head']))),
                        len(b['rings'])))
        out = src
        for pos, div, _ in reversed(ins):
            out = out[:pos] + div + out[pos:]
        open(p, 'w', encoding='utf-8').write(out)
        print('  %-24s +%d 张' % (f, len(ins)))
        total += len(ins)
    for f in os.listdir(d):
        if f == 'part0_head.html' and ensure_css(os.path.join(d, f)):
            print('  %-24s CSS 已补' % f)
    print('  合计 %d 张 → %s' % (total, fig_dir))
    return total


# ============================================================ CLI
def main():
    ap = argparse.ArgumentParser(description='语篇结构 → 彩色思维导图')
    ap.add_argument('cmd', choices=['json', 'html', 'text', 'docx', 'inject', 'strip', 'demo'])
    ap.add_argument('src', nargs='+', help='源文件 / 目录')
    ap.add_argument('-o', '--out', default='导图')
    ap.add_argument('--docx', action='store_true')
    ap.add_argument('--scale', type=int, default=2)
    ap.add_argument('--no-text', action='store_true')
    ap.add_argument('--split', action='store_true', help='每篇一个 HTML')
    ap.add_argument('--theme', default='classic', choices=sorted(THEMES))
    ap.add_argument('-k', type=int, default=1, help='demo：第几块')
    ap.add_argument('--png', default='/tmp/mm_demo.png', help='demo：PNG 输出路径')
    a = ap.parse_args()

    global THEME
    THEME = THEMES[a.theme]

    if a.cmd == 'inject':
        cmd_inject(a.src[0], scale=a.scale)
        return
    if a.cmd == 'strip':
        for f in sorted(os.listdir(a.src[0])):
            p = os.path.join(a.src[0], f)
            if f.endswith('.html') and 'class="mm"' in open(p, encoding='utf-8').read():
                open(p, 'w', encoding='utf-8').write(strip_text(open(p, encoding='utf-8').read()))
                print('  clean', f)
        return

    title, subtitle, blocks = '语篇结构思维导图', '', []
    if a.cmd == 'json':
        title, subtitle, blocks = parse_json(a.src[0])
    elif a.cmd == 'html':
        for f in a.src:
            for _pos, b in parse_html(open(f, encoding='utf-8').read()):
                blocks.append(b)
        title = safe_name(os.path.splitext(os.path.basename(a.src[0]))[0])
    elif a.cmd == 'text':
        for f in a.src:
            blocks += parse_text(open(f, encoding='utf-8').read())
        title = safe_name(os.path.splitext(os.path.basename(a.src[0]))[0])
    elif a.cmd == 'docx':
        for f in a.src:
            blocks += parse_docx(f)
        title = safe_name(os.path.splitext(os.path.basename(a.src[0]))[0])
    elif a.cmd == 'demo':
        f = a.src[0]
        k = int(a.src[1]) if len(a.src) > 1 else a.k          # demo 源 第k块 [png路径]
        out = a.src[2] if len(a.src) > 2 else a.png
        blocks = parse_json(f)[2] if f.endswith('.json') else (
            parse_docx(f) if f.endswith('.docx') else
            ([b for _p, b in parse_html(open(f, encoding='utf-8').read())]
             if f.endswith('.html') else parse_text(open(f, encoding='utf-8').read())))
        b = blocks[k - 1]
        L = build_layout(b, 'demo')
        render_png(L, out, scale=a.scale)
        open(out + '.svg', 'w', encoding='utf-8').write(render_svg(L))
        print('rings=%d  size=%dx%d  → %s' % (L['n'], L['w'], L['h'], out))
        return

    if not blocks:
        raise SystemExit('没解析到任何三行式语篇结构 —— 先跑「语篇解读」技能生成内容')
    files, made = build_out(blocks, a.out, title, subtitle,
                            with_text=not a.no_text, scale=a.scale,
                            split=a.split, docx=a.docx)
    print('共 %d 张导图：' % len(made))
    for nm, k in made:
        print('  %-16s %d 环' % (nm, k))
    for f in files:
        print('→', f)
    if a.docx:
        print('→', [f.replace('.html', '.docx') for f in files])


if __name__ == '__main__':
    main()
