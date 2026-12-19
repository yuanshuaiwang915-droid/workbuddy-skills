# -*- coding: utf-8 -*-
"""把 words.json + 词图 拼成一页词卡课件（单文件，图默认内嵌）。

用法
  python3 build_page.py --data data/words.json --out 词图卡.html
  python3 build_page.py --data data/words.json --out 词图卡.html --external   # 图走外链，便于调试
  python3 build_page.py --data data/words.json --out 词图卡.html --title "必修一 Unit 1" --sub "……"

words.json 每条
{
  "w": "abandon",            词头
  "ipa": "/əˈbændən/", "pos": "vt. / n.",
  "defs": ["放弃", "遗弃"],    释义（lookup_word.py 的 defs 直接可用）
  "der": ["abandoned adj. …"], 派生
  "phrases": [{"type":"v.-phrase","en":"abandon a project","zh":"放弃一个项目"}],
  "sen": "The boy abandoned …", "zh": "……", "pat": "主谓宾 + 地点 + 并列谓语",
  "hl": "abandoned", "zhhl": "遗弃",          例句里要加粗的英文 / 中文
  "note": "画面说明（灰字，核对图文用）",
  "img": "img/abandon.png"                    相对 data 文件所在目录
}
"""
import argparse, base64, json, os, re

CSS = r"""
:root{
  --paper:#f6f1e7; --card:#fffdf9; --ink:#241f1a; --ink2:#5a5248; --ink3:#9a9084;
  --line:#e8dfd0; --accent:#b4553f; --accent-soft:#f7e7df; --hl:#a8402f;
  --serif:"Songti SC","Noto Serif SC",Georgia,serif;
  --sans:ui-sans-serif,-apple-system,"PingFang SC",Inter,Helvetica,sans-serif;
}
html[data-theme="coral"]{--accent:#b4553f;--accent-soft:#f8e8e1}
html[data-theme="sage"]{--accent:#6b7f5e;--accent-soft:#e9efe3}
html[data-theme="lake"]{--accent:#2f6f8f;--accent-soft:#e4eff4}
html[data-theme="ink"]{--accent:#3d4a63;--accent-soft:#e6e9f0}
*{box-sizing:border-box}
body{margin:0;background:var(--paper);color:var(--ink);font:16px/1.75 var(--serif);
     -webkit-font-smoothing:antialiased;transition:background .3s}
.top{position:sticky;top:0;z-index:20;background:rgba(246,241,231,.94);
     backdrop-filter:blur(10px);border-bottom:1px solid var(--line)}
.top .in{max-width:1180px;margin:0 auto;padding:11px 24px;display:flex;align-items:center;gap:16px}
.brand{font:600 14.5px/1 var(--sans)}
.brand b{color:var(--accent);transition:color .3s;margin-right:8px}
.brand span{color:var(--ink3);font-weight:400;font-size:12.4px}
.th{display:flex;gap:7px;margin-left:auto}
.th button{width:22px;height:22px;border-radius:50%;border:1.5px solid transparent;cursor:pointer;
     padding:0;transition:.2s}
.th button[data-k="coral"]{background:#b4553f}
.th button[data-k="sage"]{background:#6b7f5e}
.th button[data-k="lake"]{background:#2f6f8f}
.th button[data-k="ink"]{background:#3d4a63}
.th button[aria-pressed="true"]{border-color:var(--ink);transform:scale(1.07)}
.wrap{max-width:1180px;margin:0 auto;padding:0 24px 90px}
header.hd{padding:40px 0 16px}
.kicker{font:11.3px/1 var(--sans);letter-spacing:.2em;text-transform:uppercase;color:var(--ink3)}
h1{font-size:30px;line-height:1.32;margin:12px 0 9px;letter-spacing:-.01em}
h1 em{font-style:normal;color:var(--accent);transition:color .3s}
.sub{color:var(--ink2);font-size:14.6px;margin:0;max-width:800px}
.grid{margin-top:26px;display:grid;grid-template-columns:1fr 1fr;gap:26px;align-items:stretch}
.c{background:var(--card);border:1px solid var(--line);border-radius:16px;overflow:hidden;
   display:flex;flex-direction:column;
   box-shadow:0 1px 2px rgba(70,50,30,.05),0 14px 32px -22px rgba(70,50,30,.28)}
.c .im{position:relative;cursor:zoom-in;line-height:0;background:#f3e8d6}
.c .im img{width:100%;height:auto;display:block}
.c .zoom{position:absolute;right:12px;bottom:12px;font:11px/1 var(--sans);color:#6b6260;
   background:rgba(255,253,249,.92);border:1px solid var(--line);padding:6px 9px;border-radius:999px;
   opacity:0;transition:.22s}
.c .im:hover .zoom{opacity:1}
.tx{padding:22px 24px 24px;flex:1;display:flex;flex-direction:column}
.w2{display:flex;align-items:baseline;gap:12px;flex-wrap:wrap}
.w2 b{font:800 32px/1.1 var(--sans);letter-spacing:-.02em}
.ph{font:14px/1 var(--sans);color:var(--ink2)}
.ph i{font-style:normal;color:var(--accent);font-weight:600;font-size:12.4px;margin-left:8px;
   letter-spacing:.04em;transition:color .3s}
.mn{margin:13px 0 0;padding-left:18px}
.mn li{font-size:16px;margin:2px 0}
.mn li::marker{color:var(--accent);font-family:var(--sans);font-size:12.5px}
.der{margin:12px 0 0;font:12.8px/1.7 var(--sans);color:var(--ink2);background:var(--accent-soft);
   border-radius:8px;padding:10px 12px;transition:background .3s}
.der b{font-weight:600;color:var(--ink);font-size:11px;letter-spacing:.08em;margin-right:6px}
.phr{margin:10px 0 0;display:flex;flex-wrap:wrap;gap:6px}
.phr span{font:11.8px/1.5 var(--sans);color:var(--ink2);border:1px solid var(--line);
   border-radius:6px;padding:3px 8px;background:#fffdf9}
.phr span i{font-style:normal;color:var(--ink3);margin-left:4px}
.sen{margin:14px 0 0;padding-top:13px;border-top:1px dashed var(--line)}
.pat{display:inline-block;font:10.8px/1 var(--sans);letter-spacing:.1em;color:#fff;
   background:var(--accent);border-radius:4px;padding:5px 8px 4px;margin-bottom:8px;transition:background .3s}
.sen p.en{margin:0;font-size:17.5px;line-height:1.6}
.sen p.en b{color:var(--hl);font-weight:700}
.sen p.zh{margin:4px 0 0;font-size:14.4px;color:var(--ink2)}
.sen p.zh b{color:var(--hl);font-weight:600}
.note{margin:13px 0 0;margin-top:auto;font:12.4px/1.75 var(--sans);color:var(--ink3);
   border-left:2px solid var(--line);padding-left:10px}
footer.f{max-width:1180px;margin:44px auto 0;padding:30px 24px 0;border-top:1px solid var(--line);
   font:12.8px/1.9 var(--sans);color:var(--ink3)}
footer.f b{color:var(--ink2);font-weight:600}
footer.f code{font:11.8px/1.55 ui-monospace,Menlo,monospace;background:#fffdf9;border:1px solid var(--line);
   border-radius:4px;padding:2px 5px;color:var(--ink2)}
#lb{position:fixed;inset:0;background:rgba(30,24,18,.9);display:none;z-index:99;align-items:center;
   justify-content:center;padding:4vh 4vw;cursor:zoom-out}
#lb.on{display:flex}
#lb img{max-width:100%;max-height:92vh;border-radius:10px;box-shadow:0 24px 64px rgba(0,0,0,.5)}
@media(max-width:900px){
  .grid{grid-template-columns:1fr}
  h1{font-size:24px}
  .w2 b{font-size:28px}
  .sub{font-size:14px}
}
"""

JS = r"""
(function(){
  var keys=['coral','sage','lake','ink'];
  var s=localStorage.getItem('sswp-theme')||'coral';
  if(keys.indexOf(s)<0) s='coral';
  document.documentElement.setAttribute('data-theme',s);
  var btns=document.querySelectorAll('.th button');
  function paint(k){ btns.forEach(function(x){ x.setAttribute('aria-pressed', x.dataset.k===k?'true':'false'); }); }
  paint(s);
  btns.forEach(function(b){
    b.addEventListener('click',function(){
      var k=b.dataset.k;
      document.documentElement.setAttribute('data-theme',k);
      localStorage.setItem('sswp-theme',k); paint(k);
    });
  });
  var lb=document.getElementById('lb'), lbi=lb.querySelector('img');
  document.querySelectorAll('.c .im').forEach(function(w){
    w.addEventListener('click',function(){ lbi.src=w.querySelector('img').src; lb.classList.add('on'); });
  });
  lb.addEventListener('click',function(){ lb.classList.remove('on'); });
  document.addEventListener('keydown',function(e){ if(e.key==='Escape') lb.classList.remove('on'); });
})();
"""


def esc(t):
    return (t or '').replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')


def mark_sen(w):
    """例句里给目标词加粗（英文按词边界，中文只替第一处）"""
    en = esc(w.get('sen', ''))
    hl = w.get('hl') or w['w']
    if hl:
        pat = r'\b(' + re.escape(hl) + r')(s|es|ed|ing|d)?\b'
        en = re.sub(pat, lambda m: '<b>' + m.group(0) + '</b>', en, flags=re.I)
    zh = esc(w.get('zh', ''))
    zhhl = w.get('zhhl')
    if zhhl and zhhl in zh:
        zh = zh.replace(zhhl, '<b>' + zhhl + '</b>', 1)
    return en, zh


def b64(path):
    return base64.b64encode(open(path, 'rb').read()).decode()


def card(w, base, inline, plain=False):
    src = w['img']
    p = src if os.path.isabs(src) else os.path.join(base, src)
    if inline:
        src = 'data:image/png;base64,' + b64(p)
    en, zh = mark_sen(w)
    defs = w.get('cn') or w.get('defs') or []
    lis = ''.join(f'<li>{esc(x)}</li>' for x in defs)
    der = ''
    der_list = w.get('der') or []
    if isinstance(der_list, str):
        der_list = [der_list]
    if der_list:
        der = f'<div class="der"><b>派生</b>{esc(" ｜ ".join(der_list))}</div>'
    phr = ''
    ps = (w.get('phrases') or [])[:4]
    if ps and not plain:          # --plain：不配短语标签
        chips = ''.join(
            f'<span>{esc(x["en"])}<i>{esc(x["zh"])}</i></span>' for x in ps if x.get('en'))
        phr = f'<div class="phr">{chips}</div>'
    pat = f'<span class="pat">{esc(w["pat"])}</span>' if w.get('pat') else ''
    note = ''
    if w.get('note') and not plain:   # --plain：不写画面说明
        note = f'<p class="note">{esc(w["note"])}</p>'
    return f"""
    <article class="c">
      <div class="im"><img src="{src}" alt="{esc(w['w'])}"><span class="zoom">看大图</span></div>
      <div class="tx">
        <div class="w2"><b>{esc(w['w'])}</b><span class="ph">{esc(w.get('ipa',''))}<i>{esc(w.get('pos',''))}</i></span></div>
        <ol class="mn">{lis}</ol>
        {der}{phr}
        <div class="sen">{pat}<p class="en">{en}</p><p class="zh">{zh}</p></div>
        {note}
      </div>
    </article>"""


def build(data, out, inline=True, title='', sub='', kicker='', brand='', foot='', img_root='', plain=False):
    base = img_root or os.path.dirname(os.path.abspath(data))
    words = json.load(open(data, encoding='utf-8'))
    words = [w for w in words if not w.get('error')]
    title = title or '一张图讲完一个词'
    sub = sub or '图上不写一个字母，词义全靠人物、动作、道具和旁观者承担；例句把画面里的动作一次说完。'
    kicker = kicker or 'Word Picture · One Word One Scene'
    brand = brand or '词图卡'
    cards = ''.join(card(w, base, inline, plain) for w in words)
    css, js = CSS, JS
    footer = '' if (plain or not foot) else f'<footer class="f">{foot}</footer>\n'
    html = f"""<!DOCTYPE html>
<html lang="zh-CN" data-theme="coral"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{esc(title)}</title>
<style>{css}</style></head>
<body>
<div class="top"><div class="in">
  <div class="brand"><b>{esc(brand)}</b><span>{len(words)} 个词 · 图上无字</span></div>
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
  <div class="grid">{cards}</div>
</div>

{footer}
<div id="lb"><img alt=""></div>
<script>{js}</script>
</body></html>"""
    footer = '' if (plain or not foot) else f'<footer class="f">{foot}</footer>\n'
    open(out, 'w', encoding='utf-8').write(html)
    print(f'OK {out}  {len(words)} 词  {os.path.getsize(out)/1048576:.2f}MB  {"内嵌" if inline else "外链"}')
    return out


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--data', required=True)
    ap.add_argument('--out', required=True)
    ap.add_argument('--external', action='store_true', help='图不内嵌，走相对路径')
    ap.add_argument('--title')
    ap.add_argument('--sub')
    ap.add_argument('--kicker')
    ap.add_argument('--foot', default='')
    ap.add_argument('--no-foot', action='store_true', help='不要页脚方法论（默认会带）')
    ap.add_argument('--plain', action='store_true', help='极简：不配短语标签、不写画面说明、不留页脚')
    ap.add_argument('--img-root', default='', help='图片目录基准（默认 data 文件所在目录）')
    a = ap.parse_args()
    foot = a.foot or (
        '<b>取词：</b><code>lookup_word.py 词头…</code> 一次拿到音标／词性／释义／派生／口袋书短语／词典整词解说。<br>'
        '<b>造句：</b>一句写全画面 —— 基本句型 ＋ 介词短语／不定式短语／分词短语，且必须落一个原配短语（<code>ability to do sth</code>、<code>give sb a description of sth</code>）。<br>'
        '<b>出图：</b><code>Soft 3D clay illustration</code> ＋ 人物／动作／道具／旁观者 ＋ <code>every surface completely blank, no text, no letters</code>。<br>'
        '<b>图上无字</b>：单词只在页面上，否则缩到 150px 就糊成一团。')
    build(a.data, a.out, inline=not a.external, title=a.title, sub=a.sub,
          kicker=a.kicker, foot=('' if (a.no_foot or a.plain) else foot),
          img_root=a.img_root, plain=a.plain)
