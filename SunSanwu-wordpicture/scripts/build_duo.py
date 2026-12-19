# -*- coding: utf-8 -*-
"""同词双画风词图卡：一个词 = 两张不同画风的图 + 一套词条信息。

左 S35-01（3D 黏土） / 右 FE-060（小林墨线），同一场景、同一套动作，只换画法。

用法
  python3 build_duo.py --data data/words_duo.json --out 双画风词图卡.html
  python3 build_duo.py --data data/words_duo.json --out x.html \
      --title "同一个词，<em>两种画风各讲一遍</em>" \
      --kicker "S35-01（3D Clay） × FE-060（Minimal Ink）" \
      --sub "左黏土、右墨线，两图同一场景。"
  python3 build_duo.py --data data/words_duo.json --out x.html --external   # 图走相对路径

words_duo.json 每条（在 words.json 基础上把 img 换成 imgs）
{
  "w": "access", "ipa": "/ˈækses/", "pos": "n. / vt.",
  "defs": ["[U] 通道；入口", "[U] 使用权；接触的机会"],
  "der": ["accessible adj. 可到达的"],
  "sen": "The key gives the boy access to the small library.",
  "zh": "这把钥匙让男孩进得了那间小图书室。",
  "pat": "主谓宾宾", "hl": "access", "zhhl": "进得了",
  "imgs": [
    {"label": "S35-01 · 3D 黏土", "src": "img/access_S35.png"},
    {"label": "FE-060 · 小林墨线", "src": "img/access_FE060.png"}
  ]
}

页面口径（双画风版，已按用户定稿收敛）：
  ★ 不配短语标签、不写画面说明灰字、不留页脚方法论 —— 只有词头／音标／词性、释义、派生、例句、双图。
  需要页脚时显式给 --foot，不要改这里的默认。
"""
import argparse
import base64
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from build_page import CSS, JS, esc, mark_sen  # noqa: E402

# 双图栅格：必须 minmax(0,1fr)+定高方形+绝对定位，否则两列不等宽、图会被拉变形
EXTRA = """
.c .duo{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:1px;background:var(--line)}
.c .duo .im{background:#fff;overflow:hidden;aspect-ratio:1/1;min-width:0;padding-top:0}
.c .duo .im img{position:absolute;inset:0;width:100%;height:100%;object-fit:cover;object-position:center 42%}
.tag{position:absolute;left:11px;top:11px;z-index:2;font:10.5px/1 var(--sans);letter-spacing:.04em;
  color:#fff;background:rgba(36,31,26,.62);padding:5px 8px 4px;border-radius:999px;backdrop-filter:blur(4px)}
@media(max-width:900px){.c .duo{grid-template-columns:1fr}}
"""


def b64(p):
    with open(p, 'rb') as f:
        return base64.b64encode(f.read()).decode()


def card(w, base, inline):
    en, zh = mark_sen(w)
    defs = w.get('cn') or w.get('defs') or []
    lis = ''.join(f'<li>{esc(x)}</li>' for x in defs)
    dl = w.get('der') or []
    if isinstance(dl, str):
        dl = [dl]
    der = f'<div class="der"><b>派生</b>{esc(" ｜ ".join(dl))}</div>' if dl else ''
    pat = f'<span class="pat">{esc(w["pat"])}</span>' if w.get('pat') else ''
    figs = ''
    for im in w['imgs']:
        p = im['src'] if os.path.isabs(im['src']) else os.path.join(base, im['src'])
        src = 'data:image/png;base64,' + b64(p) if inline else im['src']
        figs += (f'<div class="im"><img src="{src}" alt="{esc(w["w"])} · {esc(im["label"])}">'
                 f'<span class="tag">{esc(im["label"])}</span><span class="zoom">看大图</span></div>')
    return f"""
    <article class="c">
      <div class="duo">{figs}</div>
      <div class="tx">
        <div class="w2"><b>{esc(w['w'])}</b><span class="ph">{esc(w.get('ipa',''))}<i>{esc(w.get('pos',''))}</i></span></div>
        <ol class="mn">{lis}</ol>
        {der}
        <div class="sen">{pat}<p class="en">{en}</p><p class="zh">{zh}</p></div>
      </div>
    </article>"""


def build(data, out, title, sub, kicker, inline=True, foot='', img_root=''):
    base = img_root or os.path.dirname(os.path.abspath(data))
    words = json.load(open(data, encoding='utf-8'))
    cards = ''.join(card(w, base, inline) for w in words)
    footer = f'<footer class="f">{foot}</footer>\n' if foot else ''
    html = f"""<!DOCTYPE html>
<html lang="zh-CN" data-theme="coral"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{esc(title)}</title>
<style>{CSS}{EXTRA}</style></head>
<body>
<div class="top"><div class="in">
  <div class="brand"><b>词图卡</b><span>{len(words)} 个词 × 2 种画风 · 图上无字</span></div>
  <div class="th" role="group" aria-label="主题色">
    <button data-k="coral" title="暖珊瑚" aria-pressed="true"></button>
    <button data-k="sage" title="鼠尾草绿" aria-pressed="false"></button>
    <button data-k="lake" title="湖蓝" aria-pressed="false"></button>
    <button data-k="ink" title="墨蓝" aria-pressed="false"></button>
  </div>
</div></div>

<div class="wrap">
  <header class="hd">
    <div class="kicker">{esc(kicker)}</div>
    <h1>{title}</h1>
    <p class="sub">{esc(sub)}</p>
  </header>
  <div class="grid" style="grid-template-columns:1fr">{cards}</div>
</div>

{footer}<div id="lb"><img alt=""></div>
<script>{JS}</script>
</body></html>"""
    with open(out, 'w', encoding='utf-8') as f:
        f.write(html)
    print(f'OK {out}  {len(words)} 词 ×2 图  {os.path.getsize(out)/1048576:.2f}MB')
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--data', default='data/words_duo.json')
    ap.add_argument('--out', default='双画风词图卡.html')
    ap.add_argument('--title', default='同一个词，<em>两种画风各讲一遍</em>')
    ap.add_argument('--sub', default='左：S35-01 —— 3D 黏土，暖光、圆润、有体积；'
                                     '右：FE-060 —— 小林漫画墨线，手感米纸、毛笔浓淡断笔、少量红黄绿平涂。'
                                     '两图同一场景、同一套动作，词义不靠文字，只靠人物与道具。')
    ap.add_argument('--kicker', default='S35-01（3D Clay） × FE-060（Minimal Ink） · One Word, Two Styles')
    ap.add_argument('--external', action='store_true', help='图走相对路径，不内嵌')
    ap.add_argument('--img-root', default='', help='图片基准目录（默认 data 文件所在目录）')
    ap.add_argument('--foot', default='', help='需要页脚时传入；双画风版默认不放页脚')
    a = ap.parse_args()
    build(a.data, a.out, a.title, a.sub, a.kicker, inline=not a.external, foot=a.foot, img_root=a.img_root)


if __name__ == '__main__':
    main()
