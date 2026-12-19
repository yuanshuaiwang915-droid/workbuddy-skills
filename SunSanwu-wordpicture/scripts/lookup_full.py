# -*- coding: utf-8 -*-
"""高阶英汉词典：把一个词的**全部词性、全部义项、全部短语、派生、辨异**取出来。

用途：课标 3100 之外的词（超纲词），从这本词典选词义成图；释义要全，不能只取第一条。

源数据（已收进 assets/sources/vocab.db，可 --dict 指到旧 xlsx）：
  高阶英汉词典
  10 列：序号 / 词条 / 音标 / 词性 / 类别(义项·短语·派生·辨异) / 号(①②) /
        义项·短语·派生词 / 英文释义 / 汉语释义 / 例证(英／中)
  词条只在首行出现（需向下填充）；词性只在该词性首行出现（同样向下填充）。

用法
  python3 lookup_full.py abandon
  python3 lookup_full.py abandon ability --json out.json
  python3 lookup_full.py abandon --brief        # 每义项一行，便于塞进 prompt

输出结构
  w / ipa / pos[] / senses[{pos,num,en,zh}] / phrases[{en,en_def,zh}]
  / ders[{pos,w,zh}] / notes[] / in_list(bool)
"""
import argparse, json, os, re, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import vocabdata as vd

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
SRC = os.path.join(ROOT, 'assets', 'sources')
DICT = os.path.join(SRC, '高阶英汉词典35.xlsx')
EXCEL = os.path.join(SRC, '课标词汇3100_含派生词.xlsx')

# 这本词典的音标是旧式转写（Symbol 字体替换），原文不便直接上屏：
#   ′ 重音 → ˈ ；ǝ → ə ；⨜ → ʃ ；U+E649 → ɒ ；大写 I → ɪ
IPA_MAP = {'\u2032': '\u02c8', '\u01dd': '\u0259', '\u2a1c': '\u0283',
           '\ue649': '\u0252', 'I': '\u026a', '\u0261': 'g'}


def fix_ipa(s):
    """旧式音标 → 标准 IPA（粗略但可用）。只要识别不出的私有区字符，就退原文。"""
    out = []
    for ch in s:
        out.append(IPA_MAP.get(ch, ch))
    t = ''.join(out)
    return '' if any(0xE000 <= ord(c) <= 0xF8FF for c in t) else t


POS_SET = {'n.', 'vt.', 'vi.', 'v.', 'adj.', 'adv.', 'prep.', 'conj.', 'pron.',
           'art.', 'num.', 'int.', 'aux.', 'abbr.', 'det.'}


def clean(t):
    """折叠空白，去掉词典里用来对齐的制表与连续空格。"""
    t = (t or '').replace('\u3000', ' ')
    t = re.sub(r'[ \t\u00a0]+', ' ', t)
    t = re.sub(r'\s*\n\s*', ' ', t)
    return t.strip()


def load_list(path=None):
    """课标 3100 词表（已去星号），用于判断是否超纲"""
    return vd.set_3100(legacy=path)


def parse(xlsx_path, words, raw_ipa=False):
    """一次取全部目标词的完整词条（xlsx_path 为空则读词库）"""
    wanted = [w.strip().lower() for w in words]
    return vd.dict_words(wanted, legacy=xlsx_path, raw_ipa=raw_ipa)


def build(words, dictx=None, raw_ipa=False):
    voc = load_list()
    got = parse(dictx, words, raw_ipa=raw_ipa)
    res = []
    for w in words:
        k = w.strip().lower()
        e = got.get(k) or {'w': k, 'ipa': '', 'pos': [], 'senses': [],
                           'phrases': [], 'ders': [], 'notes': []}
        e['in_list'] = k in voc
        if not (e['senses'] or e['phrases']):
            e['error'] = '高阶词典里没有这个词（检查拼写；词组请查其中心词）'
        res.append(e)
    return res


def show(items, brief=False):
    for e in items:
        if e.get('error'):
            print(f"✘ {e['w']}: {e['error']}")
            continue
        flag = '课标内' if e['in_list'] else '★超纲'
        print(f"\n=== {e['w']}  {e['ipa']}  {' / '.join(e['pos'])}  [{flag}]")
        if brief:
            for s in e['senses']:
                print(f"  {s['pos']:5}{s['num']:3} {s['zh']}  |{s['en'][:56]}")
            for p in e['phrases']:
                print(f"  短语   {p['en']}  {p['zh']}")
            continue
        last = None
        for s in e['senses']:
            if s['pos'] != last:
                print(f"  [{s['pos'] or '—'}]")
                last = s['pos']
            print(f"    {s['num'] or '·'} {s['zh']}")
            if s['en']:
                print(f"        {s['en']}")
        if e['phrases']:
            print('  短语：')
            for p in e['phrases']:
                print(f"    {p['en']}  {p['zh']}" + (f"   ({p['en_def']})" if p['en_def'] else ''))
        if e['ders']:
            print('  派生：' + ' ｜ '.join(f"{d['w']}({d['pos']}) {d['zh']}".strip() for d in e['ders']))
        if e['notes']:
            print('  辨异：' + ' ／ '.join(e['notes']))


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('words', nargs='+')
    ap.add_argument('--json', help='落 JSON')
    ap.add_argument('--dict', help='换高阶词典 xlsx')
    ap.add_argument('--brief', action='store_true', help='每义项一行的紧凑输出')
    ap.add_argument('--raw-ipa', action='store_true', help='音标保留词典旧式原样，不做 IPA 规范化')
    a = ap.parse_args()
    items = build(a.words, dictx=a.dict, raw_ipa=a.raw_ipa)
    show(items, brief=a.brief)
    if a.json:
        open(a.json, 'w', encoding='utf-8').write(json.dumps(items, ensure_ascii=False, indent=2) + '\n')
        print(f'\n-> {a.json}')
    sys.exit(1 if any(i.get('error') for i in items) else 0)
