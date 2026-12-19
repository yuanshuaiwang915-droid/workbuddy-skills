# -*- coding: utf-8 -*-
"""把《词汇短语例句应用 <单元>.docx》解析并并入本项目数据。

文档结构（每单元一份，逐条如下）：
    [1] barren /'bærən/
    adj.贫瘠的，不毛的；不结果实的
    [词形变化]                      ← 可缺
    v. freeze /friːz/ 结冰；冻住
    [短语]                          ← 可缺
    barren land 贫瘠土地
    [例句应用]                       ← 可缺
    1.The villagers ... 【记叙文】
    村民们用了十年时间，……

产出（--dry 只打印报告，不落盘）：
  all.json        追加该单元的例句行 {unit,no,word,pos,ph,cn,en,zh,genre}
  wordlist.json   由 extract_wordlist.py 负责（本脚本不动）
  unit_extra.json 该单元的 释义(hzh) / 词形变化(wf) 覆盖表，供 build_web.py 使用

用法：
  python3 import_example_unit.py "<docx路径>" "选择性必修·第一册 Unit 4" [--dry]
"""
import json, os, re, sys, io

HERE = os.path.dirname(os.path.abspath(__file__))
ALL = os.path.join(HERE, 'all.json')
EXTRA = os.path.join(HERE, 'unit_extra.json')

POS_ORDER = {'n.': 0, 'v.': 1, 'adj.': 2, 'adv.': 3, 'prep.': 4, 'pron.': 5,
             'conj.': 6, 'num.': 7, 'int.': 8, 'art.': 9}
# ★ 点号必须紧跟（旧写法点号可选，会把 `advocate doing sth` 当成 adv + `ocate doing sth`，
#    把 `value sb` 当成 v + `alue sb` —— 短语首词被吃掉一截）
POS_RE = re.compile(r'^(vt|vi|num|n|v|adj|adv|prep|pron|conj|int|art)\.\s*(.*)$')
POS_BARE = re.compile(r'^(vt|vi|num|n|v|adj|adv|prep|pron|conj|int|art)\s+(?=[\u4e00-\u9fff])')
ANN_HEAD = re.compile(r'^\s*[（(][^）)]*[）)]\s*')          # 行首括注：(cast， cast)
CN = re.compile(r'[\u4e00-\u9fff]')

# 源文档偶有截断/错漏，按整句英文订正（键 = 去掉序号后的英文原句）
ZH_FIX = {
    'I take the liberty of writing to suggest a few changes to our reading club plan.':
        '我冒昧写信，是想对我们的阅读俱乐部计划提几点修改建议。',
}


def pos_norm(p):
    p = (p or '').strip().rstrip('.')
    return 'v.' if p in ('vt', 'vi', 'v') else ((p + '.') if p else '')


def strip_pos(s):
    """剥掉行首词性标记 → (词性, 余下文本)。
    注意：POS_RE 带 `$` 会吃完整行，取余下文本必须用 group(2)，不能用 m.end()。"""
    m = POS_RE.match(s)
    if m:
        return pos_norm(m.group(1)), m.group(2)
    m = POS_BARE.match(s)
    if m:
        return pos_norm(m.group(1)), s[m.end():]
    return '', s


def para(path):
    import zipfile
    with zipfile.ZipFile(path) as z:
        x = z.read('word/document.xml').decode('utf-8')
    out = []
    for p in re.findall(r'<w:p[ >].*?</w:p>', x, re.S):
        t = ''.join(re.findall(r'<w:t[^>]*>(.*?)</w:t>', p, re.S))
        t = (t.replace('&amp;', '&').replace('&lt;', '<').replace('&gt;', '>')
              .replace('\u00a0', ' ').replace('\u2003', ' ').strip())
        if t:
            out.append(t)
    return out


def split_head(head):
    """'barren /\'bærən/' → ('barren', 'ˈbærən')；短语无音标时 ipa=''。"""
    head = head.strip()
    m = re.search(r'/([^/]{1,60})/\s*$', head)
    if not m:
        return head, ''
    ipa = m.group(1).split('；')[0].split(';')[0].strip()
    ipa = ipa.replace("'", 'ˈ').replace(':', 'ː')          # 教材用 ' 标重音、: 标长音
    return head[:m.start()].strip(), ipa


def clean_gloss(s):
    s = ANN_HEAD.sub('', s.strip())
    s = s.strip('，。；、,. ')
    return s


def body_to_hzh(body, maxsub=2, maxlen=22):
    """'n.理解，领会；抓紧，握紧，控制；能力所及vt.抓紧；领会，理解'
       → 'n. 理解，领会；抓紧，握紧，控制；v. 抓紧；领会，理解'"""
    t = re.sub(r'\s+', ' ', body).strip()
    t = re.sub(r'(?<![A-Za-z.])(vt|vi|num|n|v|adj|adv|prep|pron|conj|int|art)\.', r'；\1.', t)
    groups, cur = [], ''
    for seg in [x.strip() for x in re.split(r'[；;]', t) if x.strip()]:
        p0, rest = strip_pos(seg)
        if p0:
            cur = p0
        g = clean_gloss(rest)
        if not g or not CN.search(g):
            continue
        groups.append((cur, g))
    by = {}
    for p, g in groups:
        by.setdefault(p, [])
        if g not in by[p]:
            by[p].append(g)
    out = []
    for p in sorted(by, key=lambda x: POS_ORDER.get(x, 99)):
        subs = by[p][:maxsub]
        s = '；'.join(subs)
        if len(s) > maxlen:
            cut = s[:maxlen]
            k = max(cut.rfind('，'), cut.rfind('；'))
            s = cut[:k] if k >= 4 else cut
        out.append(f'{p} {s}' if p else s)
    return '；'.join(out)


def parse(path):
    ps = para(path)
    entries, cur, mode = [], None, None
    for t in ps:
        m = re.match(r'^\[(\d+)\]\s*(.+)$', t)
        if m:
            cur = {'no': int(m.group(1)), 'head': m.group(2).strip(),
                   'body': [], 'wf': [], 'ph': [], 'sent': []}
            entries.append(cur)
            mode = 'head'
            continue
        m2 = re.match(r'^\[(词形变化|短语|例句应用)\]$', t)
        if m2:
            mode = m2.group(1)
            continue
        if cur is None:
            continue
        if mode == 'head':
            cur['body'].append(t)
        elif mode == '词形变化':
            cur['wf'].append(t)
        elif mode == '短语':
            cur['ph'].append(t)
        else:
            cur['sent'].append(t)
    # 例句：带【体裁】的是英文，紧随其后的那句是译文
    for e in entries:
        sents, i = [], 0
        while i < len(e['sent']):
            m = re.match(r'^(.*?)【([^】]+)】\s*$', e['sent'][i])
            if not m:
                i += 1
                continue
            zh = e['sent'][i + 1] if i + 1 < len(e['sent']) else ''
            sents.append({'en': m.group(1).strip(), 'g': m.group(2).strip(), 'zh': zh.strip()})
            i += 2
        e['sent'] = sents
    return entries


def split_phrase(line):
    """'barren land 贫瘠土地' → ('', 'barren land', '贫瘠土地')；`n. xxx 汉语` 的词性前缀拆出来。"""
    line = re.sub(r'\s+', ' ', line).strip()
    pos, line = strip_pos(line)
    line = line.strip()
    k = CN.search(line)
    if not k:
        return pos, line, ''
    en = line[:k.start()].strip(' ，,．.')
    zh = line[k.start():].strip()
    return pos, en, zh


def split_wf(line):
    """'v. freeze /friːz/ 结冰；冻住' → ('v.', 'freeze', 'friːz', '结冰；冻住')"""
    line = re.sub(r'\s+', ' ', line).strip()
    pos, rest = strip_pos(line)
    rest = rest.strip()
    ipa = ''
    m2 = re.search(r'/([^/]{1,60})/', rest)
    if m2:
        ipa = m2.group(1).split('；')[0].split(';')[0].strip().replace("'", 'ˈ').replace(':', 'ː')
        rest = (rest[:m2.start()] + ' ' + rest[m2.end():]).strip()
    k = CN.search(rest)
    lab = rest[:k.start()].strip(' ，,．.') if k else rest.strip()
    zh = rest[k.start():].strip() if k else ''
    return pos, lab, ipa, zh


def normw(s):
    return re.sub(r"[’‘]", "'", (s or '')).strip().lower()


STOP = {'sb', 'sth', 'to', 'the', 'a', 'an', 'of', 'in', 'on', 'for', 'with', 'that',
        'do', 'doing', 'one', 's', 'and', 'as', 'at', 'be', 'is', 'it'}


def best_phrase(en, phr):
    """例句多出短语时，给多出来的那句配一个最像的短语（靠词形重合度打分）。"""
    toks = re.findall(r"[a-z][a-z'’-]+", en.lower())
    best, bs = None, 0
    for p in phr:
        pts = [t for t in re.findall(r"[a-z][a-z'’-]+", p['ph'].lower()) if t not in STOP]
        sc = sum(1 for t in pts if any(t in x or x in t for x in toks))
        if sc > bs:
            bs, best = sc, p
    return best


def head_key(s):
    """`characterize (also characterise)` → `characterize`（去掉括注部分再比一次）。"""
    return normw(re.sub(r'\s*[（(].*$', '', (s or '')).strip())


def cands(s):
    """可比对的名字变体：整体 / 去括注 / 斜杠各分支 / 去掉 also 前缀。
    教材与例句文档对同一个词写法不同：`characterize/characterise` vs `characterize (alsocharacterise)`。"""
    out, s1 = [], normw(s)
    for x in (s1, head_key(s)):
        if x and x not in out:
            out.append(x)
    for part in re.split(r'[/（）()]', s1):
        for p in (part.strip(), re.sub(r'^also', '', part.strip())):
            if p and p not in out:
                out.append(p)
    return out


def ipa_key(s):
    """音标比较用：撇号/长音符号两套写法视为同一音；一词多音只比第一个。"""
    first = re.split(r'[；;]', s or '')[0]
    return re.sub(r"[’‘']", 'ˈ', first).replace(':', 'ː').replace(' ', '')


def load_wordlist(unit):
    """教材词汇表里的该单元词条：[{w, ipa, body, star}]（顺序即教材顺序）。"""
    p = os.path.join(HERE, 'wordlist.json')
    if not os.path.exists(p):
        return []
    return json.load(open(p, encoding='utf-8')).get(unit, [])


def main():
    src, unit = sys.argv[1], sys.argv[2]
    dry = '--dry' in sys.argv
    entries = parse(src)
    wl = load_wordlist(unit)
    wl_idx = {}
    for k, it in enumerate(wl):
        for key in cands(it['w']):
            wl_idx.setdefault(key, k)

    rows, over_hzh, over_wf, over_ipa, issues = [], {}, {}, {}, []
    seen_no = set()
    used_wl = set()
    for e in entries:
        word, head_ipa = split_head(e['head'])
        wi = None
        for key in cands(word):
            wi = wl_idx.get(key)
            if wi is not None:
                break
        if wi is None:
            issues.append(f'[{word}] 不在教材词汇表中（用例句文档自身编号与音标）')
            ipa, no = head_ipa, e['no']
        else:
            used_wl.add(wi)
            ipa = wl[wi]['ipa'] or head_ipa
            no = wi + 1                                   # 以教材词汇表的条目号为准
            if head_ipa and wl[wi]['ipa'] and ipa_key(head_ipa) != ipa_key(wl[wi]['ipa']):
                issues.append(f"[{word}] 音标两处不一致：例句文档 /{head_ipa}/ vs 词汇表 /{wl[wi]['ipa']}/")
            if wi + 1 != e['no']:
                issues.append(f"[{word}] 例句文档编号 [{e['no']}] 与词汇表第 {wi+1} 条不符 → 采用词汇表编号")
        if no in seen_no:
            issues.append(f'编号重复 [{no}] {word}')
        seen_no.add(no)
        over_ipa[word] = ipa

        body = ' '.join(e['body']).strip()
        hzh = body_to_hzh(body)
        if not hzh:
            issues.append(f'[{word}] 释义解析为空：{body!r}')
        over_hzh[word] = hzh

        wfs, labs = [], set()
        for line in e['wf']:
            p, lab, wipa, zh = split_wf(line)
            if not lab or not zh:
                issues.append(f'[{word}] 词形变化行解析不全：{line!r}')
                continue
            if lab.lower() == word.lower() or lab.lower() in labs:
                issues.append(f'[{word}] 词形变化重复/等于词条：{lab}')
                continue
            if p not in POS_ORDER:
                issues.append(f'[{word}] 词形变化词性非法：{p!r}（{lab}）')
            labs.add(lab.lower())
            wfs.append({'lab': lab, 'pos': p, 'zh': zh, 'ipa': wipa})
        if wfs:
            over_wf[word] = wfs

        phr = []
        for line in e['ph']:
            p, en, zh = split_phrase(line)
            if not en:
                issues.append(f'[{word}] 短语行解析失败：{line!r}')
                continue
            phr.append({'pos': p, 'ph': en, 'cn': zh})
        if not phr and e['ph']:
            issues.append(f'[{word}] 短语整段解析失败')

        sents = []
        for s in e['sent']:
            en = re.sub(r'^\d+\s*[.．、]\s*', '', s['en']).strip()
            zh = ZH_FIX.get(en) or s['zh']
            if not en:
                continue
            if not zh:
                issues.append(f'[{word}] 例句缺译文：{en[:60]}')
            sents.append({'en': en, 'zh': zh, 'g': s['g']})

        n = max(len(phr), len(sents))
        if not n:
            rows.append({'unit': unit, 'no': no, 'word': word, 'pos': '',
                         'ph': '', 'cn': '', 'en': '', 'zh': '', 'genre': ''})
            continue
        for i in range(n):
            if i < len(phr):
                p = phr[i]
            elif sents[i]['en']:
                # 例句比短语多（如 dweller 2 短语 3 句）→ 就近配一条，保证每句都有空可填
                p = best_phrase(sents[i]['en'], phr) or {'pos': '', 'ph': '', 'cn': ''}
            else:
                p = {'pos': '', 'ph': '', 'cn': ''}
            s = sents[i] if i < len(sents) else {'en': '', 'zh': '', 'g': ''}
            rows.append({'unit': unit, 'no': no, 'word': word, 'pos': p['pos'],
                         'ph': p['ph'], 'cn': p['cn'], 'en': s['en'], 'zh': s['zh'],
                         'genre': s['g']})
        if len(phr) != len(sents):
            issues.append(f"[{word}] 短语 {len(phr)} 条 / 例句 {len(sents)} 条 — 已按位补齐")

    # 教材词汇表里有、但例句文档没做的词条：补一条「只有释义/音标」的行，
    # 否则这些词在「单词全解 / 单词默写」里会整条消失（领读不受影响，它读的是词汇表）。
    extra = []
    for k, it in enumerate(wl):
        if k in used_wl:
            continue
        extra.append(it['w'])
        rows.append({'unit': unit, 'no': k + 1, 'word': it['w'], 'pos': '',
                     'ph': '', 'cn': '', 'en': '', 'zh': '', 'genre': ''})
        over_ipa[it['w']] = it['ipa']
        over_hzh[it['w']] = body_to_hzh(it['body']) or it['body']
    if extra:
        issues.append(f'教材词汇表另有 {len(extra)} 条例句文档未覆盖，已按「只有释义」补入：'
                      f'{"、".join(extra)}')

    print(f'单元 {unit}：例句文档 {len(entries)} 个词条 → 共 {len(rows)} 行'
          f'（含补入 {len(extra)} 条）；词汇表 {len(wl)} 条')
    print(f'  有词形变化 {len(over_wf)}，有短语 '
          f'{sum(1 for r in rows if r["ph"])} 行，有例句 {sum(1 for r in rows if r["en"])} 行')
    print('  异常/提示：')
    for x in issues:
        print('   ·', x)

    if dry:
        print('\n[dry-run] 未写盘。前 8 条：')
        for r in rows[:8]:
            print('   ', json.dumps(r, ensure_ascii=False)[:170])
        print('  释义样例：')
        for e in entries[:6]:
            w, _ = split_head(e['head'])
            print(f"    {w:<16}{over_hzh[w]}")
        return

    allrows = json.load(open(ALL, encoding='utf-8'))
    if any(r['unit'] == unit for r in allrows):
        print(f'!! all.json 已存在单元 {unit}，先移除旧行再追加')
        allrows = [r for r in allrows if r['unit'] != unit]
    base = len(allrows)
    allrows.extend(rows)
    json.dump(allrows, open(ALL, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)

    ext = {}
    if os.path.exists(EXTRA):
        ext = json.load(open(EXTRA, encoding='utf-8'))
    ext[unit] = {'hzh': over_hzh, 'wf': over_wf, 'ipa': over_ipa}
    json.dump(ext, open(EXTRA, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print(f'\nall.json：{base} → {len(allrows)} 行（新单元行索引 {base}…{len(allrows)-1}）')
    print(f'unit_extra.json：{EXTRA}（释义 {len(over_hzh)}／词形变化 {len(over_wf)}／音标 {len(over_ipa)}）')


if __name__ == '__main__':
    main()
