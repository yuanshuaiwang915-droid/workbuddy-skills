# -*- coding: utf-8 -*-
"""从《高中译林版新教材词汇表（每页一单元）.docx》抽取本项目的单元词汇表词条。

输出 wordlist.json：
  { "必修一 Unit 1": [ {"w":"potential","ipa":"pəˈtenʃl","body":"n. 潜力；可能性 adj. 潜在的，可能的","star":false}, ... ] }

规则：
  - 单元标题行形如「必修一Unit 1」「必修三Unit 2」「选择性必修一Unit 4」（`·` 与空格先归一）；
  - 词条首行 = 英文词（可含 ipa、可带 * 超纲标记、可为短语）；
  - 续行 = 以词性标记开头（n./vt./adj./…）或以 /音标/ 开头 → 并入上一条；
  - 去掉行尾教材页码「(12)」。

★ 新增单元只需在 UNIT_MAP 里加一行；`语音错误` 的占位键不要动顺序（顺序决定 audio_w/u{i}_{n}.mp3 的编号）。
"""
import re, json, sys, os

DOCX = sys.argv[1] if len(sys.argv) > 1 else '/Users/sunsanwu/Documents/高中译林版新教材词汇表（每页一单元）.docx'
OUT = sys.argv[2] if len(sys.argv) > 2 else os.path.join(os.getcwd(), 'wordlist.json')

UNIT_MAP = {
    '必修一Unit1': '必修一 Unit 1',
    '必修一Unit2': '必修一 Unit 2',
    '必修三Unit1': '必修三 Unit 1',
    '必修三Unit2': '必修三 Unit 2',
    '选择性必修一Unit1': '选择性必修·第一册 Unit 1',
    '选择性必修一Unit2': '选择性必修·第一册 Unit 2',
    '选择性必修一Unit4': '选择性必修·第一册 Unit 4',
}
POS_HEAD = re.compile(r'^(?:n|v|vt|vi|adj|adv|prep|pron|conj|num|int|art|aux|abbr|pl)\.')
POS_STOP = re.compile(r'\b(?:n|v|vt|vi|adj|adv|prep|pron|conj|num|int|art|aux|abbr|pl)\.')
CN_OR_FULL = re.compile(r'[\u4e00-\u9fff（]')


def head_cut(line):
    """词头 = 行首切到「词性标记 / 中文 / 全角括号」之前。

    旧版用的是一张手写功能词白名单，且 `\\s+for` 没有词边界，
    会把 look **for**ward to 切成「look for」、take **a**dvantage 切成「take a」——
    实测 23 条词头被截断。这里改为按「释义从哪里开始」反推词头，与白名单彻底解耦。
    """
    cut = len(line)
    m = POS_STOP.search(line)
    if m:
        cut = m.start()
    m2 = CN_OR_FULL.search(line[:cut])
    if m2:
        cut = m2.start()
    return line[:cut]


MARK = re.compile(r'\s*\(([^)]*)\)')
MARK_BAD = re.compile(r'[A-Z\u4e00-\u9fff，、；：（）]')


def strip_marks(s):
    """丢掉变形/异体标注括注：`shoot (shot, shot)`、`chilli (AmE chili)`；
    但保留纯小写的语法补语：`get down to (doing) sth`、`see eye to eye with sb (on sth)`。"""
    return MARK.sub(lambda m: '' if MARK_BAD.search(m.group(1)) else m.group(0), s)


def cut_head(line):
    """切出 (词头, 剩余释义)；词头尾部若挂着一个未配对的括号，还给释义。"""
    raw = head_cut(line).rstrip()
    m = re.search(r'[(（]\s*$', raw)
    cut = m.start() if m else len(raw)
    word = re.sub(r'\s+', ' ', strip_marks(raw[:cut])).strip(' ,，')
    return word, line[cut:].strip()


def split_entry(line):
    """一行 → (star, word, ipa, rest)"""
    line = line.strip()
    star = line.startswith('*')
    if star:
        line = line[1:].strip()
    ipa = ''
    m = re.search(r'/([^/]{1,40})/', line)
    # 音标只在「行首、且前面没有中文」时才算词条的注音；
    # 否则是行内另一个读音（如 graduate vi. & vt. 毕业 /ˈɡrædʒuət/ n. 毕业生）
    if m and m.start() <= 40 and not CN_OR_FULL.search(line[:m.start()]):
        ipa = m.group(1).strip()
        head = line[:m.start()].rstrip()
        # 音标后面若还跟着英文（due /djuː/ **to**由于、get rid/rɪd/**of**摆脱），
        # 那仍是词头的一部分，不能丢
        w2, rest = cut_head(line[m.end():].strip())
        word = (head + ' ' + w2).strip() if w2 else head
    else:
        word, rest = cut_head(line)
    return star, word, ipa, rest


def paras(path):
    import zipfile
    with zipfile.ZipFile(path) as z:
        x = z.read('word/document.xml').decode('utf-8')
    out = []
    for p in re.findall(r'<w:p[ >].*?</w:p>', x, re.S):
        t = ''.join(re.findall(r'<w:t[^>]*>(.*?)</w:t>', p, re.S))
        t = re.sub(r'<[^>]+>', '', t).replace('&amp;', '&').replace('&lt;', '<').replace('&gt;', '>')
        t = t.replace('\u00a0', ' ').strip()
        if t:
            out.append(t)
    return out

def norm(s):
    return re.sub(r'[\s·.]', '', s)

def fix_paren(s):
    """教材原件偶有括号不配对（如 `n.攻击的）目标` 少了左括号）。
    以「义段（按；切）」为单位：段内出现多余的右括号，就在该段词性标记之后补左括号；
    全串仍有多余的左括号，则删掉未配对的那个。配对括号跨义段时不动。"""
    if s.count('（') == s.count('）'):
        return s
    segs = re.split(r'(?<=[；;])', s)
    bal, fixed = 0, []
    for seg in segs:
        sb = seg.count('（') - seg.count('）')
        if bal == 0 and sb < 0:                    # 本段有孤立右括号
            n = -sb
            m = re.match(r'^\s*(?:(?:n|v|vt|vi|adj|adv|prep|pron|conj|num|int|art|aux|abbr)\.'
                         r'\s*&?\s*(?:(?:n|v|vt|vi|adj|adv)\.\s*)?)', seg)
            seg = (m.group(0) + '（' * n + seg[m.end():]) if m else ('（' * n + seg)
            sb = 0
        bal += sb
        fixed.append(seg)
    s = ''.join(fixed)
    if s.count('（') > s.count('）'):               # 还有孤立左括号 → 删未配对的那个
        need = s.count('（') - s.count('）')
        out, stack = [], []
        for ch in s:
            if ch == '（':
                stack.append(len(out))
            out.append(ch)
        for pos in reversed(stack[-need:]):
            del out[pos]
        s = ''.join(out)
    return s


def clean_tail(s):
    for _ in range(2):
        s = re.sub(r'\s*[（(]\s*\d+\s*[）)]\s*$', '', s)   # 结尾页码（全角/半角、中间带空格都算）
    s = re.sub(r'[ \t]+([，。；、）】：])', r'\1', s)       # 中文标点前不该有空格（源文件偶发）
    s = re.sub(r'(?<=[\u4e00-\u9fff])[ \t]+(?=[\u4e00-\u9fff])', '', s)  # 汉字之间不该有空格
    return re.sub(r'\s+', ' ', s).strip()

def main():
    ps = paras(DOCX)
    units = {}
    cur = None
    book = ''
    for p in ps:
        np = norm(p)
        if re.search(r'Unit\d+$', np, re.I):          # 单元标题（其余单元一律跳出，别串行）
            cur = UNIT_MAP.get(np)
            if cur:
                units.setdefault(cur, [])
            continue
        if re.match(r'^必修[·]?第[一二三四]册$', np) or re.match(r'^选择性必修[·]?第[一二三四]册$', np):
            book = np
            cur = None
            continue
        if np.startswith('Wordlist') or np.startswith('说明：'):
            continue
        if not cur:
            continue
        line = clean_tail(p)
        if not line:
            continue
        head = line.lstrip('*').strip()
        is_cont = bool(POS_HEAD.match(head)) or head.startswith('/')
        if is_cont and units[cur]:
            units[cur][-1]['body'] = (units[cur][-1]['body'] + ' ' + fix_paren(line)).strip()
        else:
            star, w, ipa, rest = split_entry(line)
            if not w:
                continue
            units[cur].append({'w': w, 'ipa': ipa, 'body': fix_paren(rest).strip(), 'star': star})
    for u, items in units.items():
        for it in items:
            it['body'] = re.sub(r'\s+', ' ', it['body']).strip()
    json.dump(units, open(OUT, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print('写出', OUT)
    for u, items in units.items():
        print(f'  {u}: {len(items)} 条')
    return units

if __name__ == '__main__':
    u = main()
    for k, v in list(u.items())[:2]:
        print('===', k)
        for it in v[:12]:
            print('   ', it)
