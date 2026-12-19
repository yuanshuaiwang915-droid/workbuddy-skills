# -*- coding: utf-8 -*-
"""在例句里定位目标短语对应的词，用于加粗+下划线标注。"""
import re

IRREG = {
    'made':'make','had':'have','has':'have','did':'do','does':'do','done':'do',
    'went':'go','gone':'go','got':'get','gotten':'get','took':'take','taken':'take',
    'came':'come','saw':'see','seen':'see','said':'say','found':'find','left':'leave',
    'felt':'feel','kept':'keep','held':'hold','stood':'stand','understood':'understand',
    'brought':'bring','bought':'buy','taught':'teach','thought':'think','caught':'catch',
    'paid':'pay','led':'lead','met':'meet','won':'win','ran':'run','began':'begin',
    'begun':'begin','chose':'choose','chosen':'choose','spoke':'speak','spoken':'speak',
    'wrote':'write','written':'write','rose':'rise','sang':'sing','threw':'throw',
    'thrown':'throw','wore':'wear','drew':'draw','drawn':'draw','grew':'grow',
    'grown':'grow','knew':'know','known':'know','flew':'fly','drove':'drive',
    'driven':'drive','ate':'eat','eaten':'eat','fell':'fall','fallen':'fall',
    'gave':'give','given':'give','built':'build','sent':'send','spent':'spend',
    'meant':'mean','learnt':'learn','learned':'learn','slept':'sleep','dealt':'deal',
    'stuck':'stick','woke':'wake','woken':'wake','better':'good','best':'good',
    'worse':'bad','worst':'bad','further':'far','older':'old','children':'child',
    'people':'person','men':'man','women':'woman','feet':'foot','teeth':'tooth',
    'lives':'life','wives':'wife','knives':'knife','leaves':'leaf','selves':'self',
    'lay':'lie','lain':'lie','lost':'lose','shook':'shake','shaken':'shake',
    'forgot':'forget','forgotten':'forget','froze':'freeze','chose':'choose',
    'beat':'beat','became':'become','bent':'bend','bit':'bite','blew':'blow',
    'broke':'break','broken':'break','fed':'feed','fought':'fight','hid':'hide',
    'knocked':'knock','lit':'light','meant':'mean','proved':'prove','rang':'ring',
    'sought':'seek','sold':'sell','told':'tell','shot':'shoot','stuck':'stick',
    'spat':'spit','spun':'spin','sprang':'spring','swam':'swim','swum':'swim',
    'swung':'swing','tore':'tear','torn':'tear','wound':'wind','struck':'strike',
    'swore':'swear','sworn':'swear','swept':'sweep','wept':'weep','crept':'creep',
    'leapt':'leap','leaped':'leap','dreamt':'dream','smelt':'smell','spelt':'spell',
    'spoilt':'spoil','knelt':'kneel','quit':'quit','split':'split','upset':'upset',
    'shed':'shed','slid':'slide','stole':'steal','stolen':'steal','strove':'strive',
    'struck':'strike','strung':'string','swelled':'swell','swollen':'swell',
    'overcame':'overcome','dug':'dig','burst':'burst','beat':'beat','bore':'bear',
    'born':'bear','borne':'bear','dealt':'deal','knelt':'kneel','sowed':'sow',
}
BE = {'be', 'been', 'being', 'is', 'are', 'was', 'were', 'am'}
PLACEHOLDER = {'sb', 'sth', 'sbs', 'one', 'ones', 'a', 'b'}
ART = {'a', 'an', 'the'}
OWNER = {"one's", 'ones', 'oneself', "sb's", "sth's", "sb'", "sth'", 'my', 'your', 'his', 'her', 'its', 'our',
         'their', 'mine', 'yours', 'hers', 'ours', 'theirs', 'himself', 'herself',
         'themselves', 'yourself', 'ourselves', 'myself', 'itself'}


def clean(w):
    return w.lower().replace('’', "'").strip(".,!?;:\"'“”‘()（）/…")


def stem(w):
    w = clean(w)
    if not w:
        return w
    w = IRREG.get(w, w)
    if len(w) > 4 and w.endswith('ies'):
        w = w[:-3] + 'y'
    elif len(w) > 4 and w.endswith('es'):
        w = w[:-2]
    elif len(w) > 4 and w.endswith('s') and not w.endswith('ss'):
        w = w[:-1]
    elif len(w) > 4 and w.endswith('ed'):
        w = w[:-2]
    elif len(w) > 4 and w.endswith('ing'):
        w = w[:-3]
    return w


def same(a, b):
    """判断句中单词 b 是否可视为短语词 a 的同一词（允许屈折变化、冠词/物主代词互换）。"""
    a, b = clean(a), clean(b)
    if not a or not b:
        return False
    if a == b:
        return True
    if a in OWNER and b in OWNER:
        return True
    if a in ART and b in ART:
        return True
    sa, sb = stem(a), stem(b)
    if sa == sb:
        return True
    if min(len(sa), len(sb)) >= 3 and abs(len(sa) - len(sb)) <= 4:
        return sa.startswith(sb) or sb.startswith(sa)
    return False


def expand_slashes(ph, cap=8):
    """把 a/b 形式的斜杠展开成多个完整短语变体（保留公共前后缀）。"""
    m = re.search(r"([A-Za-z']+)/([A-Za-z']+)", ph)
    if not m:
        return [ph]
    head = ph[:m.start()]
    tail = ph[m.end():]
    outs = []
    for g in (m.group(1), m.group(2)):
        outs.extend(expand_slashes(head + g + tail, cap))
    return outs[:cap]


def parse_phrase(ph):
    """短语 -> [(core词表, 可选词表), ...]，斜杠展开后的变体各一份。"""
    ph = ph.replace('’', "'")
    ph = re.sub(r'^\s*(?:n|v|adj|adv|prep|conj|pron|num|art|vt|vi)\.\s*', '', ph)
    ph = re.sub(r'\s*(?:n|v|adj|adv|prep|conj|num|art|vt|vi)\.\s*$', '', ph)
    optional = []

    def _paren(m):
        inner = m.group(1)
        for w in re.findall(r"[A-Za-z']+", inner):
            if clean(w) not in PLACEHOLDER:
                optional.append(w)
        return ' '
    ph = re.sub(r'\(([^)]*)\)', _paren, ph)
    ph = ph.replace('…', ' ')
    variants = []
    for p in expand_slashes(ph):
        ws = re.findall(r"[A-Za-z']+", p)
        ws = [w for w in ws
              if clean(w) and clean(w) not in PLACEHOLDER
              and not (clean(w) in BE and len(ws) > 1)]
        while ws and clean(ws[-1]) in {'do', 'doing', 'done'}:
            ws.pop()
        if ws:
            variants.append((ws, list(optional)))
    if not variants:
        variants = [([], list(optional))]
    return variants


def locate(en, ph):
    """返回例句 en 中短语覆盖的词下标 (lo, hi, hit, total)，取斜杠变体中匹配最好的。"""
    words = list(re.finditer(r"[A-Za-z'’]+", en))
    if not words:
        return None
    wl = [w.group() for w in words]
    best = None
    for core, optional in parse_phrase(ph):
        if not core:
            continue
        r = _locate_core(wl, core, optional)
        if r and (best is None or r[2] > best[2] or (r[2] == best[2] and (r[1] - r[0]) < (best[1] - best[0]))):
            best = r
    return best


def _locate_core(wl, core, optional):
    """在句子词表 wl 中找 core 词的最长顺序链（间隔 <= 8），返回 (lo, hi, hit, total)。"""
    cand = [[i for i, w in enumerate(wl) if same(c, w)] for c in core]
    states = []  # (core_idx, pos, length, prev_state)
    for i, positions in enumerate(cand):
        for p in positions:
            prev = None
            for st in states:
                if st[0] < i and 0 < p - st[1] <= 8:
                    if prev is None or st[2] > prev[2]:
                        prev = st
            states.append((i, p, (prev[2] + 1) if prev else 1, prev))
    if not states:
        return None
    end = max(states, key=lambda s: (s[2], -abs(s[1])))
    chain, st = [], end
    while st is not None:
        chain.append(st[1])
        st = st[3]
    chain.reverse()
    lo, hi = min(chain), max(chain)
    changed = True
    while changed:
        changed = False
        if lo - 1 >= 0 and any(same(o, wl[lo - 1]) for o in optional):
            lo -= 1; changed = True
        if hi + 1 < len(wl) and any(same(o, wl[hi + 1]) for o in optional):
            hi += 1; changed = True
    return lo, hi, len(chain), len(core)


def mark(en, ph):
    """把例句中的短语部分标成 <b><u>..</u></b>，逐词下划线。"""
    r = locate(en, ph)
    if not r:
        return en, 0
    lo, hi, hit, total = r
    words = list(re.finditer(r"[A-Za-z'’]+", en))
    seg_start = words[lo].start()
    seg_end = words[hi].end()
    # 区间内逐词加下划线，词后的空格/标点并入同一 <b>
    seg = en[seg_start:seg_end]
    toks = list(re.finditer(r"[A-Za-z'’]+", seg))
    head = seg[:toks[0].start()]
    buf = []
    for i, t in enumerate(toks):
        nxt = toks[i + 1].start() if i + 1 < len(toks) else len(seg)
        chunk = seg[t.start():nxt]
        w = t.group()
        gap = chunk[len(w):]
        buf.append(f'<b>{head}<u>{w}</u>{gap}</b>')
        head = ''
    return en[:seg_start] + ''.join(buf) + en[seg_end:], hit / max(1, total)
