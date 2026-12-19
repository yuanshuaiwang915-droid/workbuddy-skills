# -*- coding: utf-8 -*-
"""批量模式的第 1 步：按「词表 + 序号区间」抽词，产出**只有文本**的待确认草稿。

批量模式的硬门禁在这一步之后 —— 草稿（词条 / 音标 / 词性 / 释义 / 例句 / 汉译）
必须先交给用户看，用户说"可以"，才允许进入生图。**本脚本不出图，也不该被跳过。**

用法
  python3 pick_words.py --source 课标 --range 1-100 --out data/batch.json --review review.md
  python3 pick_words.py --source 增补 --range 3101-3200 --out data/batch.json
  python3 pick_words.py --source 增补 --range 1-100 --by index      # 按第几个，不按序号
  python3 pick_words.py --source 课标 --range 1-100 --no-dict       # 不查词典，快

两份词表（技能自带，已收进 assets/sources/vocab.db，包内不再放 xlsx）
  课标词汇      序号 1–3098
  课标增补词汇  去重版 6434 词，序号 3101–9534
                                              （原表 sheet「课标增补词汇」6720 条含 286 个重复词条，默认不用）
  ★ 增补表序号从 3101 起，用户说"1-100"时用 --by index 按第几个取；用户说"3101-3200"才按序号。
    默认 --by auto：区间能对上序号就按序号，对不上就按第几个。

输出 JSON（每条，与 words.json 同构，sen 等留空等填）
  seq / w / ipa / pos / defs[] / der[] / phrases[] / family[] / dict_note
  out_of_3100 / source_list / sen / zh / pat / hl / zhhl / img
"""
import argparse
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
SRC = os.path.join(ROOT, 'assets', 'sources')
sys.path.insert(0, HERE)

LIST_3100 = os.path.join(SRC, '课标词汇3100_含派生词.xlsx')
LIST_EXT = os.path.join(SRC, '课标增补词汇.xlsx')
EXT_SHEET = '去重版（来源合并）'

ALIAS = {
    '课标': '3100', '课标词汇': '3100', '3100': '3100', '3100_含派生词': '3100',
    '增补': 'ext', '课标增补': 'ext', '课标增补词汇': 'ext', 'ext': 'ext',
}


def parse_range(s):
    """'1-100' / '1,3,5' / '3101-3200' / '1-100,200' → [int,...]（保持升序去重）"""
    out = []
    for part in str(s).replace('，', ',').replace('—', '-').replace('–', '-').split(','):
        part = part.strip()
        if not part:
            continue
        m = re.match(r'^(\d+)\s*-\s*(\d+)$', part)
        if m:
            a, b = int(m.group(1)), int(m.group(2))
            if a > b:
                a, b = b, a
            out.extend(range(a, b + 1))
        elif part.isdigit():
            out.append(int(part))
        else:
            raise SystemExit(f'区间写错了：{part}（要 1-100 这种）')
    seen, res = set(), []
    for x in out:
        if x not in seen:
            seen.add(x)
            res.append(x)
    return res


def read_list(source):
    """→ [(序号, 词条, 来源)]，保持原表顺序（数据来自 assets/sources/vocab.db）"""
    import vocabdata as vd
    if source == '3100':
        return [(seq, w, kao) for seq, w, kao, _other in vd.list_3100()]
    return vd.list_ext()


def pick(rows, nums, how='auto'):
    seqs = {r[0] for r in rows if r[0] is not None}
    if how == 'auto':
        how = 'seq' if all(n in seqs for n in nums) else 'index'
    if how == 'seq':
        want = set(nums)
        got = [r for r in rows if r[0] in want]
        miss = sorted(want - {r[0] for r in got})
        if miss:
            print(f'! 序号不存在：{miss[:10]}{" …" if len(miss) > 10 else ""}', file=sys.stderr)
    else:
        got = [rows[n - 1] for n in nums if 1 <= n <= len(rows)]
        if len(got) < len(nums):
            print(f'! 超出范围：要 {len(nums)} 条，表里只有 {len(rows)} 条', file=sys.stderr)
    return got, how


def lookup(words, use_dict=True):
    from lookup_word import build
    return {e['w']: e for e in build(words, use_dict=use_dict)}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--source', default='课标', help='课标 / 增补（也认 3100 / ext）')
    ap.add_argument('--range', default='', help='1-100 / 3101-3200 / 1,5,9')
    ap.add_argument('--from-json', default='', help='只重排待确认清单：拿已写好例句的 JSON 重跑 review')
    ap.add_argument('--by', choices=['auto', 'seq', 'index'], default='auto')
    ap.add_argument('--out', default='', help='草稿 JSON，默认 data/batch_<source>_<range>.json')
    ap.add_argument('--review', default='', help='待确认 Markdown，默认与 --out 同名 .md')
    ap.add_argument('--no-dict', action='store_true', help='不查整词解说（快，但写画面时没依据）')
    ap.add_argument('--limit', type=int, default=0, help='只取前 N 条（调试用）')
    a = ap.parse_args()

    src = ALIAS.get(a.source.strip(), a.source.strip())
    if a.from_json:
        items = json.load(open(a.from_json, encoding='utf-8'))
        src = 'ext' if (items and items[0].get('source_list', '').startswith('课标增补')) else '3100'
        review = a.review or os.path.splitext(a.from_json)[0] + '_待确认.md'
        write_review(review, items, src, 'seq')
        print(f'✔ 待确认文本已重排 {len(items)} 条 → {review}')
        return 0

    if not a.range:
        raise SystemExit('缺 --range（如 1-100）')
    if src not in ('3100', 'ext'):
        raise SystemExit(f'--source 只认 课标 / 增补，收到 {a.source}')

    nums = parse_range(a.range)
    if a.limit:
        nums = nums[:a.limit]
    rows = read_list(src)
    picked, how = pick(rows, nums, a.by)

    words = [w.lower().rstrip('*') for _, w, _ in picked]   # 3100 表里 abandon* 的星号要去掉
    print(f'{src} 表共 {len(rows)} 条，按{"序号" if how == "seq" else "第几个"}取 {len(picked)} 条：'
          f'{words[0]} … {words[-1]}')
    got = lookup(words, use_dict=not a.no_dict)

    items, errs = [], []
    for (seq, w, origin), key in zip(picked, words):
        e = got.get(key) or {}
        if e.get('error'):
            errs.append((w, e['error']))
            continue
        pos = e.get('pos', '') or ' / '.join(
            dict.fromkeys(re.findall(r'\b(?:n|vt|vi|v|adj|adv|prep|conj|pron|num|int|aux)\.',
                                     ' '.join(e.get('defs') or []))))
        items.append({
            'seq': seq,
            'w': key,
            'ipa': e.get('ipa', ''),
            'pos': pos,
            'defs': e.get('defs', []),
            'der': e.get('der', []),
            'phrases': e.get('phrases', []),
            'family': e.get('family', []),
            'dict_note': (e.get('dict_note') or '')[:1200],
            'out_of_3100': e.get('out_of_3100', True),
            'source_list': '课标增补词汇' if src == 'ext' else '课标词汇3100',
            'origin': origin,
            'sen': '', 'zh': '', 'pat': '', 'hl': '', 'zhhl': '', 'img': '',
        })

    out = a.out or os.path.join('data', f'batch_{src}_{a.range.replace(",", "_")}.json')
    os.makedirs(os.path.dirname(os.path.abspath(out)) or '.', exist_ok=True)
    with open(out, 'w', encoding='utf-8') as f:
        json.dump(items, f, ensure_ascii=False, indent=1)

    review = a.review or os.path.splitext(out)[0] + '_待确认.md'
    write_review(review, items, src, how)

    print(f'✔ 草稿 {len(items)} 条 → {out}')
    print(f'✔ 待确认文本 → {review}')
    if errs:
        print(f'! {len(errs)} 条查不到词条（人工处理）：' + '、'.join(w for w, _ in errs[:10]))
    print('\n★ 下一步不是生图：把 review 交给用户，等"可以"再出图。')
    return 0 if items else 1


def write_review(path, items, src, how):
    name = '课标增补词汇' if src == 'ext' else '课标词汇 3100'
    lines = [f'# {name} · 待确认清单（{len(items)} 条，按{("序号" if how == "seq" else "第几个")}取）', '',
             '> 只交文本：词条 / 音标 / 词性 / 释义 / 例句 / 汉译。用户确认无误后才生图。', '',
             '| # | 序号 | 词条 | 音标 | 词性 | 释义 | 例句 | 汉译 |',
             '|---:|---:|---|---|---|---|---|---|']
    for i, w in enumerate(items, 1):
        defs = '；'.join(w['defs'])
        if len(defs) > 70:
            defs = defs[:68] + '…'
        cells = [str(i), str(w['seq'] or ''), f"**{w['w']}**" + ('★' if w['out_of_3100'] else ''),
                 w['ipa'], w['pos'].replace('|', '/'), defs,
                 w['sen'] or '（待写）', w['zh'] or '（待译）']
        lines.append('| ' + ' | '.join(c.replace('|', '\\|') for c in cells) + ' |')
    lines += ['', '---', '',
              '**确认口径**（用户逐条看这四件）：',
              '1. 词条对不对（拼写、序号）；',
              '2. 释义取哪一条（多义项的词只讲一个义项，其余列着不动）；',
              '3. 例句是否 8–18 词、骨架后挂后置成分、目标词加粗、除目标词外全在课标内；',
              '4. 汉译是否口语、是否点到加粗的中文。', '']
    with open(path, 'w', encoding='utf-8') as f:
        f.write('\n'.join(lines))


if __name__ == '__main__':
    sys.exit(main())
