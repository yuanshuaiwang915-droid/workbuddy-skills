# -*- coding: utf-8 -*-
"""例句自检：目标词在不在 / 词数 / 有没有挂后置短语 / 加粗词对不对 / 可能超纲的词。

用法
  python3 check_sent.py data/words.json
  python3 check_sent.py data/words.json --strict     # WARN 也当失败

判据（对应 references/sentence.md 的六条规矩）
  1. sen 含目标词（原形或屈折）            FAIL
  2. 词数 8–18                            FAIL（<8 空壳，>18 塞了两个场景）
  3. 骨架后挂后置成分（介词/不定式/by/without…）  FAIL
  4. hl 在句中出现（否则页面加粗落空）      FAIL
  5. zhhl 在中文里出现                     WARN
  6. 逐词比对 3100 词表，找不到的列出来     WARN（目标词本身、专有名词、数字不计）
"""
import argparse, json, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
XL = os.path.join(ROOT, 'assets', 'sources', '课标词汇3100_含派生词.xlsx')
DOCX = os.path.join(ROOT, 'assets', 'sources', '口袋书3098_短语版.docx')

LATE = re.compile(r'\b(to|of|in|on|at|by|with|without|for|from|about|into|onto|through|'
                  r'over|under|against|across|around|after|before|during|like|as)\b', re.I)
STOP = set('a an the his her their our my your its this that these those he she it they we i you'.split())
IRREG = {'has': 'have', 'had': 'have', 'is': 'be', 'am': 'be', 'are': 'be', 'was': 'be', 'were': 'be',
         'been': 'be', 'went': 'go', 'gone': 'go', 'did': 'do', 'done': 'do', 'made': 'make',
         'took': 'take', 'taken': 'take', 'gave': 'give', 'given': 'give', 'got': 'get',
         'kept': 'keep', 'held': 'hold', 'threw': 'throw', 'thrown': 'throw', 'caught': 'catch',
         'sat': 'sit', 'stood': 'stand', 'ran': 'run', 'came': 'come', 'saw': 'see', 'seen': 'see'}
NUM = set('one two three four five six seven eight nine ten eleven twelve twenty thirty '
          'hundred thousand million first second third'.split())
# 词表本身漏收的高频基础词（have/be 这类）与常见不规则形态，避免误报
BASIC = set('have be do go say get make take see come know give think look want use find tell ask work '
            'seem feel try leave call need mean keep let begin put help talk turn start show play run '
            'move live believe hold bring happen write sit stand lose pay meet learn send build '
            'understand stay fall cut reach kill remain wear win buy sell eat drink sleep speak read '
            'hear listen watch open close carry drop throw catch push pull walk jump climb break fix '
            'teddy juggle rubbish bin okay ok yes no not very too also just only'.split())


def headwords():
    """词库里的课标词 + 口袋书词头（判超纲用）"""
    import vocabdata as vd
    s = set(vd.set_3100())
    s |= set(vd.pocket_all().keys())
    return s


def stems(tok):
    t = tok.lower()
    out = {t}
    if t in IRREG:
        out.add(IRREG[t])
    for suf, rep in (('ies', 'y'), ('ied', 'y'), ('ing', ''), ('ing', 'e'), ('ed', ''), ('ed', 'e'),
                     ('es', ''), ('s', ''), ('er', ''), ('est', ''), ('ly', '')):
        if t.endswith(suf) and len(t) > len(suf) + 2:
            out.add(t[:-len(suf)] + rep)
    if len(t) > 3 and t[-1] == t[-2]:
        out.add(t[:-1])
    return out


def check(path, strict=False):
    words = json.load(open(path, encoding='utf-8'))
    words = [w for w in words if not w.get('error')]
    vocab = headwords()
    rows, bad = [], 0
    for w in words:
        sen = (w.get('sen') or '').strip()
        zh = (w.get('zh') or '').strip()
        items = []
        toks = re.findall(r"[A-Za-z][A-Za-z'-]*", sen)
        n = len(toks)

        def add(level, key, msg):
            items.append((level, key, msg))

        base = w['w'].lower()
        if not sen:
            add('FAIL', 'sen', '句子是空的')
        else:
            if not any(base in t.lower() for t in toks):
                add('FAIL', 'word', f'句中没有 {base}（原形或屈折）')
            add('PASS' if 8 <= n <= 18 else 'FAIL', 'len',
                f'{n} 词' + ('' if 8 <= n <= 18 else '（要 8–18）'))
            body = ' '.join(toks[2:])                       # 跳过主语谓语，找后面的后置成分
            m = LATE.search(body)
            add('PASS' if m else 'FAIL', 'late',
                f'挂到了 {m.group(1)}' if m else '骨架后没挂后置成分（to do / of / in / by / without…）')
            hl = (w.get('hl') or base)
            add('PASS' if hl.lower() in sen.lower() else 'FAIL', 'hl',
                f'加粗词 {hl} 在句中' if hl.lower() in sen.lower() else f'加粗词 {hl} 不在句里')
            zhhl = w.get('zhhl')
            if zhhl:
                add('PASS' if zhhl in zh else 'WARN', 'zhhl',
                    f'中文加粗 {zhhl} 命中' if zhhl in zh else f'中文里没有「{zhhl}」，中文加粗会落空')
            self_forms = stems(base) | {base}      # 目标词本身（含屈折）不算超纲
            unk = sorted({t for t in toks if t.lower() not in STOP and t.lower() not in NUM
                          and not (stems(t) & (vocab | BASIC))
                          and not (stems(t) & self_forms)})
            add('PASS' if not unk else 'WARN', 'vocab',
                '用词都在 3100 内' if not unk else '词表外（人工确认）：' + '、'.join(unk))
            add('PASS' if zh else 'WARN', 'zh', '有中文译文' if zh else '缺中文译文')

        ok = not any(l == 'FAIL' for l, _, _ in items) and not (strict and any(l == 'WARN' for l, _, _ in items))
        bad += 0 if ok else 1
        rows.append((w['w'], sen, items, ok))

    for name, sen, items, ok in rows:
        print(f"\n{'✔' if ok else '✘'} {name}: {sen}")
        for l, k, msg in items:
            mark = {'PASS': '·', 'WARN': '!', 'FAIL': '✘'}[l]
            print(f"   {mark} [{k}] {msg}")
    print(f"\n{len(rows)} 词，{len(rows) - bad} 过，{bad} 个需处理")
    return 0 if bad == 0 else 1


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('json')
    ap.add_argument('--strict', action='store_true')
    a = ap.parse_args()
    sys.exit(check(a.json, a.strict))
