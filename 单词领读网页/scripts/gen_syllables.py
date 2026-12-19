#!/usr/bin/env python3
"""词表 → syl.json（音节划分表），供 build_web.py 的「彩色音节 + 带圈序号」用。

用法：
    python3 gen_syllables.py wordlist.json syl.json            # 全部单元
    python3 gen_syllables.py wordlist.json syl.json "必修一 Unit 1"  # 只处理某单元

产出格式：{"词头": ["po","ten","tial"], ...}
硬约束：
  · 值拼回去必须和词头**一字不差**（脚本末尾断言，不等就报错退出）；
  · 短语（词头含空格）**不入表**，页面据此整体显示、不切块不编号；
  · 单音节词给长度为 1 的数组（页面识别到 length<2 就整词显示、不加圈号）。

两个数据来源，按优先级：
  1. `syllables_db.json` —— **人工核对过**的累积词库（先用现成的，再往上加）；
  2. 规则算法 —— 只做**初稿**，跑完必须人工过一遍（脚本会把自动切分的词单独列出来）。
     ★ 英语断音节依赖重音，纯规则做不到 100%：river/never 这类「短元音+单辅音」
       标准词典断成 riv·er，算法会给 ri-ver。教学稿一定逐词看一遍再定稿。
"""
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
DBF = os.path.join(HERE, 'syllables_db.json')

VOWELS = 'aeiou'
# 可作**音节首**的辅音簇（digraph + onset blend）；注意 ng/ck/dg/gh 只能做韵尾，不在此列
ONSET2 = {'th', 'sh', 'ch', 'ph', 'wh', 'qu',
          'bl', 'br', 'cl', 'cr', 'dr', 'fl', 'fr', 'gl', 'gr', 'pl', 'pr',
          'sc', 'sk', 'sl', 'sm', 'sn', 'sp', 'st', 'sw', 'tr', 'tw', 'kn', 'wr'}
ONSET3 = {'thr', 'shr', 'spr', 'str', 'scr', 'spl', 'squ', 'sch'}
# 夹在两元音之间时优先归前一音节（做韵尾）的单个辅音
CODA_ONLY = {'x', 'y', 'w'}


def _vowel_flags(w):
    """逐字母标元音。y 的处理：词首、或前邻元音（构成 play/boy 这类）时算辅音。"""
    n = len(w)
    isv = [False] * n
    for i, ch in enumerate(w):
        if ch in VOWELS:
            isv[i] = True
        elif ch == 'y':
            isv[i] = i > 0 and not isv[i - 1] and (i == n - 1 or w[i + 1] not in VOWELS + 'y')
    return isv


def split_word(w):
    """规则切分。返回音节列表；无法可靠处理时返回 None（交给人工）。"""
    lw = w.lower()
    if not re.fullmatch(r"[a-z']+", lw) or len(lw) < 3:
        return [w] if len(lw) >= 1 else None

    body, tail = lw, ''
    # 词尾 -le：辅音 + le 自成一个音节（ta·ble / mar·ble / sim·ple）
    if lw.endswith('le') and len(lw) >= 4 and lw[-3] not in VOWELS:
        body, tail = lw[:-3], lw[-3:]

    # 词尾不发音的 e（make / these / style）不单独成节
    silent_e = False
    if len(body) > 3 and body.endswith('e') and not body.endswith(('ee', 'oe', 'ye', 'ie')):
        silent_e = True

    probe = body[:-1] if silent_e else body
    isv = _vowel_flags(probe)

    groups = []
    i = 0
    n = len(probe)
    while i < n:
        if isv[i]:
            j = i
            while j + 1 < n and isv[j + 1]:
                j += 1
            groups.append((i, j))
            i = j + 1
        else:
            i += 1

    if len(groups) <= 1 and not tail:
        return [w]                      # 单音节：整词，不切（table 这类靠 tail 另算）

    cuts = []
    for k in range(len(groups) - 1):
        a_end = groups[k][1] + 1        # 前一元音组结束后的位置
        b_start = groups[k + 1][0]      # 后一元音组起点
        mid = probe[a_end:b_start]
        # ★ 切点语义：切在 a_end ＝ 中间的辅音**归后**（op·por 的 p、o·pen 的 p）
        #              切在 b_start ＝ 中间的辅音**归前**（riv·er 的 v 留前，x 永远归前）
        if mid == '':
            cuts.append(a_end)          # 元音相邻（hiatus）：cre·ate
        elif len(mid) == 1:
            cuts.append(b_start if mid in CODA_ONLY else a_end)    # 单辅音一般归后（o·pen）
        elif len(mid) == 2:
            cuts.append(a_end if mid in ONSET2 else a_end + 1)     # digraph 整体归后（tea·cher）
        else:
            head = mid[:3]
            cuts.append(a_end if head in ONSET3 else a_end + 1)    # in·struct / ex·tra

    parts, prev = [], 0
    for c in cuts:
        parts.append(w[prev:c])
        prev = c
    parts.append(w[prev:len(probe)])
    parts = [p for p in parts if p]
    parts = _fix_onsets(parts)          # 先修音节首（-le 那节不参与，否则 litt·le 被改成 litt/le）
    if tail:                            # -le 情形：tail 自成一节（ta·ble / lit·tle）
        parts.append(tail)
    else:                               # 词尾不发音的 e 挂到最后一节（mak·e → make）
        rest = w[len(probe):]
        if rest:
            parts[-1] += rest
    if len(parts) < 2 or ''.join(parts) != w:
        return None
    return parts


def _onset_ok(cluster):
    """音节首的辅音串是否合法（单字母一律合法，多字母查表）。"""
    if len(cluster) <= 1:
        return True
    if len(cluster) == 2:
        return cluster in ONSET2
    if len(cluster) == 3:
        return cluster in ONSET3
    return False


def _fix_onsets(parts):
    """音节不能以非法辅音簇开头：把首字母逐个挪给前一节（tec·hno → tech·no / la·nguage → lan·guage）。"""
    for i in range(1, len(parts)):
        guard = 0
        while guard < 4 and len(parts[i]) > 1:
            m = re.match(r'[bcdfghjklmnpqrstvwxz]+', parts[i])
            if not m:
                break
            cl = m.group(0)
            if len(cl) == len(parts[i]) or _onset_ok(cl):
                break
            parts[i - 1] += parts[i][0]
            parts[i] = parts[i][1:]
            guard += 1
    return [p for p in parts if p]


def main():
    if len(sys.argv) < 3:
        print(__doc__)
        sys.exit(1)
    wlf, outf = sys.argv[1], sys.argv[2]
    only = sys.argv[3] if len(sys.argv) > 3 else None

    wl = json.load(open(wlf, encoding='utf-8'))
    db = json.load(open(DBF, encoding='utf-8')) if os.path.exists(DBF) else {}
    db = {k: v for k, v in db.items() if not k.startswith('_')}

    words, phrases = [], []
    for unit, items in wl.items():
        if only and unit != only:
            continue
        for it in items:
            w = it['w']
            (phrases if ' ' in w else words).append(w)

    out, auto, failed, from_db = {}, [], [], 0
    for w in dict.fromkeys(words):
        if w in db:
            out[w] = db[w]
            from_db += 1
            continue
        parts = split_word(w)
        if not parts:
            failed.append(w)
            continue
        out[w] = parts
        if len(parts) > 1:
            auto.append(w)

    bad = [w for w, ss in out.items() if ''.join(ss) != w]
    assert not bad, f'拼接与词头不一致：{bad[:8]}'

    note = ('自动生成，人工核对后请把定稿抄进 syllables_db.json 累积复用。'
            f'共 {len(out)} 条：词库复用 {from_db}，规则初稿 {len(out) - from_db}。')
    json.dump({'_note': note, **out}, open(outf, 'w', encoding='utf-8'),
              ensure_ascii=False, indent=1)

    print(f'写出 {outf}：{len(out)} 条（复用词库 {from_db} / 规则初稿 {len(out) - from_db}）')
    print(f'短语跳过 {len(dict.fromkeys(phrases))} 条（不划分音节）')
    if auto:
        print(f'\n★ 以下 {len(auto)} 条是规则初稿，务必逐词核对：')
        for w in auto:
            print('   ', '/'.join(out[w]))
    if failed:
        print(f'\n⚠ 规则切不了、需手工补 {len(failed)} 条：{failed}')


if __name__ == '__main__':
    main()
