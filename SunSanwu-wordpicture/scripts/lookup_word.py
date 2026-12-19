# -*- coding: utf-8 -*-
"""按词头一次取全词条素材：音标 / 词性 / 释义 / 派生词 / 口袋书短语 / 词典整词解说。

三份源数据（已收进 assets/sources/vocab.db；--docx/--dict/--excel 可指到旧源表）：
  口袋书          一行一词条：音标 + 词性 + 释义 + 【派生词】+ 【短语】
  整词解说        第 9 列「整词解说」（Vocabulary.com 体例）
  课标词汇        3098 词，真题派生词 / 其它派生词

用法
  python3 lookup_word.py ability abandon description
  python3 lookup_word.py ability --note               # 只打整词解说全文（写画面脚本用）
  python3 lookup_word.py ability --json out.json      # 落 JSON，供 build_page.py 用
  python3 lookup_word.py ability --no-dict            # 不查词典（快 15 秒）

输出结构（词条数组）
  w / ipa / pos / defs[] / der[] / phrases[{type,en,zh}] / dict_def / dict_note / family[]
"""
import argparse, json, os, re, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lookup_full import build as build_full   # 高阶英汉词典：全词性全义项
import vocabdata as vd

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
SRC = os.path.join(ROOT, 'assets', 'sources')
DOCX = os.path.join(SRC, '口袋书3098_短语版.docx')
DICT = os.path.join(SRC, '整词解说vocabulary.xlsx')
EXCEL = os.path.join(SRC, '课标词汇3100_含派生词.xlsx')

POS_RE = re.compile(r'\b(n|vt|vi|v|adj|adv|prep|conj|pron|art|num|int|aux)\.')


def clean(t):
    return re.sub(r'\s+', ' ', (t or '')).strip()


def clean_note(t):
    """整词解说专用：保留全角空格 \\u3000（原文用它分隔语段），只折叠普通空白"""
    t = (t or '').replace('\u3000', '\uF8FF')      # 先藏起来
    t = re.sub(r'\s+', ' ', t).strip()
    return t.replace('\uF8FF', '\u3000')


def parse_pocket(docx_path=None):
    """口袋书 → {小写词头: 词条}（docx_path 为空则读词库）"""
    if not docx_path:
        return vd.pocket_all()
    from docx import Document
    d = Document(docx_path)
    out = {}
    for p in d.paragraphs:
        t = p.text.strip()
        if not t or not re.match(r'^\d+\.\s', t):
            continue
        m = re.match(r'^(\d+)\.\s+(.+?)\s+/([^/]+)/\s*(.*)$', t)
        if not m:
            continue
        num, head, ipa, tail = m.groups()
        heads = [h.strip().lower() for h in re.split(r'[,;]', head) if h.strip()]
        entry = {'num': int(num), 'head': head.strip(), 'ipa': '/' + clean(ipa) + '/'}
        # 拆 【派生词】【短语】
        body, der_s, phr_s = tail, '', ''
        for mark in ('【派生词】', '【短语】'):
            pass
        if '【派生词】' in body:
            body, rest = body.split('【派生词】', 1)
            if '【短语】' in rest:
                der_s, phr_s = rest.split('【短语】', 1)
            else:
                der_s = rest
        elif '【短语】' in body:
            body, phr_s = body.split('【短语】', 1)
        entry['raw_def'] = clean(body)
        entry['pos'] = ' / '.join(dict.fromkeys(x + '.' for x in POS_RE.findall(body))) or ''
        # 释义：按 ①②③ 切
        defs = re.split(r'[①②③④⑤⑥⑦⑧⑨⑩]', re.sub(r'^[a-z]+\.\s*', '', body))
        entry['defs'] = [clean(x) for x in defs if clean(x)]
        entry['der'] = [clean(x) for x in re.split(r'\s*\|\s*', der_s) if clean(x)]
        scr = re.sub(r'^[a-z]+\.\s*', '', entry['pos'] or '')
        # 短语：[xxx-phrase] a 中文 | b 中文
        later = None
        for x in re.finditer(r'\[([a-z]+\.-phrase)\]', phr_s):
            pass
        phrases, cur_type = [], None
        for chunk in re.split(r'(\[[a-z]+\.-phrase\])', phr_s):
            chunk = chunk.strip()
            if not chunk:
                continue
            mm = re.match(r'^\[([a-z]+\.-phrase)\]$', chunk)
            if mm:
                cur_type = mm.group(1)
                continue
            for item in re.split(r'\s*[|｜]\s*', chunk):
                item = clean(item).strip('|｜ ')
                if not item:
                    continue
                en, zh = item, ''
                cm = re.search(r'[\u4e00-\u9fff]', item)
                if cm:
                    en, zh = clean(item[:cm.start()]), clean(item[cm.start():])
                phrases.append({'type': cur_type or '', 'en': en, 'zh': zh})
        entry['phrases'] = phrases
        for h in heads:
            out.setdefault(h, entry)
    return out


def parse_dict(xlsx_path, wanted):
    """词典整词解说：{词: {'def','note'}}（xlsx_path 为空则读词库）"""
    return vd.notes(wanted, legacy=xlsx_path)


def parse_excel(xlsx_path, wanted):
    """课标词表：真题派生词 / 其它派生词（xlsx_path 为空则读词库）"""
    wanted = {w.strip().lower() for w in wanted}
    out = {}
    for _seq, w, a, b in vd.list_3100(legacy=xlsx_path):
        k = w.lower()
        if k in wanted and k not in out:
            out[k] = [clean(x) for x in (a, b) if x]
    return out


def from_full(full):
    """把高阶词典的解析结果转成词条格式（超纲词 / --full 用）。

    defs 按「词性 + ① 汉语」逐条列全，不合并同义词——用户要求超纲词要包含所有词性与词义。
    """
    defs, seen = [], set()
    for s in full['senses']:
        zh = (s['zh'] or '').strip()
        if not zh:
            continue
        line = (s['pos'] + ' ' if s['pos'] else '') + (s['num'] + ' ' if s['num'] else '') + zh
        if line not in seen:
            seen.add(line)
            defs.append(line)
    phrases = []
    for p in full['phrases']:
        en = p['en'].strip()
        t = 'v.-phrase' if en.split(' ')[0].lower() in ('to', 'be') or len(en.split()) > 1 else 'n.-phrase'
        if en.lower().startswith(('in ', 'on ', 'at ', 'with ', 'by ', 'for ', 'of ', 'to ')):
            t = 'prep.-phrase'
        phrases.append({'type': t, 'en': en, 'zh': p['zh']})
    return {
        'ipa': full['ipa'],
        'pos': ' / '.join(full['pos']),
        'defs': defs,
        'der': [f"{d['w']} {d['pos']} {d['zh']}".strip() for d in full['ders']],
        'phrases': phrases,
    }


def build(words, use_dict=True, docx=None, dictx=None, excel=None, full=False, full_dict=None):
    pocket = parse_pocket(docx)
    fam = parse_excel(excel, words)
    dic = parse_dict(dictx, words) if use_dict else {}
    # 口袋书缺的词（超纲词）自动落到高阶词典
    missing = [w for w in words if w.strip().lower() not in pocket]
    extra = {e['w']: e for e in build_full(missing, dictx=full_dict)} if (missing or full) else {}
    if full and not missing:
        extra = {e['w']: e for e in build_full(words, dictx=full_dict)}

    res = []
    for w in words:
        key = w.strip().lower()
        p = pocket.get(key)
        d = dic.get(key, {})
        if not p:
            f = extra.get(key) or {}
            if not (f.get('senses') or f.get('phrases')):
                res.append({'w': w, 'error': '口袋书与高阶词典都没有这个词（检查拼写 / 词组查中心词）'})
                continue
            body = from_full(f)
            res.append({
                'w': key, 'ipa': body['ipa'], 'pos': body['pos'], 'defs': body['defs'],
                'der': body['der'], 'phrases': body['phrases'], 'family': fam.get(key, []),
                'dict_def': d.get('def', ''), 'dict_note': d.get('note', ''),
                'out_of_3100': not f.get('in_list', False), 'source': 'ext',
                'ext': f,
            })
            continue
        e = {
            'w': key,
            'ipa': p['ipa'],
            'pos': p['pos'],
            'defs': p['defs'],
            'der': p['der'],
            'phrases': p['phrases'],
            'family': fam.get(key, []),
            'dict_def': d.get('def', ''),
            'dict_note': d.get('note', ''),
            'out_of_3100': False, 'source': 'pocket',
        }
        if extra.get(key):
            e['ext'] = extra[key]
        res.append(e)
    return res


def show(items, note_only=False):
    for e in items:
        if e.get('error'):
            print(f"✘ {e['w']}: {e['error']}")
            continue
        if note_only:
            # 只打整词解说全文：写画面脚本时看这个
            print(f"\n=== {e['w']}  整词解说（{len(e.get('dict_note') or '')} 字）")
            print((e.get('dict_note') or '（此词无整词解说，改用释义＋口袋书短语想画面）')
                  .replace('\u3000', '\n  '))
            continue
        tag = '  ★超纲（义项取自高阶英汉词典）' if e.get('out_of_3100') else ''
        print(f"\n=== {e['w']}  {e['ipa']}  {e['pos']}{tag}")
        print('  释义：' + ' / '.join(e['defs']))
        if e['der']:
            print('  派生：' + ' ｜ '.join(e['der']))
        if e['family']:
            print('  词表：' + ' ｜ '.join(e['family']))
        if e['phrases']:
            print('  短语：')
            for x in e['phrases']:
                print(f"    [{x['type']}] {x['en']}  {x['zh']}")
        else:
            print('  短语：口袋书未收 —— 按 references/sentence.md 的常用搭配补')
        if e['dict_def']:
            print('  词典义：' + e['dict_def'][:200])
        ext = e.get('ext') or {}
        if ext.get('senses'):
            print('  全词性义项：')
            last = None
            for x in ext['senses']:
                if x['pos'] != last:
                    print(f"    [{x['pos'] or '—'}]")
                    last = x['pos']
                print(f"      {x['num'] or '·'} {x['zh']}")
        if ext.get('notes'):
            print('  辨异：' + ' ／ '.join(ext['notes'])[:300])
        if e['dict_note']:
            print('  整词解说：' + e['dict_note'][:800].replace('\u3000', ' ¶ ') +
                  ('' if len(e['dict_note']) <= 800 else f" ……（全文 {len(e['dict_note'])} 字，加 --note 看全）"))
        else:
            print('  整词解说：无 —— 画面改用释义＋口袋书短语，别硬编典故')


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('words', nargs='+')
    ap.add_argument('--json', help='把结果写成 JSON（供 build_page.py 用）')
    ap.add_argument('--no-dict', action='store_true', help='不查词典（省 15 秒）')
    ap.add_argument('--note', action='store_true', help='只打整词解说全文（写画面脚本用）')
    ap.add_argument('--docx', help='换口袋书 docx')
    ap.add_argument('--dict', help='换整词解说 xlsx（默认 assets/sources/整词解说vocabulary.xlsx）')
    ap.add_argument('--excel', help='换词表 xlsx')
    ap.add_argument('--full', action='store_true',
                    help='附高阶英汉词典的全词性义项（超纲词自动启用）')
    ap.add_argument('--full-dict', help='换高阶英汉词典 xlsx')
    a = ap.parse_args()
    items = build(a.words, use_dict=not a.no_dict, docx=a.docx,
                  dictx=a.dict, excel=a.excel, full=a.full, full_dict=a.full_dict)
    show(items, note_only=a.note)
    if a.json:
        open(a.json, 'w', encoding='utf-8').write(json.dumps(items, ensure_ascii=False, indent=2) + '\n')
        print(f'\n-> {a.json}')
    sys.exit(1 if any(i.get('error') for i in items) else 0)
