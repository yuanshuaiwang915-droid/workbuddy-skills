# -*- coding: utf-8 -*-
"""词汇短语闯关.html 交付前自检（2026-09-27 立）

对应孙老师四条要求：
  1. 字号只影响内容区（.wrap 用 var(--fs)，body/#top/#toc 固定 20px）
  2. 没有词形变化就不显示该栏
  3. 词形变化 = 与词条不同的派生词（前后缀）
  4. 词条解释正确、词形变化词正确、任何三单形式都不算

用法：python3 check_web.py [html路径]
"""
import json, re, sys, os

HERE = os.path.dirname(os.path.abspath(__file__))
HTML = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, '词汇短语闯关.html')
DICT = os.path.join(HERE, 'dict2.json')
POS_OK = {'n.', 'v.', 'adj.', 'adv.', 'prep.', 'pron.', 'conj.', 'num.', 'int.', 'art.'}

s = open(HTML, encoding='utf-8').read()
a = s.index('const ENTRIES')
end = s.index('const WL', a) if 'const WL' in s[a:] else s.index('const PER', a)
raw = s[a:end]; raw = raw[raw.index('=') + 1:].strip()
if raw.endswith(';'): raw = raw[:-1]
data = json.loads(raw)
D = json.load(open(DICT, encoding='utf-8'))

fail, warn = [], []
def F(msg): fail.append(msg)
def W(msg): warn.append(msg)

# ---- 1. 结构 / 字号作用域 ----
css = re.sub(r'\s+', '', s)
if 'body{margin:0;background:var(--bg);color:var(--ink);' not in css.replace('font-family:"PingFangSC","SongtiSC","MicrosoftYaHei",Georgia,serif;', ''):
    pass
mbody = re.search(r'body\{[^}]*\}', css)
if not mbody or 'font-size:20px' not in mbody.group(0):
    F('body 字号未固定为 20px')
if not re.search(r'\.wrap\{[^}]*font-size:var\(--fs\)', css):
    F('.wrap 未显式声明 font-size:var(--fs)')
i_top, i_wrap = s.find('id="top"'), s.find('class="wrap"')
if not (0 < i_top < i_wrap):
    F('顶栏 #top 不在 .wrap 之前（可能被字号按钮影响）')
if '<div id="toc"' not in s[:i_wrap] or s.find('<div id="toc"') > i_wrap:
    F('左侧目录 #toc 在 .wrap 之内（会被字号按钮影响）')

# ---- 2/3/4. 词形变化 ----
inf = {}
for w, v in D.items():
    d = {}
    for lab, nm in (v.get('wfs') or []):
        d.setdefault(str(nm).lower(), set()).add(lab)
    inf[w] = d

n_wf = 0
for e in data:
    word = e['word']
    hzh = e.get('hzh', '')
    if not hzh:
        F(f'[{word}] 词条释义为空')
    if '|' in hzh or '...' in hzh:
        F(f'[{word}] 词条释义残留标记: {hzh}')
    if not e.get('ipa') and ' ' not in word and '/' not in word:
        W(f'[{word}] 缺音标')
    wfs = e.get('wf') or []
    if not wfs:
        continue
    n_wf += 1
    labs = [c['lab'].lower() for c in wfs]
    if len(labs) != len(set(labs)):
        F(f'[{word}] 词形变化栏内有重复项')
    for c in wfs:
        lab = c['lab']; lo = lab.lower()
        if lo == word.lower():
            F(f'[{word}] 词形变化栏出现词条本身：{lab}')
        if c['pos'] not in POS_OK:
            F(f'[{word}] 词形变化项 {lab} 词性非法：{c["pos"]!r}')
        if not c.get('zh'):
            F(f'[{word}] 词形变化项 {lab} 释义为空')
        if '|' in c.get('zh', ''):
            F(f'[{word}] 词形变化项 {lab} 释义残留标记：{c["zh"]}')
        tag = inf.get(word.lower(), {}).get(lo)
        if tag:
            if tag & {'第三人称单数', '复数'}:
                F(f'[{word}] 词形变化栏混入屈折形式：{lab}（{"/".join(sorted(tag))}）')
            elif c['pos'] not in ('adj.', 'adv.', 'n.'):
                W(f'[{word}] 词形变化项 {lab} 与其屈折形同形，词性 {c["pos"]}')
        if lo in (word.lower() + 's', word.lower() + 'es'):
            F(f'[{word}] 疑似复数/三单：{lab}')
        if word.lower().endswith('y') and lo == word.lower()[:-1] + 'ies':
            F(f'[{word}] 疑似复数/三单：{lab}')

# ── 音节表自检（2026-11-22 追加）：只查页面里真实带的 sy 字段 ──
try:
    wa = s.index('const WL'); we = s.index('const PH', wa) if 'const PH' in s[wa:] else len(s)
    wraw = s[wa:we]; wraw = wraw[wraw.index('=') + 1:].strip().rstrip(';')
    WL = json.loads(wraw)
except Exception:
    WL = []
n_multi = n_ph = 0
for ui, unit in enumerate(WL):
    for it in unit:
        sy = it.get('sy')
        w = it.get('w', '')
        if ' ' in w:
            n_ph += 1
            if sy:
                F(f'[{w}] 短语不该有音节划分')
            continue
        if not sy:
            continue
        if len(sy) > 1:
            n_multi += 1
        if ''.join(sy) != w:
            F(f'[{w}] 音节拼接不等于词头：{"".join(sy)}')
        if len(sy) > 1 and len(sy) != len([x for x in sy if x]):
            F(f'[{w}] 音节含空段：{sy}')
sylf = os.path.join(HERE, 'syl.json')
if os.path.exists(sylf):
    _sy = {k: v for k, v in json.load(open(sylf, encoding='utf-8')).items() if not k.startswith('_')}
    miss = [it['w'] for u in WL for it in u
            if ' ' not in it.get('w', '') and it['w'] not in _sy]
    if miss:
        W(f'syl.json 未覆盖 {len(miss)} 个单词（这些词整词显示）：{miss[:6]}')

print(f'音节   : 多音节词 {n_multi}   短语 {n_ph}（不划分）   syl.json {"已读" if os.path.exists(sylf) else "无"}')
print(f'HTML   : {HTML}')
print(f'词条   : {len(data)}   有词形变化 {n_wf}   无 {len(data) - n_wf}')
print(f'FAIL   : {len(fail)}')
for x in fail: print('   ✗', x)
print(f'WARN   : {len(warn)}')
for x in warn: print('   !', x)
print('结论   :', '全部通过 ✔' if not fail else '存在必须修复的问题 ✗')
sys.exit(1 if fail else 0)
