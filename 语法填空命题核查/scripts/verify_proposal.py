# -*- coding: utf-8 -*-
"""语法填空成卷自检（命题五道门禁中的后三道）

门禁 1（丢字率）与门禁 2（双表词表核查）由 kebiao_vocab_check.py 负责；
本脚本负责：

  门禁 3 · 词数          —— ★ 2026-09-23 晚用户放宽：**180—240**（原 200—210），不计空位与提示词
  门禁 4 · 只删不改      —— 答案回填后，语篇必须是基准稿的「词序子序列」（0 处替换/改写）
                            ★ 默认基准稿 = 原文 original.txt；
                            ★ 若本卷经用户授权「为加难加工原文」，把 --original 指向**加工稿 edited.txt**，
                              并必须附「加工台账」逐处登记（见 skill 铁律 41）。
  门禁 4b · 贴合度       —— ★ 2026-09-23 追加：门禁 4 是「子序列」判定，**挖空稿中间整段漏抄仍会 PASS**
                           （真实事故：02b 漏抄 3 句共 34 词，门禁 4 全绿）。本关用 difflib 对齐，
                           报出「基准稿中未采用的词数」，并把**连续 ≥8 词的整段跳过**当作漏抄嫌疑显形。
                           有意节选（只挑部分段落命题）时，只要台账/说明交代过即可接受。
  门禁 5 · 命题铁律      —— 7:3、相邻两空不同考点、同一句最多两空、单句最多两空

用法：
  python verify_proposal.py --passage passage.txt --original original.txt \
      --answers but,where,carrying,Despite,"have been consumed",traditional,rooted,found,presentation,parts \
      --cats 并列连词,从句引导词,非谓语,介词,谓语,词性转换,非谓语,谓语,词性转换,名词复数

  # 用了加工授权时：
  python verify_proposal.py --passage passage.txt --original edited.txt --edited ...

passage.txt ：含 `___1___` 空位与 `(word)` 提示词的语篇文本
original.txt：原文全文（逐字照录）
edited.txt  ：加工后的基准稿（改动处须在台账里逐条登记）
"""
import re, sys, argparse

PUNCT = ".,;:!?\"'()—–-"


def toks(s):
    return [t.lower().strip(PUNCT) for t in re.findall(r"[A-Za-z0-9][A-Za-z0-9'\-\.]*", s) if t.strip(PUNCT)]


def wc_toks(s):
    """与 kebiao_vocab_check.py 完全一致的词数口径：
    只认以字母开头的词（因此 24-year-old 记 1 次、10 之类的纯数词不计），且排除全大写。"""
    return [t for t in re.findall(r"[A-Za-z][A-Za-z'\-]*", s) if not t.isupper()]


def load(p):
    return open(p, encoding='utf-8').read()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--passage', required=True)
    ap.add_argument('--original', required=True)
    ap.add_argument('--answers', required=True, help='按空号顺序，逗号分隔；含逗号/空格的答案用引号')
    ap.add_argument('--cats', required=True, help='按空号顺序的考点标签，逗号分隔')
    ap.add_argument('--word-min', type=int, default=180)
    ap.add_argument('--word-max', type=int, default=240)
    ap.add_argument('--dirs', help='（可选）按空号顺序的"方向"标签，如 形,名,副,被动,主动,定从 …；'
                                   '用于判定"相邻同大类"是否可接受（同大类不同方向＝允许，实测 11.9%）')
    ap.add_argument('--edited', action='store_true',
                    help='本卷经授权加工过原文（--original 传加工稿 edited.txt）；判定同子序列，另提示核台账')
    a = ap.parse_args()

    import csv, io
    ans = next(csv.reader(io.StringIO(a.answers), skipinitialspace=True))
    cats = next(csv.reader(io.StringIO(a.cats), skipinitialspace=True))
    pas = load(a.passage)
    orig = load(a.original)

    # ---- 空位与提示词统计 ----
    marks = re.findall(r'___(\d+)___', pas)
    n_blank = len(set(marks))
    n_prompt = len(re.findall(r'\([a-z]+\)', pas))
    # ★ 分句须尊重段落边界：只按 [.!?"] 切会把以冒号结尾的段末句与下一段首句连成一句，
    #   造成"三空同句"误报（2026-09-24 译林选必1 08b 踩到）。
    _pas = re.sub(r'___(\d+)___', r' ___\1___ ', pas)
    bodies = []
    for para in re.split(r'\n\s*\n', _pas):
        for s in re.split(r'(?<=[.!?"])\s+', para):
            s = re.sub(r'\s*\([a-z]+\)', '', s.strip())
            if s.strip():
                bodies.append(s)

    # ---- 门禁 3 词数 ----
    # 先把空位标记与提示词都换成空格，再分词（否则 ___1___ 里的数字会被当成一个词）
    body = re.sub(r'\([a-z]+\)', ' ', re.sub(r'___\d+___', ' ', pas))
    wc = len(wc_toks(body))
    ok3 = a.word_min <= wc <= a.word_max
    print('【门禁 3 · 词数】')
    print(f'   {wc} 词（不计空位与提示词，口径同 kebiao_vocab_check.py）｜目标 {a.word_min}—{a.word_max}　'
          + ('PASS ✅' if ok3 else 'FAIL ✗ 需压缩/加料'))

    # ---- 门禁 4 只删不改（词序子序列） ----
    filled = re.sub(r'___(\d+)___', lambda m: ' ' + ans[int(m.group(1)) - 1] + ' ', pas)
    filled = re.sub(r'\s*\([a-z]+\)', '', filled)
    C, O = toks(filled), toks(orig)
    i = j = 0
    while i < len(O) and j < len(C):
        if O[i] == C[j]:
            j += 1
        i += 1
    ok4 = (j == len(C))
    base = '加工稿（授权加工）' if a.edited else '原文'
    print(f'【门禁 4 · 只删不改】　基准稿＝{base}')
    print(f'   {base} {len(O)} 词｜回填后语篇 {len(C)} 词｜匹配 {j}　'
          + ('PASS ✅ 全篇逐词按序可查，0 处替换' if ok4 else f'FAIL ✗ 首个不匹配：{C[j]}'))
    if a.edited:
        print('   ⚠️ 本卷声明使用「加工授权」：门禁 4 只保证「回填后 == 加工稿」；'
              '还须另行核对「加工稿 vs 原文」的差异是否与台账逐处一致、语义未变。')
    if not ok4:
        print('   上下文：', C[max(0, j - 6):j + 5])

    # ---- 门禁 4b 回填后与基准稿的「贴合度」（子序列判定查不出的整段漏抄） ----
    # ★ 2026-09-23 追加：门禁 4 只要求「回填后是基准稿的子序列」，因此挖空稿**中间整段漏抄**
    #   仍会 PASS（真实事故：02b 漏抄 3 句共 34 词，门禁 4 全绿，靠逐字符比对才发现）。
    #   这里按 difflib 对齐，报出「未采用字数」与被整段跳过的文本，供人工确认是否有意节选。
    import difflib
    seq = difflib.SequenceMatcher(None, C, O, autojunk=False)
    # 注意方向：序列对是 (回填后, 基准稿)，则「基准稿有、回填后没有」＝ insert（相对第一序列）
    skipped = [(j1, j2) for tag, i1, i2, j1, j2 in seq.get_opcodes() if tag == 'insert']
    n_skip = sum(b - a for a, b in skipped)
    if len(C) == len(O) and not skipped:
        print('   门禁 4b 回填后与基准稿：逐词完全一致 ✅')
    else:
        print(f'   门禁 4b 回填后与基准稿：基准稿 {len(O)} 词中未采用 {n_skip} 词'
              + ('（有意节选可接受，但须与台账/说明一致）' if n_skip else ''))
        for a_, b_ in skipped:
            if b_ - a_ >= 8:      # 连续 ≥8 词的整段跳过＝漏抄嫌疑，必须显形
                print(f'      ⚠️ 疑似漏抄 {b_ - a_} 词：{" ".join(O[a_:b_])[:120]}')

    # ---- 门禁 5 命题铁律 ----
    print('【门禁 5 · 命题铁律】')
    dirs = None
    if a.dirs:
        dirs = next(csv.reader(io.StringIO(a.dirs), skipinitialspace=True))
        if len(dirs) != len(cats):
            print('   ⚠️ --dirs 与 --cats 个数不一致，按"未提供方向"处理')
            dirs = None
    # 7:3 与 6:4 均合法（实测 6.43:3.57，49% 的篇为 6:4）
    pair = (n_prompt, n_blank - n_prompt)
    ok7 = pair in ((7, 3), (6, 4))
    tag7 = 'PASS ✅' if pair == (7, 3) else ('PASS ✅（6:4，实测 49% 的篇如此）' if ok7 else 'FAIL ✗')
    print(f'   有提示 : 无提示 = {pair[0]} : {pair[1]}　' + tag7)
    # 相邻同大类：同名不同向＝允许（实测 11.9%），同名同向＝FAIL，无方向信息＝⚠️ 待人工确认
    adj_fail, adj_warn = [], []
    for k in range(len(cats) - 1):
        if cats[k] == cats[k + 1]:
            if dirs:
                (adj_warn if dirs[k] != dirs[k + 1] else adj_fail).append((k + 1, cats[k], dirs[k], dirs[k + 1]))
            else:
                adj_warn.append((k + 1, cats[k], '?', '?'))
    if not adj_fail and not adj_warn:
        print('   相邻两空同考点：无　PASS ✅')
    else:
        for it in adj_fail:
            print(f'   相邻两空同考点：FAIL ✗ 第 {it[0]}/{it[0]+1} 空同为「{it[1]}」且方向相同（{it[2]}／{it[3]}）')
        for it in adj_warn:
            print(f'   相邻两空同大类：⚠️ 第 {it[0]}/{it[0]+1} 空同为「{it[1]}」'
                  + (f'，但方向不同（{it[2]}／{it[3]}）→ 允许（实测 11.9%）' if dirs else '，方向未知 → 请补 --dirs 或用解析复核'))
    # 逐句空数
    per = {k + 1: len(re.findall(r'___\d+___', s)) for k, s in enumerate(bodies)}
    hot = {k: v for k, v in per.items() if v >= 2}
    over = {k: v for k, v in per.items() if v >= 3}
    print(f'   含空句子：{hot if hot else "每句 1 空"}　'
          + ('PASS ✅' if not over else f'FAIL ✗ 三空同句：{over}'))
    sent_fail = []
    if hot:
        for k, v in hot.items():
            idx = [int(x) - 1 for x in re.findall(r'___(\d+)___', bodies[k - 1])]
            cs = [cats[i] for i in idx]
            if len(set(cs)) == v:
                print(f'      句 {k}：{cs}　（不同考点 PASS ✅）')
                continue
            # 句内出现同大类：看"方向"——同大类不同方向可接受（实测 11.9%），同名同向才 FAIL
            pairs = [(l, m) for l in range(v) for m in range(l + 1, v) if cs[l] == cs[m]]
            if dirs:
                same_dir = [(cs[l], dirs[idx[l]], dirs[idx[m]], k) for l, m in pairs
                            if dirs[idx[l]] == dirs[idx[m]]]
                ds_all = [dirs[i] for i in idx]
                if same_dir:
                    print(f'      句 {k}：{cs}（方向 {ds_all}）　FAIL ✗ 同句同大类且方向相同')
                    sent_fail.append(k)
                else:
                    print(f'      句 {k}：{cs}（方向 {ds_all}）　⚠️ 同大类不同方向 → 允许（实测 11.9%）')
            else:
                print(f'      句 {k}：{cs}　⚠️ 同大类，方向未知 → 请补 --dirs 或用解析复核')

    bad = (not ok3) or (not ok4) or (not ok7) or bool(adj_fail) or bool(over) or bool(sent_fail)
    print('\n总判定：' + ('全部 PASS ✅' if not bad else '存在 FAIL ✗'))
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main())
