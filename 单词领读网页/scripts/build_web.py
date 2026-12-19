# -*- coding: utf-8 -*-
"""生成《译林教材单元词汇 · 领读+全解》单文件网页。

页面结构
  首页封面 → 点击进入 → 次页（顶部固定栏 + 左侧可收缩目录 + 中间两个大按钮）
      ├─ 单词全解：词条卡片（词形变化 / 短语 / 填空）
      └─ 单词领读：左＝当前词条超大显示（词 70px、音标+释义 45px），右＝词汇表列表（读到即高亮）
                   顶部固定条：开始 / 暂停 / 停止 / 倍速；右栏底部：上一页 / 下一页 / 自动连读
                   最底部：单词间隔秒数（默认 3 秒）

主题：黑（默认）／白／浅蓝／绿／粉，全部走 CSS 变量，按钮颜色随主题联动。
字号：A＋/A－ 只作用于内容区（body 固定 20px，.wrap 用 var(--fs)，领读大字用 var(--rk) 等比缩放）。
配音：audio_w/u{单元}_{序号}.mp3（男声+女声连读，中间不停）。
"""
import json, re, sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mark import locate
from collections import OrderedDict

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, 'all.json')
DICT = os.path.join(HERE, 'dict2.json')
WLF = os.path.join(HERE, 'wordlist.json')
EXTRAF = os.path.join(HERE, 'unit_extra.json')
# ── 版式配置（整册版 / 单单元版只改这三行，或用环境变量临时覆盖）──
OUTNAME    = os.environ.get('VOCAB_OUT')   or '词汇短语闯关.html'
BOOK_TITLE = os.environ.get('VOCAB_TITLE') or '译林教材单元词汇全解'
BOOK_SUB   = os.environ.get('VOCAB_SUB')   or ''      # 封面副标，如 'Back to school · 66 个词条'
OUT = os.path.join(HERE, OUTNAME)

rows = json.load(open(SRC, encoding='utf-8'))
DICT2 = json.load(open(DICT, encoding='utf-8'))
WORDLIST = json.load(open(WLF, encoding='utf-8'))
# 后加的单元（如选择性必修·第一册 Unit 4）没有有道词典数据，释义/词形变化/音标
# 一律以《词汇短语例句应用》与《教材词汇表》原文为准，由 import_example_unit.py 写入。
EXTRA = json.load(open(EXTRAF, encoding='utf-8')) if os.path.exists(EXTRAF) else {}

units_order = []
for r in rows:
    if r['unit'] not in units_order:
        units_order.append(r['unit'])

entries = OrderedDict()
for i, r in enumerate(rows):
    key = (r['unit'], r['no'], r['word'])
    entries.setdefault(key, []).append(i)

from vocab_logic import build_hzh, build_wf, HZH_OVERRIDE, WF_DROP

def esc(s): return (s or '').replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')

data_entries = []
miss = 0
for eid, ((unit, no, word), idxs) in enumerate(entries.items()):
    ui = units_order.index(unit)
    EX = EXTRA.get(unit) or {}
    ipa = (EX.get('ipa', {}).get(word)
           or (DICT2.get(word) or {}).get('ipa', '') or '')
    hzh = EX.get('hzh', {}).get(word) or build_hzh(word, idxs, rows, DICT2, HZH_OVERRIDE.get(word))
    wf = EX.get('wf', {}).get(word)
    if wf is None:
        wf = build_wf(word, idxs, rows, DICT2, WF_DROP.get(word, ()))
    if not wf:
        wf = None
    phs, sents = [], []
    for i in idxs:
        r = rows[i]
        if (r['ph'] or '').strip() and (r['ph'], r['cn']) not in [(p['ph'], p['cn']) for p in phs]:
            phs.append({'ph': r['ph'], 'cn': r['cn']})   # 同一短语被多句例证时只列一次
        en = r['en']
        if not (en or '').strip():      # 只有释义、没有例句的词条（教材词汇表补入）
            continue
        loc = locate(en, r['ph'])
        if loc:
            lo, hi, hit, total = loc
            ws = list(re.finditer(r"[A-Za-z'’]+", en))
            s, e = ws[lo].start(), ws[hi].end()
            b = [s, e]; ans = en[s:e]
        else:
            miss += 1; b = None; ans = ''
        sents.append({'en': en, 'zh': r['zh'], 'g': r['genre'], 'b': b, 'ans': ans, 'idx': i})
    data_entries.append({'id': eid, 'u': ui, 'no': no, 'word': word,
                         'ipa': ipa, 'hzh': hzh, 'wf': wf, 'phs': phs, 'sents': sents})

print('词条', len(data_entries), '例句', sum(len(e['sents']) for e in data_entries),
      '未定位', miss, '有词形变化栏', sum(1 for e in data_entries if e['wf']),
      '无', sum(1 for e in data_entries if not e['wf']),
      '释义为空', sum(1 for e in data_entries if not e['hzh']))

# 领读词表：按 units_order 顺序输出，附带单元内序号
# 源数据里词性标记常与汉字粘连（`n. 个人adj. 单独的`），故不加前导限定；长词性排前面
POS_TAG = re.compile(r'(?:vt|vi|adj|adv|prep|pron|conj|num|int|art|n|v)\.')
CN_CHAR = re.compile(r'[\u4e00-\u9fff]')
PAREN = re.compile(r'[（(][^）)]*[）)]')


def brief_cn(h, word=''):
    """右栏列表只放「一个汉语词」：剥词性 → 取首个含中文的义段 → 去括注/音标/英文头 → 取首个顿逗段。"""
    if not h:
        return ''
    t = POS_TAG.sub('；', h)
    t = re.sub(r'\s*&\s*', '', t)                     # `vi. & vt.` 留下的孤儿 &
    t = re.sub(r'/[^/]{2,}/', '', t)                  # 行内音标
    t = re.sub(r'\(\d+\)', '；', t)                    # 教材页码，常是同行下一个词条的分界
    if word and t.lower().startswith(word.lower()):
        t = t[len(word):]                              # 短语词条正文常以词头开头
    seg = ''
    for p in re.split(r'[；;]', t):
        p2 = PAREN.sub('', p).strip(' 　·.…-')
        if CN_CHAR.search(p2):                         # 跳过「(AmE flavor)」「(shot, shot)」这类标注段
            seg = p2
            break
    if not seg:
        seg = PAREN.sub('', t).strip(' 　·.…-')
    seg = re.split(r'[，,、]', seg)[0]
    seg = re.sub(r"^[A-Za-z\s\.\-'’&]+", '', seg).strip(' 　·.…-')
    return seg[:8]


wl_units = []
# 音节划分表：syl.json（键＝词头，值＝音节数组，拼接后必须与词头完全一致）
SYLF = os.path.join(HERE, 'syl.json')
SYL = {}
if os.path.exists(SYLF):
    _sy = json.load(open(SYLF, encoding='utf-8'))
    SYL = {k: v for k, v in _sy.items() if not k.startswith('_')}
    _bad = [w for w, ss in SYL.items() if ''.join(ss) != w]
    assert not _bad, f'syl.json 拼接与词头不一致：{_bad[:5]}'
for ui, uname in enumerate(units_order):
    items = WORDLIST.get(uname, [])
    lst = []
    for ni, it in enumerate(items):
        lst.append({'w': it['w'], 'ipa': it['ipa'], 'b': it['body'],
                    'cn': brief_cn(it['body'], it['w']),
                    's': 1 if it.get('star') else 0,
                    # 短语（词头含空格）不做音节划分
                    'sy': None if ' ' in it['w'] else SYL.get(it['w']),
                    'f': f'audio_w/u{ui}_{ni}.mp3'})
    wl_units.append(lst)
HAS_SYL = any(i['sy'] and len(i['sy']) > 1 for x in wl_units for i in x)
print('领读词表', [len(x) for x in wl_units], '合计', sum(len(x) for x in wl_units),
      '多音节词', sum(1 for x in wl_units for i in x if i['sy'] and len(i['sy']) > 1),
      '无音节数据(整词显示)', sum(1 for x in wl_units for i in x if not i['sy']))
if not HAS_SYL:
    print('⚠ 未读到 syl.json（或表内无多音节词）→ 不做音节分块，「彩色音节」开关不出现')

# ---------- 课文短语（默写·汉翻英专用） ----------
# 严格取自《高中译林版新教材词汇表（每页一单元）.docx》对应单元的**短语词条**：
#   短语 = 词头含空格，且
#     ① 释义不以词性标记开头（`n.点名` 的 roll call 是名词复合词，不是短语）；
#     ② 音标不覆盖整个词头（`dim sum /ˌdɪm sʌm/` 同理）。
# 逐条核对过 6 个单元，落选 2 条：roll call（n. 点名）、dim sum（n. 点心）。
PHRASE_DROP = {'roll call', 'dim sum'}
POS_AT_HEAD = re.compile(r'^(?:n|v|vt|vi|adj|adv|prep|pron|conj|num|int|art|aux|abbr|pl)\.')


def phrase_acc(w):
    """批改时的可接受写法：课本原形 + 去掉括注 + 只脱括号保留内容。"""
    alts = [w]
    if re.search(r'[（(]', w):
        a = re.sub(r'\s+', ' ', re.sub(r'[（(][^）)]*[）)]', '', w)).strip()
        b = re.sub(r'\s+', ' ', re.sub(r'[（）()]', '', w)).strip()
        for x in (a, b):
            if x and x not in alts:
                alts.append(x)
    return '/'.join(alts) if len(alts) > 1 else ''


phrases, dropped = [], []
for ui, uname in enumerate(units_order):
    for it in WORDLIST.get(uname, []):
        w = it['w']
        if ' ' not in w:
            continue
        if w in PHRASE_DROP or POS_AT_HEAD.match(it['body'] or '') or ' ' in (it['ipa'] or ''):
            dropped.append((uname, w)); continue
        phrases.append({'u': ui, 'w': w, 'cn': it['body'], 'acc': phrase_acc(w)})
print('课文短语', len(phrases), [sum(1 for p in phrases if p['u'] == i) for i in range(len(units_order))],
      '落选', dropped)

# ---------- 样式 ----------
STYLE = r'''
:root{
 --fs:20px; --rk:1;
 --bg:#0b0d0e; --card:#16191b; --line:#2b3136; --ink:#f1f5f8; --gray:#a7b2ba;
 --blue:#5cc8ff; --green:#43d69a; --gold:#ffcc4d;
 --topbg:linear-gradient(90deg,#141719,#101315); --soft:#1b1f22;
 --toc:#08090a; --tocline:#242a2e; --tocink:#e8eef2;
 --btn:#232a30; --btntext:#eef4f8; --btnline:#3a444c;
 --b2:#1f6f9e; --b3:#8a6113;
}
html[data-theme="bai"]{
 --bg:#f5f8fa; --card:#ffffff; --line:#dbe4ea; --ink:#16222a; --gray:#5c6b75;
 --blue:#0f6ea8; --green:#128a5f; --gold:#d99a00;
 --topbg:linear-gradient(90deg,#ffffff,#f2f6f9); --soft:#f2f7fa;
 --toc:#123b2f; --tocline:#1e5b48; --tocink:#eafff4;
 --btn:#128a5f; --btntext:#ffffff; --btnline:#cbd8e0;
 --b2:#0f6ea8; --b3:#c07a12;
}
html[data-theme="lan"]{
 --bg:#e7f3fc; --card:#ffffff; --line:#c3ddf0; --ink:#123047; --gray:#4a6b83;
 --blue:#0b6fb0; --green:#0d7f6f; --gold:#c98b00;
 --topbg:linear-gradient(90deg,#d8ecfb,#e8f4fd); --soft:#f2f9ff;
 --toc:#0d3d5c; --tocline:#175d86; --tocink:#eaf6ff;
 --btn:#0b6fb0; --btntext:#ffffff; --btnline:#a9cde6;
 --b2:#0d7f6f; --b3:#c07a12;
}
html[data-theme="lv"]{
 --bg:#e9f7ef; --card:#ffffff; --line:#c4e6d3; --ink:#12312a; --gray:#4a6b5c;
 --blue:#0f6ea8; --green:#14915f; --gold:#bf8a00;
 --topbg:linear-gradient(90deg,#dcf3e7,#eafaef); --soft:#f3fbf6;
 --toc:#134a35; --tocline:#1e6a4d; --tocink:#eefff7;
 --btn:#14915f; --btntext:#ffffff; --btnline:#aedcc5;
 --b2:#0f6ea8; --b3:#b9800f;
}
html[data-theme="fen"]{
 --bg:#fdeef3; --card:#ffffff; --line:#f2cfdb; --ink:#431f2b; --gray:#7d5563;
 --blue:#b3327a; --green:#2e8b6a; --gold:#c08a12;
 --topbg:linear-gradient(90deg,#fbdde9,#fdeef3); --soft:#fff5f9;
 --toc:#6a2340; --tocline:#8c3355; --tocink:#ffeef5;
 --btn:#b3327a; --btntext:#ffffff; --btnline:#eec2d3;
 --b2:#8c3355; --b3:#c08a12;
}
/* 音节配色：深色主题用亮色，浅色主题用深色，保证对比度 */
html{--sy1:#5cc8ff;--sy2:#ff7b93;--sy3:#43d69a;--sy4:#c3a2ff;--sy5:#ffab5c;
     --sy6:#5fd6e0;--sy7:#ff8fd0;--sy8:#ffd45c;}
html[data-theme="bai"],html[data-theme="lan"],html[data-theme="lv"],html[data-theme="fen"]{
 --sy1:#1d4ed8;--sy2:#e11d48;--sy3:#059669;--sy4:#7c3aed;--sy5:#ea580c;
 --sy6:#0891b2;--sy7:#c026d3;--sy8:#b45309;}
*{box-sizing:border-box;}
body{margin:0;background:var(--bg);color:var(--ink);
font-family:"PingFang SC","Songti SC","Microsoft YaHei",Georgia,serif;font-size:20px;line-height:1.9;}
button{font-size:.82em;padding:7px 13px;border-radius:9px;border:1px solid var(--btnline);
background:var(--btn);color:var(--btntext);font-weight:700;cursor:pointer;transition:.15s;}
button:hover{filter:brightness(1.1);}
button.b2{background:var(--b2);border-color:transparent;}
button.b3{background:var(--b3);border-color:transparent;}
button.ghost{background:transparent;color:var(--ink);border:1.5px solid var(--btnline);}
button.on{outline:3px solid var(--gold);}
button:disabled{opacity:.45;cursor:not-allowed;}
/* 顶部栏 */
#top{position:sticky;top:0;z-index:30;background:var(--topbg);color:var(--ink);
border-bottom:2px solid var(--line);padding:9px 14px;display:flex;align-items:center;gap:10px;flex-wrap:wrap;
box-shadow:0 2px 8px rgba(0,0,0,.18);}
#top .left{display:flex;align-items:center;gap:8px;flex-wrap:wrap;}
#top .right{margin-left:auto;display:flex;align-items:center;gap:6px;flex-wrap:wrap;}
#top select{font-size:.82em;padding:6px 8px;border-radius:8px;border:1px solid var(--btnline);
background:var(--card);color:var(--ink);max-width:200px;}
#fsLab{font-weight:700;color:var(--blue);min-width:3.2em;text-align:center;}
.thememenu{position:absolute;top:110%;left:0;z-index:60;background:var(--card);border:1px solid var(--line);
border-radius:12px;padding:8px;display:none;flex-direction:column;gap:5px;min-width:150px;box-shadow:0 8px 24px rgba(0,0,0,.35);}
.thememenu.show{display:flex;}
.thememenu button{display:flex;align-items:center;gap:8px;text-align:left;font-weight:600;}
.sw{width:14px;height:14px;border-radius:50%;border:1px solid rgba(128,128,128,.6);display:inline-block;}
/* 「选择模式」下拉 */
.thememenu.mode{min-width:200px;}
.thememenu.mode button{display:block;padding:9px 12px;line-height:1.35;}
.thememenu.mode button b{display:block;font-weight:800;}
.thememenu.mode button small{display:block;font-weight:400;font-size:.78em;opacity:.72;margin-top:3px;}
.thememenu button.on{background:var(--gold);color:#241a00;}
/* 目录条 */
#toc{position:fixed;left:0;top:0;bottom:0;width:232px;background:var(--toc);color:var(--tocink);z-index:40;
display:flex;flex-direction:column;transition:transform .25s;box-shadow:3px 0 16px rgba(0,0,0,.28);}
#toc.closed{transform:translateX(-232px);}
.toc-head{padding:12px 12px 8px;font-weight:800;font-size:1.05em;display:flex;align-items:center;
justify-content:space-between;border-bottom:1px solid var(--tocline);}
.toc-head button{background:transparent;color:var(--tocink);border:1px solid var(--tocline);padding:2px 9px;font-size:.9em;}
.toc-units{padding:8px;display:flex;flex-direction:column;gap:5px;flex:1;overflow:auto;}
.toc-units button{background:var(--tocline);color:var(--tocink);text-align:left;font-size:.82em;padding:6px 10px;border:none;}
.toc-units button.on{background:var(--gold);color:#241a00;}
#tocTab{position:fixed;left:0;top:64px;z-index:39;background:var(--btn);color:var(--btntext);
border-radius:0 9px 9px 0;padding:8px 10px;font-size:.85em;box-shadow:2px 2px 8px rgba(0,0,0,.35);}
body.toc-open{padding-left:232px;}
body.toc-open #top{padding-left:246px;}
/* 内容区（字号只在这里变） */
.wrap{max-width:1180px;margin:0 auto;padding:14px 14px 90px;font-size:var(--fs);}
#pg{position:sticky;top:var(--topH,62px);z-index:15;background:var(--bg);padding:8px 14px;display:flex;
align-items:center;justify-content:center;gap:14px;flex-wrap:wrap;}
#pg .pgi{font-weight:700;color:var(--blue);}
/* 模式选择页 */
#mode{display:flex;flex-direction:column;align-items:center;justify-content:center;gap:34px;padding:9vh 20px;}
#mode h2{font-size:1.6em;margin:0;color:var(--ink);letter-spacing:2px;font-weight:900;}
.modebtns{display:flex;gap:34px;flex-wrap:wrap;justify-content:center;}
.modebtn{font-size:1.5em;padding:30px 46px;border-radius:22px;font-weight:900;letter-spacing:3px;
box-shadow:0 8px 26px rgba(0,0,0,.32);}
.modebtn small{display:block;font-size:.42em;font-weight:600;letter-spacing:0;opacity:.85;margin-top:8px;}
/* 词条卡片 */
.card{background:var(--card);border:1px solid var(--line);border-radius:14px;padding:14px 18px;margin:14px 0;
box-shadow:0 2px 10px rgba(0,0,0,.16);}
.chead{display:flex;align-items:center;gap:10px;flex-wrap:wrap;margin-bottom:8px;}
.chead .wn{font-size:1.15em;font-weight:800;color:var(--blue);}
.chead .ipa{color:var(--gold);font-style:italic;font-weight:600;}
.chead .hzh{color:var(--green);font-size:.9em;}
.fav{cursor:pointer;font-size:1.3em;background:none;border:none;padding:2px 6px;color:var(--gold);margin-left:auto;}
.fav.no{color:var(--gray);}
.sec{margin:10px 0 4px;}
.sech{font-weight:800;color:var(--green);font-size:.92em;padding-left:10px;border-left:5px solid var(--green);
margin:8px 0 6px;background:var(--soft);border-radius:0 6px 6px 0;}
.sech.wf{border-left-color:var(--blue);}
.wf-row{display:flex;flex-wrap:wrap;gap:8px;align-items:center;padding:4px 6px;}
.wf-chip{background:var(--soft);border:1px solid var(--line);color:var(--ink);border-radius:20px;padding:3px 11px;font-size:.84em;}
.wf-chip b{color:var(--blue);}
.wf-chip i{color:var(--gold);font-style:normal;}
.wf-chip .zh{color:var(--green);}
.ph{color:var(--ink);font-size:.94em;margin:4px 0 2px 6px;padding:4px 8px;background:var(--soft);border-radius:8px;}
.ph .tag{font-weight:700;color:var(--green);}
.sent{display:flex;align-items:flex-start;gap:10px;margin:10px 0 4px 6px;padding:8px 10px;border-radius:10px;background:var(--soft);}
.sent.playing{outline:2px solid var(--gold);}
.sent .snd{cursor:pointer;font-size:1.2em;background:none;border:none;padding:0 4px;flex:none;color:var(--blue);}
.sent .body{flex:1;}
.sent .en{font-weight:600;}
.sent .num{color:var(--blue);font-weight:800;margin-right:4px;}
.blank{border:none;border-bottom:2px dashed var(--gold);background:transparent;font:inherit;font-weight:600;
color:var(--ink);padding:0 4px;text-align:center;}
.blank:focus{outline:none;border-bottom-color:var(--blue);}
.blank.filled{color:var(--green);}
.ansbtn{font-size:.72em;padding:3px 9px;background:var(--b3);color:#fff;border-radius:8px;flex:none;}
.ansbtn.cleared{background:var(--gray);}
.trans{color:var(--gray);font-size:.9em;margin:2px 0 0 4px;}
.meta{margin-top:4px;display:flex;align-items:center;gap:8px;flex-wrap:wrap;}
.gb{font-size:.7em;padding:1px 7px;border-radius:9px;color:#fff;}
.g-应用文{background:#1f7fd0;} .g-记叙文{background:#128a5f;} .g-议论文{background:#c07a12;} .g-记叙文-情绪动作{background:#8a5bb5;}
#empty{text-align:center;color:var(--gray);padding:40px;font-size:1.1em;}
#toast{position:fixed;left:50%;bottom:78px;transform:translateX(-50%);background:var(--card);color:var(--ink);
border:1px solid var(--line);padding:10px 18px;border-radius:10px;font-size:.9em;opacity:0;transition:.25s;z-index:260;pointer-events:none;}
#toast.show{opacity:.97;}
/* 领读页 */
#reader{position:fixed;left:0;right:0;top:var(--topH,58px);bottom:0;z-index:25;display:none;
flex-direction:column;background:var(--bg);}
body.toc-open #reader{left:232px;}
#reader.on{display:flex;}
.rbar{flex:none;display:flex;gap:10px;align-items:center;justify-content:center;flex-wrap:wrap;
padding:8px 12px;background:var(--soft);border-bottom:2px solid var(--line);}
.rbar button{font-size:.9em;padding:8px 16px;}
.rstat{font-weight:700;color:var(--blue);font-size:.86em;}
/* 领读页手动输入设置 */
.rbar .rset{display:flex;align-items:center;gap:6px;font-size:.86em;color:var(--gray);font-weight:700;}
.rbar .rset input[type=number]{width:60px;padding:5px 6px;border-radius:8px;border:1px solid var(--btnline);
background:var(--card);color:var(--ink);font-size:1em;font-weight:800;text-align:center;}
.rbar .rchk{display:flex;align-items:center;gap:5px;font-size:.86em;color:var(--gray);font-weight:700;
cursor:pointer;user-select:none;white-space:nowrap;}
.rbar .rchk input[type=checkbox]{width:16px;height:16px;accent-color:var(--blue);cursor:pointer;}
.rbsep{width:1px;height:22px;background:var(--line);flex:none;}
/* 电脑模式：左（超大词条+音标+释义）: 右（目录词条）= 7 : 3 */
.rgrid{flex:1;display:grid;grid-template-columns:minmax(0,7fr) minmax(0,3fr);min-height:0;}
.rleft{display:flex;flex-direction:column;justify-content:center;align-items:center;text-align:center;
padding:18px 16px;overflow:auto;border-right:2px solid var(--line);}
#bigWord{font-size:calc(70px * var(--rk));line-height:1.15;font-weight:900;color:var(--ink);
letter-spacing:1px;word-break:break-word;}
/* 音节块：底边色条 + 右上角带圈序号 */
#bigWord .syl{display:inline-block;position:relative;padding:.02em .09em .06em;margin:.13em .02em 0;
border-bottom:.045em solid transparent;border-radius:.10em;line-height:1.10;}
#bigWord .syl-no{position:absolute;top:-.36em;right:-.18em;min-width:1.7em;height:1.7em;line-height:1.7em;
border-radius:50%;text-align:center;font-size:.22em;font-weight:800;color:#fff;letter-spacing:0;
font-family:"Segoe UI",system-ui,sans-serif;box-shadow:0 1px 5px rgba(0,0,0,.35);}
#bigWord .sylsep{display:inline-block;margin:0 .05em;opacity:.5;font-weight:700;}
/* 英文单词 : 汉语 = 2 : 1（单词 70px → 汉语 35px；音标取中间值） */
#bigIpa{font-size:calc(42px * var(--rk));line-height:1.3;color:var(--gold);font-style:italic;margin-top:14px;
word-break:break-word;}
#bigMean{font-size:calc(35px * var(--rk));line-height:1.45;color:var(--green);margin-top:10px;word-break:break-word;}
#bigMean.hide-cn{display:none;}
.rright{display:flex;flex-direction:column;min-height:0;}
.wlist{flex:1;overflow-y:auto;padding:8px 10px;}
.wi{display:flex;gap:8px;align-items:baseline;flex-wrap:wrap;padding:3px 9px;border-radius:7px;cursor:pointer;
border:1px solid transparent;color:var(--ink);font-size:.82em;line-height:1.5;}
.wi:hover{background:var(--soft);}
.wi .w{font-weight:800;color:var(--blue);overflow-wrap:break-word;min-width:0;}
.wi .c{opacity:.85;overflow:hidden;text-overflow:ellipsis;white-space:nowrap;min-width:0;}
.wi.on{background:var(--gold);border-color:var(--gold);}
.wlist.hide-cn .wi .c{display:none;}
.wi.on .w,.wi.on .c{color:#221900;opacity:1;}
.rfoot{flex:none;display:flex;gap:8px;align-items:center;justify-content:center;flex-wrap:wrap;
padding:8px 10px;background:var(--soft);border-top:2px solid var(--line);}
.rpgi{font-weight:700;color:var(--blue);font-size:.84em;}
.rgap{flex:none;display:flex;gap:12px;align-items:center;justify-content:center;flex-wrap:wrap;
padding:8px 12px;background:var(--soft);border-top:2px solid var(--line);font-size:.88em;}
.rgap input[type=range]{width:min(300px,42vw);accent-color:var(--blue);}
.rgap b{color:var(--gold);font-size:1.1em;}
/* 默写页 */
#dict{position:fixed;left:0;right:0;top:var(--topH,58px);bottom:0;z-index:24;display:none;
flex-direction:column;background:var(--bg);}
body.toc-open #dict{left:232px;}
#dict.on{display:flex;}
.dbar,.dgapp,.dfoot{flex:none;display:flex;gap:8px;align-items:center;flex-wrap:wrap;
background:var(--soft);padding:8px 12px;}
.dbar{border-bottom:2px solid var(--line);}
.dgapp{border-bottom:2px solid var(--line);justify-content:center;font-size:.86em;padding-top:6px;}
.dgapp input[type=range]{width:min(320px,42vw);accent-color:var(--blue);}
.dgapp b{color:var(--gold);font-size:1.1em;}
.dfoot{border-top:2px solid var(--line);}
.dlbl{font-size:.8em;font-weight:800;color:var(--gray);letter-spacing:1px;}
.dseg{display:inline-flex;gap:4px;flex-wrap:wrap;align-items:center;}
.dseg button{font-size:.82em;padding:5px 11px;background:transparent;color:var(--ink);
border:1.5px solid var(--btnline);}
.dseg button.on{background:var(--gold);color:#221900;border-color:var(--gold);}
.dseg input[type=number]{font-size:.82em;width:5.4em;padding:5px 7px;border-radius:8px;
border:1.5px solid var(--btnline);background:var(--card);color:var(--ink);}
.dvr{width:1px;height:22px;background:var(--line);margin:0 4px;}
.dbody{flex:1;overflow-y:auto;padding:12px 16px 40px;}
.ditem{display:flex;gap:8px;align-items:baseline;flex-wrap:wrap;background:var(--card);
border:1.5px solid var(--line);border-radius:12px;padding:9px 14px;margin:9px 0;
font-size:var(--fs);line-height:2.15;box-shadow:0 1px 6px rgba(0,0,0,.12);}
.ditem.okrow{border-color:var(--green);}
.ditem.norow{border-color:#e0553f;}
.dno{font-weight:800;color:var(--blue);flex:none;min-width:1.9em;}
.dparts{flex:1;min-width:0;}
.dpart{display:inline;white-space:nowrap;}
.dsep{color:var(--gray);margin:0 2px;}
.dlab{color:var(--green);font-size:.86em;margin-left:5px;}
.dblank{border:none;border-bottom:2px solid var(--gold);background:transparent;font:inherit;
font-weight:800;color:var(--ink);padding:0 4px;text-align:center;min-width:4.5em;}
.dblank:focus{outline:none;border-bottom-color:var(--blue);}
.dblank.ok{border-bottom-color:var(--green);color:var(--green);}
.dblank.no{border-bottom-color:#e0553f;color:#e0553f;}
.dblank.rev{border-bottom-style:dotted;color:var(--gold);}
.dmk{font-weight:900;margin-left:3px;}
.dmk.ok{color:var(--green);} .dmk.no{color:#e0553f;}
.dfix{color:#e0553f;font-weight:800;font-size:.86em;margin-left:4px;}
.dsnd{background:var(--b2);border:none;color:#fff;border-radius:8px;padding:2px 11px;
font-size:.9em;cursor:pointer;}
.dsnd.playing{outline:3px solid var(--gold);}
.k-L .dblank{min-width:8em;}
.dscore{font-weight:900;color:var(--gold);font-size:1.05em;}
.dinfo{font-size:.82em;color:var(--gray);}
.dpgrp{margin-left:auto;display:flex;gap:6px;align-items:center;flex-wrap:wrap;}
.dpgi{font-weight:800;color:var(--blue);font-size:.84em;}
/* 首页 */
#home{position:fixed;inset:0;z-index:200;background-image:url('home_bg.jpg');background-size:cover;
background-position:center;background-repeat:no-repeat;display:flex;align-items:center;justify-content:center;text-align:center;color:#fff;}
#home::before{content:'';position:absolute;inset:0;background:rgba(13,48,37,.55);}
.home-card{position:relative;z-index:1;padding:52px 60px;border-radius:22px;background:rgba(0,0,0,.35);
box-shadow:0 8px 30px rgba(0,0,0,.35);backdrop-filter:blur(2px);}
.home-card h1{font-size:2.6em;margin:0 0 18px;letter-spacing:3px;text-shadow:0 2px 14px rgba(0,0,0,.5);}
.home-card .author{font-size:1.25em;margin-bottom:40px;opacity:.94;text-shadow:0 1px 4px rgba(0,0,0,.5);}
.home-card .sub{font-size:1.1em;margin:-8px 0 14px;opacity:.88;letter-spacing:1px;text-shadow:0 1px 4px rgba(0,0,0,.5);}
.home-card .enter{background:#d99a00;color:#3a2a00;font-size:1.25em;padding:14px 36px;border-radius:40px;
box-shadow:0 6px 20px rgba(0,0,0,.4);}
@keyframes point{0%,100%{transform:translateY(0);}50%{transform:translateY(8px);}}
.home-card .finger{font-size:2.4em;display:block;margin-bottom:10px;animation:point 1.2s infinite;}
@media(max-width:900px){
  #toc{width:80%;}
  #toc.closed{transform:translateX(-100%);}
  body.toc-open{padding-left:0;}
  body.toc-open #top{padding-left:14px;}
  body.toc-open #reader{left:0;}
  body.toc-open #dict{left:0;}
  .wrap{padding:10px 8px 80px;}
  /* 默写页：手机端工具条与页脚收紧 */
  .dbar,.dgapp,.dfoot{padding:6px 8px;gap:6px;}
  .dbar button,.dfoot button{font-size:.74em;padding:5px 9px;}
  .dseg button{font-size:.74em;padding:4px 8px;}
  .dbody{padding:8px 8px 30px;}
  .ditem{padding:7px 10px;line-height:2;margin:7px 0;}
  .dlab{font-size:.8em;margin-left:3px;}
  /* 手机端：一个空一行，「空 + 词性汉语」整体折行，避免长标签把页面撑出横向滚动 */
  .dparts{display:flex;flex-direction:column;gap:3px;}
  .dpart{display:flex;align-items:baseline;gap:5px;white-space:normal;}
  .dpart .dlab{flex:1;min-width:0;}
  .dsep{display:none;}
  .dpgrp{margin-left:0;width:100%;justify-content:center;}
  .rgrid{grid-template-columns:1fr;grid-template-rows:minmax(0,7fr) minmax(0,3fr);}
  #bigWord{font-size:calc(44px * var(--rk));}
  #bigIpa{font-size:calc(26px * var(--rk));margin-top:6px;}
  #bigMean{font-size:calc(22px * var(--rk));margin-top:5px;}
  #bigWord .syl-no{font-size:.26em;}
  .rleft{border-right:none;border-bottom:2px solid var(--line);padding:8px 10px;}
  /* 手机：下方列表压到 3 成高度，工具条一并收紧 */
  .rbar{padding:6px 8px;gap:6px;}
  .rbar button{font-size:.78em;padding:6px 11px;}
  .rfoot{padding:5px 6px;gap:6px;}
  .rfoot button{font-size:.78em;padding:6px 10px;}
  .rgap{padding:5px 8px;gap:8px;font-size:.78em;}
  .wlist{padding:4px 6px;}
  .wi{padding:2px 8px;}
}
'''

SCRIPT = r'''
const UNITS = DATA_UNITS;
const ENTRIES = DATA_ENTRIES;
const WL = DATA_WORDLIST;
const PH = DATA_PHRASES;          // 课文短语（默写·汉翻英专用，逐单元取自教材词汇表）
const PER = 5;
const RPER = 20;
const FAVKEY = 'vocab_fav_v3';
const THEMEKEY = 'vocab_theme_v1';
const GAPKEY = 'vocab_gap_v1';
const REPKEY = 'vocab_repeats_v1';
const CNKEY  = 'vocab_showcn_v1';
const SYLKEY = 'vocab_sylcolor_v1';
let favSet = new Set(JSON.parse(localStorage.getItem(FAVKEY) || '[]'));
let state = { unit: null, page: 0, favMode: false, fs: 20, rate: 1, playing: false, paused: false, view: 'mode' };
let R = { page: 0, i: 0, playing: false, paused: false, auto: false, gap: 3, rate: 1, timer: null, audio: null, tk: 0,
          repeats: 2, rep: 0, key: -1, cn: true, syl: true };
const RATES = [1, 1.25, 1.5, 0.75];
let curAudio = null;
let playToken = 0;
const $ = s => document.querySelector(s);

function saveFav(){ localStorage.setItem(FAVKEY, JSON.stringify([...favSet])); }
function keyOf(e){ return e.u + '|' + e.no + '|' + e.word; }
function getFiltered(){
  let arr = ENTRIES;
  if(state.favMode){ arr = arr.filter(e => favSet.has(keyOf(e))); }
  else if(state.unit !== null){ arr = arr.filter(e => e.u === state.unit); }
  return arr;
}
function totalPages(arr){ return Math.max(1, Math.ceil(arr.length / PER)); }

/* ---------- 主题 ---------- */
const THEMES = [['hei','黑色'],['bai','白色'],['lan','浅蓝色'],['lv','绿色'],['fen','粉色']];
const SWATCH = { hei:'#111', bai:'#fff', lan:'#7fc4ec', lv:'#4cc38a', fen:'#f4a6c0' };
function setTheme(t){
  document.documentElement.setAttribute('data-theme', t);
  localStorage.setItem(THEMEKEY, t);
  /* 音节配色随主题变，正在看领读页就重绘大字 */
  const rd = $('#reader');
  if(rd && rd.classList.contains('on')) showBig();
}
function buildThemeMenu(){
  const m = $('#themeMenu');
  m.innerHTML = THEMES.map(([k,n]) =>
    `<button onclick="setTheme('${k}');toggleThemeMenu(false)"><span class="sw" style="background:${SWATCH[k]}"></span>${n}</button>`).join('');
}
function toggleThemeMenu(force){
  const m = $('#themeMenu');
  const show = (force === undefined) ? !m.classList.contains('show') : force;
  m.classList.toggle('show', !!show);
}

/* ---------- 「选择模式」下拉 ---------- */
const MODES = [['read', '🔊 单词领读', '大字显示 · 男女音连读 · 自动翻页'],
               ['full', '📖 单词全解', '词形变化 · 短语 · 例句填空'],
               ['dict', '✍️ 单词默写', '听写 · 汉翻英 · 批改得分'],
               ['mode', '⇄ 模式选择页', '回到各模式的选择界面']];
function toggleModeMenu(force){
  const m = $('#modeMenu');
  const show = (force === undefined) ? !m.classList.contains('show') : force;
  if(show){
    m.innerHTML = MODES.map(([k, t, s]) =>
      `<button class="${state.view===k?'on':''}" onclick="pickMode('${k}')">`+
      `<b>${t}</b><small>${s}</small></button>`).join('');
    toggleThemeMenu(false);
  }
  m.classList.toggle('show', !!show);
}
function pickMode(k){
  toggleModeMenu(false);
  if(state.view !== k) setView(k);
}

/* ---------- 视图 ---------- */
function setView(v){
  state.view = v;
  const isMode = v === 'mode', isRead = v === 'read', isFull = v === 'full', isDict = v === 'dict';
  $('#modeBox').style.display = isMode ? 'block' : 'none';
  $('#pg').style.display = isFull ? 'flex' : 'none';
  $('#wrap').style.display = isFull ? 'block' : 'none';
  $('#reader').classList.toggle('on', isRead);
  $('#dict').classList.toggle('on', isDict);
  $('#fullBtns').style.display = isFull ? 'flex' : 'none';
  $('#modeBtn').style.display = 'inline-block';   // 「选择模式」下拉任何页面都可用
  if(v !== 'read'){ rStop(true); }
  if(v !== 'dict'){ dStop(); }
  if(isRead){ enterReader(); }
  if(isFull){ render(); }
  if(isDict){ enterDict(); }
  buildToc();
  syncTopH();
}
function syncTopH(){
  const t = $('#top');
  document.documentElement.style.setProperty('--topH', t.offsetHeight + 'px');
}

/* ---------- 顶部 / 目录 ---------- */
function buildTop(){
  const sel = $('#unitSel');
  sel.innerHTML = '<option value="-1">全部单元</option>' +
    UNITS.map((u,i)=>`<option value="${i}">${u}</option>`).join('');
  sel.value = state.unit === null ? '-1' : String(state.unit);
  syncTopH();
}
function buildToc(){
  $('#tocUnits').innerHTML = `<button class="${state.unit===null?'on':''}" onclick="setUnit('-1')">全部单元</button>`+
    UNITS.map((u,i)=>
    `<button class="${state.unit===i?'on':''}" onclick="setUnit('${i}')">${esc(u)}</button>`).join('');
}

/* ---------- 单词全解 ---------- */
function render(){
  stopPlaySafe();
  const arr = getFiltered();
  const tp = totalPages(arr);
  if(state.page >= tp) state.page = tp - 1;
  if(state.page < 0) state.page = 0;
  const pageArr = arr.slice(state.page*PER, state.page*PER + PER);
  const wrap = $('#wrap');
  if(pageArr.length === 0){
    wrap.innerHTML = '<div id="empty">暂无词条。' + (state.favMode ? '去词条卡片上点 ☆ 收藏一些吧。' : '') + '</div>';
  } else {
    wrap.innerHTML = pageArr.map(renderCard).join('');
  }
  $('#pg').innerHTML =
    `<button class="b2" onclick="goPage(-1)" ${state.page<=0?'disabled':''}>← 上一页</button>`+
    `<span class="pgi">第 ${state.page+1} / ${tp} 页　共 ${arr.length} 个词条</span>`+
    `<button class="b2" onclick="goPage(1)" ${state.page>=tp-1?'disabled':''}>下一页 →</button>`;
  updateFavBtn(); buildToc(); highlightPlaying();
}
function renderCard(e){
  const fav = favSet.has(keyOf(e));
  const head = `<div class="chead"><span class="wn">[${e.no}] ${esc(e.word)}</span>`+
    (e.ipa?` <span class="ipa">/${esc(e.ipa)}/</span>`:'')+
    (e.hzh?` <span class="hzh">${esc(e.hzh)}</span>`:'')+
    `<button class="fav ${fav?'':'no'}" onclick="toggleFavById(${e.id},this)" title="重点收藏">${fav?'★':'☆'}</button></div>`;
  const wfBlock = (e.wf && e.wf.length)
    ? `<div class="sec"><div class="sech wf">词形变化</div><div class="wf-row">`+
      e.wf.map(c=>`<span class="wf-chip">${esc(c.pos)} <b>${esc(c.lab)}</b>`+
        (c.ipa?` <i>/${esc(c.ipa)}/</i>`:'')+(c.zh?` <span class="zh">${esc(c.zh)}</span>`:'')+`</span>`).join('')+
      `</div></div>`
    : '';
  const phBlock = (e.phs && e.phs.length)
    ? `<div class="sec"><div class="sech">短语</div>`+
      e.phs.map(p=>`<div class="ph"><span class="tag">${esc(p.ph)}</span>　${esc(p.cn)}</div>`).join('')+`</div>`
    : '';
  const sentBlock = (e.sents && e.sents.length)
    ? `<div class="sec"><div class="sech">填空</div>`+
      e.sents.map((s,idx)=>renderSent(s, idx+1)).join('')+`</div>`
    : '';
  return `<div class="card" id="card_${e.no}">`+ head + wfBlock + phBlock + sentBlock + `</div>`;
}
function renderSent(s, n){
  const g = s.g || '记叙文';
  const sentHTML = buildSentence(s);
  return `<div class="sent" data-idx="${s.idx}">`+
    `<button class="snd" title="朗读" onclick="playOne(this)">🔊</button>`+
    `<div class="body"><div class="en"><span class="num">${n}.</span> ${sentHTML}</div>`+
    `<div class="trans">译文：${esc(s.zh)}</div>`+
    `<div class="meta"><span class="gb g-${g}">${g}</span>`+
    `<button class="ansbtn" onclick="revealAns(this)">答案</button></div></div>`+
  `</div>`;
}
function buildSentence(s){
  if(!s.b){ return esc(s.en); }
  const [s0,e0] = s.b;
  const before = esc(s.en.slice(0,s0));
  const after = esc(s.en.slice(e0));
  const w = (s.ans.length*0.62 + 1).toFixed(1);
  return before + `<input class="blank" type="text" style="width:${w}em" data-ans="${escAttr(s.ans)}" placeholder="">` + after;
}
function revealAns(btn){
  const sent = btn.closest('.sent');
  const inp = sent ? sent.querySelector('.blank') : null;
  if(!inp) return;
  if(btn.dataset.shown === '1'){
    inp.value = ''; inp.classList.remove('filled');
    btn.dataset.shown = '0'; btn.textContent = '答案'; btn.classList.remove('cleared');
  } else {
    inp.value = inp.getAttribute('data-ans') || ''; inp.classList.add('filled');
    btn.dataset.shown = '1'; btn.textContent = '清除'; btn.classList.add('cleared');
  }
}
function toggleFavById(id,btn){
  const e = ENTRIES[id]; const k = keyOf(e);
  if(favSet.has(k)){ favSet.delete(k); btn.classList.add('no'); btn.textContent='☆'; }
  else { favSet.add(k); btn.classList.remove('no'); btn.textContent='★'; }
  saveFav(); toast(favSet.has(k)?'已收藏 ★':'已取消收藏');
  if(state.favMode) render();
}
function updateFavBtn(){
  const b = $('#favBtn'); if(!b) return;
  b.textContent = state.favMode ? '★ 我的收藏' : '☆ 我的收藏';
  b.classList.toggle('on', state.favMode);
}
function toggleFavMode(){ state.favMode = !state.favMode; state.page = 0; render(); }
function goPage(d){ state.page += d; render(); }
function setUnit(v){
  state.unit = (v==='-1')?null:parseInt(v);
  state.page = 0;
  if(state.view === 'read'){
    if(state.unit === null) state.unit = 0;
    R.page = 0; R.i = 0; rStop(true); renderReader();
    $('#unitSel').value = String(state.unit);
  } else if(state.view === 'dict'){
    newSet(D.mode || 'c2e');          // 换单元 → 重新抽题
  } else {
    render();
  }
  buildToc();
}
function toggleToc(){
  const open = document.body.classList.toggle('toc-open');
  $('#toc').classList.toggle('closed', !open);
  $('#tocTab').style.display = open ? 'none' : 'block';
  syncTopH();
}
function setFs(d){
  state.fs = Math.max(14, Math.min(45, state.fs + d));
  document.documentElement.style.setProperty('--fs', state.fs + 'px');
  document.documentElement.style.setProperty('--rk', (state.fs/20).toFixed(3));
  $('#fsLab').textContent = state.fs + 'px';
}

/* ---------- 单词领读 ---------- */
function wlOf(ui){ return WL[ui] || []; }
function rPages(){ return Math.max(1, Math.ceil(wlOf(state.unit).length / RPER)); }
function enterReader(){
  if(state.unit === null){ state.unit = 0; $('#unitSel').value = '0'; buildToc(); }
  R.page = 0; R.i = 0; R.rep = 0; R.key = -1; R.auto = false;
  R.gap = parseFloat(localStorage.getItem(GAPKEY) || '3');
  R.repeats = parseInt(localStorage.getItem(REPKEY) || '2', 10) || 2;
  R.cn  = localStorage.getItem(CNKEY)  !== '0';
  R.syl = localStorage.getItem(SYLKEY) !== '0';
  syncReaderCtl();
  $('#rAuto').classList.remove('on');
  rStop(true); renderReader();
}
function syncReaderCtl(){
  const g = $('#gapIn'), rp = $('#repIn'), cn = $('#cbCn'), sy = $('#cbSyl');
  if(g)  g.value = R.gap;
  if(rp) rp.value = R.repeats;
  if(cn) cn.checked = R.cn;
  if(sy) sy.checked = R.syl;
}
function renderReader(){
  const arr = wlOf(state.unit);
  const tp = rPages();
  if(R.page >= tp) R.page = tp - 1;
  if(R.page < 0) R.page = 0;
  const pageArr = arr.slice(R.page*RPER, R.page*RPER + RPER);
  if(R.i >= pageArr.length) R.i = 0;
  if(R.i < 0) R.i = 0;
  $('#wList').innerHTML = pageArr.map((it, k) =>
    `<div class="wi${k===R.i?' on':''}" data-k="${k}" onclick="rPick(${k})">`+
      `<span class="w">${esc(it.w)}</span><span class="c">${esc(it.cn || it.b)}</span></div>`).join('')
    || '<div id="empty">该单元暂无词汇表数据。</div>';
  $('#rPageInfo').textContent = `第 ${R.page+1} / ${tp} 页　共 ${arr.length} 词`;
  $('#rPrev').disabled = R.page <= 0;
  $('#rNext').disabled = R.page >= tp-1;
  showBig();
  const on = document.querySelector('.wi.on');
  if(on) on.scrollIntoView({block:'nearest'});
}
/* 音节配色：读当前主题的 --sy1..--sy8（深色主题亮色 / 浅色主题深色） */
const SYLVARS = ['--sy1','--sy2','--sy3','--sy4','--sy5','--sy6','--sy7','--sy8'];
function sylColors(){
  const cs = getComputedStyle(document.documentElement);
  return SYLVARS.map(v => (cs.getPropertyValue(v) || '').trim() || '#5cc8ff');
}
function tint(c, a){
  const m = String(c).trim();
  if(/^#[0-9a-fA-F]{6}$/.test(m)){
    const n = parseInt(m.slice(1), 16);
    return `rgba(${(n>>16)&255},${(n>>8)&255},${n&255},${a})`;
  }
  return m;
}
/* 圆圈里的数字：亮色底用深字，深色底用白字 */
function inkOn(c){
  const m = String(c).trim();
  if(!/^#[0-9a-fA-F]{6}$/.test(m)) return '#fff';
  const n = parseInt(m.slice(1), 16);
  const L = (0.299*((n>>16)&255) + 0.587*((n>>8)&255) + 0.114*(n&255)) / 255;
  return L > 0.62 ? '#10202b' : '#fff';
}
/* 大字区：单词按音节切块上色 + 右上角带圈序号；短语整体显示，不切分不编号 */
function showBig(){
  const pageArr = wlOf(state.unit).slice(R.page*RPER, R.page*RPER + RPER);
  const it = pageArr[R.i];
  const bw = $('#bigWord'), bi = $('#bigIpa'), bm = $('#bigMean');
  if(!it){ bw.textContent = '—'; bi.textContent = ''; bm.textContent = ''; bm.classList.add('hide-cn'); return; }
  const parts = it.sy;
  const phrase = /\s/.test(it.w) || !it.ipa;          // 短语：不划分音节
  if(!parts || parts.length < 2 || !R.syl || phrase){
    bw.textContent = it.w;
  } else {
    const cols = sylColors();
    let html = '', no = 0;
    parts.forEach((p, i) => {
      if(!/[A-Za-z]/.test(p)){ html += `<span class="sylsep">${esc(p)}</span>`; return; }
      const c = cols[no % cols.length];
      no++;
      html += `<span class="syl" style="color:${c};background:${tint(c,.12)};border-bottom-color:${tint(c,.55)}">`+
              `<span class="syl-no" aria-hidden="true" style="background:${c};color:${inkOn(c)}">${no}</span>${esc(p)}</span>`;
      if(i < parts.length - 1) html += '<span class="sylsep" aria-hidden="true">·</span>';
    });
    bw.innerHTML = html;
  }
  bw.setAttribute('aria-label', it.w);
  bi.textContent = it.ipa ? '/' + it.ipa + '/' : '';
  bm.textContent = it.b;
  bm.classList.toggle('hide-cn', !R.cn);
  /* 关掉「显示中文」时右栏词表也只留单词，便于认读自测 */
  const wlBox = $('#wList');
  if(wlBox) wlBox.classList.toggle('hide-cn', !R.cn);
}
function rPick(k){
  R.i = k; renderReader();
  if(R.playing && !R.paused){ rStop(false, true); rStart(); }
}
function rStart(){
  if(R.playing && R.paused){ rResume(); return; }
  rStop(true, true);
  R.playing = true; R.paused = false; R.tk++;
  $('#rStart').textContent = '▶ 领读中';
  $('#rPause').disabled = false; $('#rPause').textContent = '⏸ 暂停';
  $('#rStop').disabled = false;
  rPlay();
}
function rPlay(){
  if(!R.playing) return;
  const npage = rPages();
  const arr = wlOf(state.unit);
  let pageArr = arr.slice(R.page*RPER, R.page*RPER + RPER);
  if(R.i >= pageArr.length){
    if(R.auto && R.page < npage - 1){
      R.page++; R.i = 0;
      pageArr = arr.slice(R.page*RPER, R.page*RPER + RPER);   // 翻页后必须重算本页
    } else {
      rStop(false); toast(R.auto ? '已读完本单元全部单词' : '本页读完，可点「下一页」');
      return;
    }
  }
  renderReader();
  const it = pageArr[R.i];
  if(!it){ rStop(false); return; }
  /* 换到新词就重置「已读遍数」 */
  const wkey = R.page * 1000 + R.i;
  if(wkey !== R.key){ R.key = wkey; R.rep = 0; }
  const total = Math.max(1, R.repeats | 0);
  $('#rStat').textContent = `第 ${R.page*RPER + R.i + 1} / ${arr.length} 个` +
    (total > 1 ? `　第 ${Math.min(R.rep + 1, total)} / ${total} 遍` : '');
  const tk = R.tk;
  const a = new Audio(it.f);
  R.audio = a;
  a.playbackRate = R.rate;
  const next = () => {
    /* 同一词读够遍数才前进；否则原地再读一遍 */
    if(R.rep + 1 < total){ R.rep++; rPlay(); }
    else { R.rep = 0; R.i++; rPlay(); }
  };
  a.onended = () => {
    if(tk !== R.tk || !R.playing) return;
    R.audio = null;
    R.timer = setTimeout(() => { if(tk === R.tk && R.playing && !R.paused) next(); }, R.gap*1000);
  };
  a.onerror = () => {
    if(tk !== R.tk || !R.playing) return;
    R.audio = null;
    R.timer = setTimeout(() => { if(tk === R.tk && R.playing && !R.paused){ R.rep = 0; R.i++; rPlay(); } }, 400);
  };
  const pr = a.play();
  if(pr && pr.catch) pr.catch(()=>{});
}
function rResume(){
  R.paused = false;
  $('#rPause').textContent = '⏸ 暂停';
  if(R.audio){ R.audio.play(); }
  else { rPlay(); }
}
function rPause(){
  if(!R.playing) return;
  if(R.paused){ rResume(); return; }
  R.paused = true;
  $('#rPause').textContent = '▶ 继续';
  if(R.timer){ clearTimeout(R.timer); R.timer = null; }
  if(R.audio) R.audio.pause();
}
function rStop(quiet, keepPlaying){
  if(R.timer){ clearTimeout(R.timer); R.timer = null; }
  if(R.audio){ try{ R.audio.pause(); }catch(e){} R.audio = null; }
  R.tk++;
  if(!keepPlaying){
    R.playing = false; R.paused = false;
    const s = $('#rStart'); if(s){ s.textContent = '▶ 开始'; }
    const p = $('#rPause'); if(p){ p.disabled = true; p.textContent = '⏸ 暂停'; }
    const t = $('#rStop'); if(t){ t.disabled = true; }
    const st = $('#rStat'); if(st){ st.textContent = ''; }
  }
}
function rNextPage(){
  const tp = rPages();
  if(R.page >= tp - 1){ toast('已是最后一页'); return; }
  R.page++; R.i = 0; renderReader();
  if(R.playing && !R.paused){ rStop(false, true); rStart(); }
}
function rPrevPage(){
  if(R.page <= 0){ toast('已是第一页'); return; }
  R.page--; R.i = 0; renderReader();
  if(R.playing && !R.paused){ rStop(false, true); rStart(); }
}
function rToggleAuto(){
  R.auto = !R.auto;
  $('#rAuto').classList.toggle('on', R.auto);
  $('#rAuto').textContent = R.auto ? '自动连读 ✔' : '自动连读';
  toast(R.auto ? '已开启自动连读：读完自动翻页' : '已关闭自动连读');
}
function rCycleRate(){
  let i = RATES.indexOf(R.rate); i = (i+1)%RATES.length;
  R.rate = RATES[i];
  if(R.audio) R.audio.playbackRate = R.rate;
  $('#rRate').textContent = '倍速 ' + R.rate + '×';
  toast('语速 ' + R.rate + '×');
}
/* 领读页手动输入：遍数 / 间隔 / 显示中文 / 彩色音节 */
function setRepeats(v){
  let n = parseInt(v, 10);
  if(isNaN(n)) n = 1;
  R.repeats = Math.max(1, Math.min(9, n));
  const el = $('#repIn'); if(el) el.value = R.repeats;
  localStorage.setItem(REPKEY, String(R.repeats));
  if(R.playing) showStat();
}
function setGap(v){
  let n = parseFloat(v);
  if(isNaN(n)) n = 0;
  R.gap = Math.max(0, Math.min(60, n));
  const el = $('#gapIn'); if(el) el.value = R.gap;
  localStorage.setItem(GAPKEY, String(R.gap));
}
function setShowCn(on){
  R.cn = !!on;
  localStorage.setItem(CNKEY, R.cn ? '1' : '0');
  const el = $('#cbCn'); if(el) el.checked = R.cn;
  showBig();
}
function setSylColor(on){
  R.syl = !!on;
  localStorage.setItem(SYLKEY, R.syl ? '1' : '0');
  const el = $('#cbSyl'); if(el) el.checked = R.syl;
  showBig();
}
function showStat(){
  const arr = wlOf(state.unit);
  const total = Math.max(1, R.repeats | 0);
  $('#rStat').textContent = `第 ${R.page*RPER + R.i + 1} / ${arr.length} 个` +
    (total > 1 ? `　第 ${Math.min(R.rep + 1, total)} / ${total} 遍` : '');
}

/* ---------- 全解页音频 ---------- */
/* SENT_AUDIO：例句朗读音频是否随包提供。
   文件夹版 = true（audio/ 目录随包）；单文件版由 inline_audio.py 改为 false。 */
let SENT_AUDIO = true;
function stopCur(){ if(curAudio){ try{curAudio.pause();}catch(e){} curAudio=null; } }
function playFile(idx, el, onend){
  stopCur();
  if(!SENT_AUDIO){ toast('此版本不含例句朗读音频，请用「单词领读」文件夹版'); stopPlaySafe(); return null; }
  const a = new Audio('audio/' + idx + '.mp3');
  a.playbackRate = state.rate;
  curAudio = a;
  if(el) a._el = el;
  a.onended = ()=>{ curAudio=null; if(onend) onend(); };
  a.onerror = ()=>{ curAudio=null; if(onend) onend(); };
  const pr = a.play();
  if(pr && pr.catch) pr.catch(()=>{ if(onend) onend(); });
  return a;
}
function clearPlaying(){ document.querySelectorAll('.sent.playing').forEach(s=>s.classList.remove('playing')); }
function highlightPlaying(){ clearPlaying(); if(!state.playing) return; const cur = queue[qidx]; if(cur && cur.el) cur.el.classList.add('playing'); }
let queue = []; let qidx = 0;
function playFromStart(){
  stopPlaySafe(); playToken++;
  const sents = Array.from(document.querySelectorAll('.sent'));
  queue = sents.map(s=>({idx: parseInt(s.getAttribute('data-idx')), el: s}));
  qidx = 0; state.playing = true; state.paused = false;
  $('#playBtn').textContent = '■ 停止';
  $('#pauseBtn').disabled = false; $('#pauseBtn').textContent='⏸ 暂停';
  nextSent();
}
function nextSent(){
  if(!state.playing) return;
  if(qidx >= queue.length){ stopPlay(); toast('本页朗读完毕'); return; }
  highlightPlaying();
  const cur = queue[qidx]; const tk = playToken;
  playFile(cur.idx, cur.el, ()=>{ if(tk!==playToken) return; qidx++; nextSent(); });
}
function playOne(btn){
  stopPlaySafe();
  const sent = btn.closest('.sent');
  const idx = parseInt(sent.getAttribute('data-idx'));
  clearPlaying(); sent.classList.add('playing');
  const tk = playToken;
  playFile(idx, sent, ()=>{ if(tk===playToken) sent.classList.remove('playing'); });
}
function togglePause(){
  if(!state.playing) return;
  if(!state.paused){ if(curAudio) curAudio.pause(); state.paused = true; $('#pauseBtn').textContent='▶ 继续'; }
  else { if(curAudio) curAudio.play(); state.paused = false; $('#pauseBtn').textContent='⏸ 暂停'; }
}
function stopPlay(){ stopCur(); playToken++; state.playing=false; state.paused=false;
  $('#playBtn').textContent='▶ 自动播放'; $('#pauseBtn').disabled=true; $('#pauseBtn').textContent='⏸ 暂停'; clearPlaying(); }
function stopPlaySafe(){ stopCur(); playToken++; state.playing=false; state.paused=false;
  const pb=$('#playBtn'); if(pb){ pb.textContent='▶ 自动播放'; } const pz=$('#pauseBtn'); if(pz){ pz.disabled=true; pz.textContent='⏸ 暂停'; }
  clearPlaying(); }
function cycleRate(){
  let i = RATES.indexOf(state.rate); i = (i+1)%RATES.length;
  state.rate = RATES[i];
  if(curAudio) curAudio.playbackRate = state.rate;
  $('#rateBtn').textContent = '倍速 '+state.rate+'×';
  toast('语速 '+state.rate+'×');
}
function enterStudy(){
  document.getElementById('home').style.display='none';
  // 手机上左侧目录默认收起，否则 80% 宽的面板会把中间内容挡住
  if(window.innerWidth <= 900 && document.body.classList.contains('toc-open')) toggleToc();
  setView('mode');
}
function toast(msg){
  const t=$('#toast'); t.textContent=msg; t.classList.add('show');
  clearTimeout(toast._t); toast._t=setTimeout(()=>t.classList.remove('show'),1600);
}
function esc(s){ return (s||'').replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;'); }
function escAttr(s){ return (s||'').replace(/&/g,'&amp;').replace(/"/g,'&quot;').replace(/</g,'&lt;'); }

/* ---------- 单词默写 ---------- */
/* 两种题型：
     听写（mode='listen'）——从词汇表随机抽词，只放一个 🔊，听音写词；单词之间默认 10 秒（可调）。
     汉翻英（mode='c2e'）——按「词形变化词条 → 短语 → 动词 → 名词 → 形容词」的顺序成组抽取，
                            每个「词性+汉语」占一个空，直接照用户给的格式 `___ n. 汉语；___ adj. 汉语` 排版。
   批改/得分：只有点了按钮才判分（不点不起作用）。 */
const DNAME = 'vocab_dict_n', DPERK = 'vocab_dict_per', DGAPK = 'vocab_dictgap';
const POSSEG = /^(vt|vi|adj|adv|prep|pron|conj|num|int|art|n|v|aux)\./;
const D = { mode:null, n:10, per:5, gap:10, items:[], ans:[], mark:[], page:0,
            graded:false, showAll:false, playing:false, paused:false,
            timer:null, audio:null, tk:0, cur:-1, pools:null, lpool:null };

/* 把 'n. 潜力；潜质；adj. 潜在的' → [{p:'n.',z:'潜力，潜质'},{p:'adj.',z:'潜在的'}] */
function posSegs(h){
  const out = [];
  String(h||'').split(/[；;]/).forEach(seg=>{
    seg = seg.trim(); if(!seg) return;
    const m = seg.match(POSSEG);
    if(m){ out.push({p:m[1]+'.', z:seg.slice(m[0].length).trim()}); }
    else if(out.length){ const L = out[out.length-1]; L.z = L.z ? L.z + '，' + seg : seg; }
    else { out.push({p:'', z:seg}); }
  });
  return out.filter(x=>x.z);
}
/* 同一个拼写占一个空，多个词性用「／」并进同一标签——
   否则 equal（n./v./adj.）会出现三个答案都是 equal 的空，等于自我泄题。 */
function mergeParts(parts){
  const out = [], idx = {};
  parts.forEach(pt=>{
    const k = String(pt.a || '').toLowerCase();
    const lab = (pt.p ? pt.p + ' ' : '') + (pt.z || '');
    if(k && idx[k] !== undefined){
      if(lab) out[idx[k]].z += (out[idx[k]].z ? '／' : '') + lab;
    } else {
      if(k) idx[k] = out.length;
      out.push({p:'', z:lab, a:pt.a});
    }
  });
  return out;
}
function phKey(u, w){ return u + '|' + String(w || '').toLowerCase().replace(/[’‘]/g, "'"); }
function buildPools(){
  if(D.pools) return D.pools;
  const P = {wf:[], ph:[], v:[], n:[], adj:[], other:[]};
  /* 课文短语（教材词汇表原文）占短语池；同时在例句集里出现的那 41 条，
     不再作为「普通词条」重复出题——否则一页里会出现「汉语不同、答案相同」的两题。 */
  const isPhrase = new Set(PH.map(p=>phKey(p.u, p.w)));
  ENTRIES.forEach(e=>{
    if(isPhrase.has(phKey(e.u, e.word))) return;
    const segs = posSegs(e.hzh);
    if(e.wf && e.wf.length){
      let parts = segs.map(s=>({p:s.p, z:s.z, a:e.word}));
      e.wf.forEach(c=>{
        const zz = posSegs((c.pos || '') + ' ' + (c.zh || ''));
        (zz.length ? zz : [{p:c.pos || '', z:c.zh || ''}])
          .forEach(x=>parts.push({p:x.p, z:x.z, a:c.lab}));   // 派生词标签里嵌的词性也拆开
      });
      parts = mergeParts(parts);
      if(parts.length) P.wf.push({u:e.u, kind:'A', word:e.word, parts});
    } else if(!/^[A-Z]/.test(e.word)){          // 专有名词（Sichuan pepper / Roman…）不算
      const parts = mergeParts(segs.map(s=>({p:s.p, z:s.z, a:e.word})));
      if(parts.length){
        const it = {u:e.u, kind:'C', word:e.word, parts};
        const ps = segs.map(s=>s.p);
        if(ps.includes('v.')||ps.includes('vt.')||ps.includes('vi.')) P.v.push(it);
        else if(ps.includes('n.')) P.n.push(it);
        else if(ps.includes('adj.')) P.adj.push(it);
        else P.other.push(it);
      }
    }
  });
  PH.forEach(p=>P.ph.push({u:p.u, kind:'B', word:p.w,
    parts:[{p:'', z:p.cn, a:p.w, acc:p.acc || ''}]}));   // acc = 批改可接受的写法
  return D.pools = P;
}
function listenPool(){
  if(D.lpool) return D.lpool;
  const out = [];
  WL.forEach((items,ui)=>(items||[]).forEach(it=>out.push(
    {u:ui, kind:'L', w:it.w, ipa:it.ipa||'', b:it.b||'', cn:it.cn||'', f:it.f,
     parts:[{p:'', z:'', a:it.w}]})));           // 与汉翻英统一：一个空 = 一个 parts
  return D.lpool = out;
}
function shuffle(a){
  const b = a.slice();
  for(let i=b.length-1;i>0;i--){ const j = Math.floor(Math.random()*(i+1)); const t=b[i]; b[i]=b[j]; b[j]=t; }
  return b;
}
function inUnit(x){ return state.unit === null || x.u === state.unit; }

/* 汉翻英抽题：五组按 词形变化 → 短语 → 动词 → 名词 → 形容词 轮转配额，输出按该顺序排列 */
function drawC2E(n){
  const P = buildPools();
  const groups = [P.wf, P.ph, P.v, P.n, P.adj, P.other]
    .map(g=>shuffle(g.filter(inUnit))).filter(g=>g.length);
  if(!groups.length) return [];
  const take = groups.map(()=>0);
  let left = n, moved = true;
  while(left > 0 && moved){
    moved = false;
    for(let i=0;i<groups.length && left>0;i++){
      if(take[i] < groups[i].length){ take[i]++; left--; moved = true; }
    }
  }
  const out = [];
  groups.forEach((g,i)=>{ for(let k=0;k<take[i];k++) out.push(g[k]); });
  return out;
}
function drawListen(n){
  let pool = listenPool().filter(inUnit);
  if(!pool.length) pool = listenPool();
  return shuffle(pool).slice(0, Math.min(n, pool.length));
}
function newSet(mode){
  D.mode = mode;
  D.items = (mode === 'listen') ? drawListen(D.n) : drawC2E(D.n);
  D.ans  = D.items.map(it=>it.parts.map(()=>''));
  D.mark = D.items.map(it=>it.parts.map(()=>''));
  D.page = 0; D.graded = false; D.showAll = false;
  $('#dShowAllBtn').textContent = '👁 答案全部显示';
  $('#dShowAllBtn').classList.remove('on');
  $('#dScoreOut').textContent = ''; $('#dDetail').textContent = '';
  $('#dGapBar').style.display = (mode === 'listen') ? 'flex' : 'none';
  $('#dListenBtn').classList.toggle('on', mode === 'listen');
  $('#dC2EBtn').classList.toggle('on', mode === 'c2e');
  renderDict();
  if(mode === 'listen' && D.items.length && !D.noAuto) dStart();
}
function enterDict(){
  D.n   = parseInt(localStorage.getItem(DNAME)  || '10')  || 10;
  D.per = parseInt(localStorage.getItem(DPERK)  || '5')   || 5;
  D.gap = parseFloat(localStorage.getItem(DGAPK) || '10') || 10;
  $('#dGapRange').value = D.gap; $('#dGapVal').textContent = D.gap;
  document.querySelectorAll('#dN button').forEach(b=>b.classList.toggle('on', +b.dataset.n === D.n));
  document.querySelectorAll('#dPer button').forEach(b=>b.classList.toggle('on', +b.dataset.p === D.per));
  $('#dPerFree').style.display = 'none'; $('#dPerFree').value = '';
  if(!D.items.length) newSet('c2e');
  else { $('#dGapBar').style.display = (D.mode === 'listen') ? 'flex' : 'none'; renderDict(); }
}
function dSetN(v){
  D.n = v; localStorage.setItem(DNAME, String(v));
  document.querySelectorAll('#dN button').forEach(b=>b.classList.toggle('on', +b.dataset.n === v));
  dStop(); newSet(D.mode || 'c2e');
}
function dSetPer(v){
  if(v === 0){                                   // 自由选择：输入条数
    $('#dPerFree').style.display = 'inline-block';
    document.querySelectorAll('#dPer button').forEach(b=>b.classList.toggle('on', +b.dataset.p === 0));
    const f = parseInt($('#dPerFree').value);
    if(f > 0){ D.per = f; localStorage.setItem(DPERK, String(f)); D.page = 0; renderDict(); }
    return;
  }
  $('#dPerFree').style.display = 'none';
  D.per = v; localStorage.setItem(DPERK, String(v));
  document.querySelectorAll('#dPer button').forEach(b=>b.classList.toggle('on', +b.dataset.p === v));
  D.page = 0; renderDict();
}
function dSetPerFree(v){
  const f = Math.max(1, Math.min(200, parseInt(v) || 1));
  D.per = f; localStorage.setItem(DPERK, String(f)); D.page = 0; renderDict();
}
function dSetGap(v){
  D.gap = parseFloat(v); $('#dGapVal').textContent = D.gap;
  localStorage.setItem(DGAPK, String(D.gap));
}
function dPages(){ return Math.max(1, Math.ceil(D.items.length / D.per)); }

function dRow(it, gi){
  const no = gi + 1;
  if(it.kind === 'L'){
    return `<div class="ditem k-L" data-i="${gi}"><span class="dno">${no}.</span>`+
      `<button class="dsnd" data-k="${gi}" onclick="dPlayOne(${gi})" title="再听一遍">🔊</button>`+
      `<input class="dblank" type="text" data-i="${gi}" data-p="0" autocomplete="off" spellcheck="false" style="width:9em">`+
      `<span class="dmk"></span><span class="dfix"></span></div>`;
  }
  const parts = it.parts.map((pt,k)=>{
    const w = Math.max(4.2, Math.min(9.5, pt.a.length*0.55 + 1.3)).toFixed(1);
    return `<span class="dpart"><input class="dblank" type="text" data-i="${gi}" data-p="${k}"`+
      ` style="width:${w}em" autocomplete="off" spellcheck="false">`+
      `<span class="dmk"></span><span class="dfix"></span>`+
      `<span class="dlab">${pt.p ? esc(pt.p)+' ' : ''}${esc(pt.z)}</span></span>`;
  }).join('<span class="dsep">；</span>');
  return `<div class="ditem k-${it.kind}" data-i="${gi}"><span class="dno">${no}.</span>`+
    `<span class="dparts">${parts}</span></div>`;
}
function renderDict(){
  const tp = dPages();
  if(D.page >= tp) D.page = tp - 1;
  if(D.page < 0) D.page = 0;
  const lo = D.page * D.per;
  const slice = D.items.slice(lo, lo + D.per);
  const list = $('#dList');
  list.innerHTML = slice.length
    ? slice.map((it,k)=>dRow(it, lo + k)).join('')
    : '<div id="empty">还没有题目。点上面的「🎧 听写」或「中 → 英 汉翻英」生成一组。</div>';
  $('#dPageInfo').textContent = `第 ${D.page+1} / ${tp} 页　共 ${D.items.length} 题`;
  $('#dPrev').disabled = D.page <= 0;
  $('#dNext').disabled = D.page >= tp-1;
  dSyncInputs();
  list.scrollTop = 0;
}
function dSyncInputs(){
  document.querySelectorAll('#dList .dblank').forEach(inp=>{
    const i = +inp.dataset.i, p = +inp.dataset.p;
    const it = D.items[i]; if(!it) return;
    inp.value = D.showAll ? (it.parts[p].a || '') : ((D.ans[i]||[])[p] || '');
    inp.readOnly = D.showAll;
    inp.classList.toggle('rev', D.showAll);
    const mk = D.graded ? ((D.mark[i]||[])[p] || '') : '';
    inp.classList.toggle('ok', mk === 'ok');
    inp.classList.toggle('no', mk === 'no');
    const mEl = inp.nextElementSibling, fEl = mEl && mEl.nextElementSibling;
    if(mEl){ mEl.textContent = mk === 'ok' ? '✓' : (mk === 'no' ? '✗' : ''); mEl.className = 'dmk ' + mk; }
    if(fEl) fEl.textContent = (mk === 'no') ? ('→ ' + it.parts[p].a) : '';
  });
  document.querySelectorAll('#dList .ditem').forEach(row=>{
    const i = +row.dataset.i, it = D.items[i]; if(!it) return;
    const ms = D.graded ? (D.mark[i]||[]) : [];
    const anyNo = ms.includes('no'), allOk = ms.length && ms.every(x=>x === 'ok');
    row.classList.toggle('norow', anyNo);
    row.classList.toggle('okrow', !anyNo && allOk);
  });
}
function normAns(s){
  return String(s||'').toLowerCase()
    .replace(/[’‘`´]/g, "'")
    .replace(/[（）]/g, m=>m === '（' ? '(' : ')')      // 全角括号与半角同判
    .replace(/[‐‑‒–—−]/g, '-')
    .replace(/\s+/g, ' ')
    .replace(/\s*([,.;:!?()])\s*/g, '$1')
    .trim();
}
function ansList(a){ return String(a||'').split('/').map(x=>normAns(x)).filter(Boolean); }
function dCalc(){
  let right = 0, wrong = 0, blank = 0, total = 0;
  D.items.forEach((it,i)=>{
    D.mark[i] = it.parts.map((pt,k)=>{
      total++;
      const v = normAns((D.ans[i]||[])[k] || '');
      if(!v){ blank++; return ''; }
      if(ansList(pt.acc || pt.a).includes(v)){ right++; return 'ok'; }
      wrong++; return 'no';
    });
  });
  return {right, wrong, blank, total};
}
function dToggleAll(){
  D.showAll = !D.showAll;
  $('#dShowAllBtn').textContent = D.showAll ? '🙈 隐藏答案' : '👁 答案全部显示';
  $('#dShowAllBtn').classList.toggle('on', D.showAll);
  dSyncInputs();
}
function dMark(){
  if(D.showAll) dToggleAll();                 // 先收起答案，免得把自己的答案覆盖掉
  const r = dCalc(); D.graded = true;
  renderDict();
  $('#dDetail').textContent = `答对 ${r.right}　答错 ${r.wrong}　未作答 ${r.blank}`;
  toast(`批改完成：答对 ${r.right} / ${r.total} 空`);
}
function dScore(){
  const r = dCalc();
  D.graded = false; D.mark = D.items.map(it=>it.parts.map(()=>''));
  renderDict();
  const pct = r.total ? Math.round(r.right / r.total * 100) : 0;
  $('#dScoreOut').textContent = `得分 ${r.right} / ${r.total}（${pct}%）`;
  $('#dDetail').textContent = `答对 ${r.right}　答错 ${r.wrong}　未作答 ${r.blank}`;
  toast(`得分 ${r.right} / ${r.total}（${pct}%）`);
}
function dGo(d){
  const tp = dPages();
  const np = D.page + d;
  if(np < 0){ toast('已是第一页'); return; }
  if(np >= tp){ toast('已是最后一页'); return; }
  D.page = np; renderDict();
}
function dListenClick(){
  if(D.playing){ dStop(); return; }
  if(D.mode !== 'listen' || !D.items.length) newSet('listen');
  else dStart();
}
function dC2EClick(){ dStop(); newSet('c2e'); }
function dReload(){
  dStop();
  const m = D.mode || 'c2e';
  if(m === 'listen'){ D.noAuto = true; newSet('listen'); D.noAuto = false; }
  else newSet(m);
}
/* —— 听写播放 —— */
function dStart(){
  if(!D.items.length) return;
  dStop();
  D.playing = true; D.paused = false; D.tk++; D.cur = 0;
  $('#dListenBtn').textContent = '■ 停止听写';
  $('#dListenInfo').textContent = '正在播放…';
  dSeq();
}
function dSeq(){
  if(!D.playing) return;
  if(D.cur >= D.items.length){ dStop(); toast('本组听写播放完毕'); return; }
  const want = Math.floor(D.cur / D.per);
  if(want !== D.page){ D.page = want; renderDict(); }
  dPlaySeq();
}
function dPlaySeq(){
  const tk = D.tk, it = D.items[D.cur];
  if(!it){ dStop(); return; }
  const el = document.querySelector('.dsnd[data-k="' + D.cur + '"]');
  if(el) el.classList.add('playing');
  const a = new Audio(it.f); D.audio = a;
  const step = ()=>{ if(tk !== D.tk) return; D.audio = null;
    if(el) el.classList.remove('playing');
    D.timer = setTimeout(()=>{ if(tk === D.tk && D.playing && !D.paused){ D.cur++; dSeq(); } }, D.gap*1000); };
  a.onended = step;
  a.onerror = ()=>{ if(tk !== D.tk) return; D.audio = null;
    if(el) el.classList.remove('playing');
    D.timer = setTimeout(()=>{ if(tk === D.tk && D.playing && !D.paused){ D.cur++; dSeq(); } }, 600); };
  const pr = a.play(); if(pr && pr.catch) pr.catch(()=>{});
}
function dPlayOne(k){
  dStop();
  const it = D.items[k]; if(!it || !it.f){ toast('该词无音频'); return; }
  const el = document.querySelector('.dsnd[data-k="' + k + '"]');
  if(el) el.classList.add('playing');
  const a = new Audio(it.f); D.audio = a;
  a.onended = ()=>{ D.audio = null; if(el) el.classList.remove('playing'); };
  a.onerror = ()=>{ D.audio = null; if(el) el.classList.remove('playing'); toast('音频加载失败'); };
  const pr = a.play(); if(pr && pr.catch) pr.catch(()=>{});
}
function dStop(){
  if(D.timer){ clearTimeout(D.timer); D.timer = null; }
  if(D.audio){ try{ D.audio.pause(); }catch(e){} D.audio = null; }
  D.tk++; D.playing = false; D.paused = false;
  document.querySelectorAll('.dsnd.playing').forEach(b=>b.classList.remove('playing'));
  const b = $('#dListenBtn'); if(b) b.textContent = '🎧 听写';
  const s = $('#dListenInfo'); if(s) s.textContent = '';
}

/* ---------- 初始化 ---------- */
setTheme(localStorage.getItem(THEMEKEY) || 'hei');
buildThemeMenu();
state.unit = 0;
buildTop();
document.body.classList.add('toc-open');
$('#toc').classList.remove('closed');
setView('mode');
window.addEventListener('resize', syncTopH);
document.addEventListener('input', e => {          // 默写页作答：只记录，不自动判分
  const inp = e.target;
  if(!inp || !inp.classList || !inp.classList.contains('dblank')) return;
  const i = +inp.dataset.i, p = +inp.dataset.p;
  if(!D.ans[i]) D.ans[i] = [];
  D.ans[i][p] = inp.value;
  if(D.mark[i]) D.mark[i][p] = '';
  const mEl = inp.nextElementSibling, fEl = mEl && mEl.nextElementSibling;
  if(mEl){ mEl.textContent = ''; mEl.className = 'dmk'; }
  if(fEl) fEl.textContent = '';
  inp.classList.remove('ok','no');
  const row = inp.closest('.ditem');
  if(row){ row.classList.remove('okrow','norow'); }
});
document.addEventListener('click', e => {
  if(!e.target.closest('#themeMenu') && !e.target.closest('#themeBtn')) toggleThemeMenu(false);
  if(!e.target.closest('#modeMenu') && !e.target.closest('#modeBtn')) toggleModeMenu(false);
});
'''

BODY = '''
<div id="home">
  <div class="home-card">
    <span class="finger">👆</span>
    <h1>__BOOK_TITLE__</h1>
    __BOOK_SUB__
    <div class="author">作者：孙三五</div>
    <button class="enter" onclick="enterStudy()">👆 点击进入学习</button>
  </div>
</div>
<div id="top">
  <div class="left">
    <div class="ctl"><select id="unitSel" onchange="setUnit(this.value)"></select></div>
    <div class="ctl" style="position:relative">
      <button class="ghost" id="modeBtn" onclick="toggleModeMenu()">⇄ 选择模式 ▾</button>
      <div id="modeMenu" class="thememenu mode"></div>
    </div>
  </div>
  <div class="right">
    <span id="fullBtns" style="display:flex;gap:6px;align-items:center;flex-wrap:wrap;">
      <button id="favBtn" class="b3" onclick="toggleFavMode()">☆ 我的收藏</button>
      <button id="playBtn" class="b2" onclick="(state.playing?stopPlay():playFromStart())">▶ 自动播放</button>
      <button id="pauseBtn" class="b3" disabled onclick="togglePause()">⏸ 暂停</button>
      <button id="rateBtn" class="ghost" onclick="cycleRate()">倍速 1×</button>
    </span>
    <div class="ctl">
      <button class="ghost" onclick="setFs(-2)">A－</button>
      <button class="ghost" onclick="setFs(2)">A＋</button>
      <span id="fsLab">20px</span>
    </div>
    <div class="ctl" style="position:relative">
      <button class="ghost" id="themeBtn" onclick="toggleThemeMenu()">🎨 配色</button>
      <div id="themeMenu" class="thememenu"></div>
    </div>
  </div>
</div>
<div id="toc" class="open">
  <div class="toc-head"><span>目录</span><button onclick="toggleToc()">»</button></div>
  <div class="toc-units" id="tocUnits"></div>
</div>
<button id="tocTab" onclick="toggleToc()" style="display:none">☰ 目录</button>
<div id="pg"></div>
<div class="wrap" id="modeBox">
  <div id="mode">
    <h2>请选择学习模式</h2>
    <div class="modebtns">
      <button class="modebtn b2" onclick="setView('read')">🔊 单词领读<small>大字显示 · 男女音连读 · 自动翻页</small></button>
      <button class="modebtn" onclick="setView('full')">📖 单词全解<small>词形变化 · 短语 · 例句填空</small></button>
      <button class="modebtn b3" onclick="setView('dict')">✍️ 单词默写<small>听写 · 汉翻英 · 批改得分</small></button>
    </div>
  </div>
</div>
<div class="wrap" id="wrap"></div>
<div id="reader">
  <div class="rbar">
    <button id="rStart" class="b2" onclick="rStart()">▶ 开始</button>
    <button id="rPause" class="b3" disabled onclick="rPause()">⏸ 暂停</button>
    <button id="rStop" class="b3" disabled onclick="rStop()">■ 停止</button>
    <button id="rRate" class="ghost" onclick="rCycleRate()">倍速 1×</button>
    <span class="rbsep"></span>
    <span class="rset">每词读
      <input type="number" id="repIn" min="1" max="9" step="1" value="2"
             onchange="setRepeats(this.value)" oninput="setRepeats(this.value)"> 遍</span>
    <span class="rset">间隔
      <input type="number" id="gapIn" min="0" max="60" step="0.5" value="3"
             onchange="setGap(this.value)" oninput="setGap(this.value)"> 秒</span>
    <span class="rbsep"></span>
    <label class="rchk"><input type="checkbox" id="cbCn" checked onchange="setShowCn(this.checked)"> 显示中文</label>
    <!--SYLCTL-->
    <span class="rstat" id="rStat"></span>
  </div>
  <div class="rgrid">
    <div class="rleft">
      <div id="bigWord">—</div>
      <div id="bigIpa"></div>
      <div id="bigMean"></div>
    </div>
    <div class="rright">
      <div class="wlist" id="wList"></div>
      <div class="rfoot">
        <button class="b2" id="rPrev" onclick="rPrevPage()">← 上一页</button>
        <button class="b2" id="rNext" onclick="rNextPage()">下一页 →</button>
        <button class="b3" id="rAuto" onclick="rToggleAuto()">自动连读</button>
        <span class="rpgi" id="rPageInfo"></span>
      </div>
    </div>
  </div>
</div>
<div id="toast"></div>
<div id="dict">
  <div class="dbar">
    <span class="dlbl">默写词数</span>
    <span class="dseg" id="dN">
      <button data-n="10" class="on" onclick="dSetN(10)">10</button>
      <button data-n="15" onclick="dSetN(15)">15</button>
      <button data-n="20" onclick="dSetN(20)">20</button>
      <button data-n="25" onclick="dSetN(25)">25</button>
    </span>
    <button class="b2" id="dListenBtn" onclick="dListenClick()">🎧 听写</button>
    <button class="b3" id="dC2EBtn" onclick="dC2EClick()">中 → 英　汉翻英</button>
    <span class="dvr"></span>
    <span class="dlbl">每页显示</span>
    <span class="dseg" id="dPer">
      <button data-p="5" class="on" onclick="dSetPer(5)">5</button>
      <button data-p="10" onclick="dSetPer(10)">10</button>
      <button data-p="15" onclick="dSetPer(15)">15</button>
      <button data-p="20" onclick="dSetPer(20)">20</button>
      <button data-p="25" onclick="dSetPer(25)">25</button>
      <button data-p="0" onclick="dSetPer(0)">自由</button>
      <input type="number" id="dPerFree" min="1" max="200" placeholder="自定" style="display:none"
             oninput="dSetPerFree(this.value)">
    </span>
  </div>
  <div class="dgapp" id="dGapBar" style="display:none">
    <span>单词间隔</span>
    <input type="range" id="dGapRange" min="3" max="30" step="1" value="10" oninput="dSetGap(this.value)">
    <b id="dGapVal">10</b><span>秒</span>
    <span class="dinfo" id="dListenInfo"></span>
  </div>
  <div class="dbody" id="dList"></div>
  <div class="dfoot">
    <button class="ghost" id="dShowAllBtn" onclick="dToggleAll()">👁 答案全部显示</button>
    <button class="b2" id="dMarkBtn" onclick="dMark()">✔ 批改</button>
    <button class="b3" id="dScoreBtn" onclick="dScore()">🏆 得分</button>
    <span class="dscore" id="dScoreOut"></span>
    <span class="dinfo" id="dDetail"></span>
    <span class="dpgrp">
      <span class="dpgi" id="dPageInfo"></span>
      <button class="ghost" id="dPrev" onclick="dGo(-1)">← 上一页</button>
      <button class="ghost" id="dNext" onclick="dGo(1)">下一页 →</button>
      <button class="ghost" onclick="dReload()" title="按当前设置重新抽一组题">🔄 换一组</button>
    </span>
  </div>
</div>
'''

script_final = (SCRIPT.replace('DATA_UNITS', json.dumps(units_order, ensure_ascii=False))
                      .replace('DATA_ENTRIES', json.dumps(data_entries, ensure_ascii=False))
                      .replace('DATA_WORDLIST', json.dumps(wl_units, ensure_ascii=False))
                      .replace('DATA_PHRASES', json.dumps(phrases, ensure_ascii=False)))

full = ('<!DOCTYPE html><html lang="zh-CN" data-theme="hei"><head><meta charset="utf-8">'
        '<meta name="viewport" content="width=device-width,initial-scale=1">'
        '<title>' + BOOK_TITLE + ' · 领读+全解</title><style>' + STYLE + '</style></head><body>'
        + BODY + '<script>' + script_final + '</script></body></html>')

# 封面副标：没有就整行不渲染
SUBLINE = ('<div class="sub">' + BOOK_SUB + '</div>') if BOOK_SUB.strip() else ''
SYLCTL = ('<label class="rchk"><input type="checkbox" id="cbSyl" checked '
          'onchange="setSylColor(this.checked)"> 彩色音节</label>') if HAS_SYL else ''
full = full.replace('<!--SYLCTL-->', SYLCTL)
full = (full.replace('__BOOK_TITLE__', BOOK_TITLE).replace('__BOOK_SUB__', SUBLINE))

with open(OUT, 'w', encoding='utf-8') as f:
    f.write(full)
print('written', OUT, 'size KB', round(len(full) / 1024, 1))
