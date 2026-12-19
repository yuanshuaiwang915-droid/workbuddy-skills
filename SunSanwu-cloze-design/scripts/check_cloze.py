#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""完形记叙文专项体检（数据层，一次跑完十组判据）。

用法
----
    PY=~/.workbuddy/binaries/python/envs/default/bin/python
    S=~/.workbuddy/skills/SunSanwu-cloze-design
    $PY $S/scripts/check_cloze.py --data $S/scripts/demo/art_demo.py
    $PY $S/scripts/check_cloze.py --data my_cloze.py --only D-2      # 只查一篇

十组判据（哪一组不过都不许交付）
--------------------------------
① 结构与带宽：220–290 词／4–6 段／15 空／每段 3–5 空／空号 1–15 连续
② 空位落点：一句一空／首空深度（首句设空 ≥14 词，任何情况 ≥9 词）／段末句不设空／全篇末句不设空
③ 空距：相邻两空不得落在连着两句的开头（空前 <3 词）
④ 选项形态：每组四项／同题字符极差 ≤6／短语型选项无内部标点／无绝对限定词／无重复项／形态不混排
⑤ 答案分布：每字母 3–5 次／无 ABAB·ABCABC 周期／正答不得独自最长或最短
⑥ 解析完整：15 条四件套齐全（kind／plot／loc／quote／chain／errs 三条／trap）
⑦ 定位回读：解析 quote 的英文片段去标点后必须能在改编稿里找到
⑧ 词汇口径：选项不得含课标外词；被注释的边缘词不得同时被设空或入选项
⑨ 台账一致：挖空台账 15 行、答案词与选项逐空对上；语篇层（D 层）≥5 且逐空点名；短语空 ≤2
⑩ 空型配比：名词 4–7／动词 4–7／形容词 1–3／副词 0–2／短语 ≤2／虚词 0–1（508 篇真题口径）

退出码：有「错误」1，全过 0（「提示」不影响退出码，但要在交付说明里交代）。
"""
import argparse
import importlib.util
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
BLANK = re.compile(r"\[\[(\d+)\]\]")
TOK = re.compile(r"[A-Za-z0-9][A-Za-z0-9'’\-]*")
ABS = re.compile(r"\b(only|always|never|must|none|completely|totally|entirely|hardly)\b", re.I)
SPLIT = re.compile(r'(?<=[.!?])[”"’]?\s+')


# ── 载入 ──────────────────────────────────────────────────────────────
def load_arts(paths):
    arts = []
    for p in paths:
        spec = importlib.util.spec_from_file_location("clozedata", p)
        m = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(m)
        arts += m.ARTS
    return arts


def judge_mod():
    """复用 check_vocab 的课标判定（中考∪高考 3100∪派生补录∪教材）。"""
    p = os.path.join(HERE, "check_vocab.py")
    spec = importlib.util.spec_from_file_location("cloze_vocab", p)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


# ── 工具 ──────────────────────────────────────────────────────────────
def wc(t):
    """Word 口径：只数含字母或数字的 token；空位按 1 词计。"""
    n = len(BLANK.findall(t))
    return len(TOK.findall(BLANK.sub(" ", t))) + n


def plain(t):
    """`[[3]]` → `___3___`（保留空号，否则引文回读会把所有空位抹平而假通过）。"""
    return BLANK.sub(lambda m: "___" + m.group(1) + "___", str(t))


def nopunct(s):
    s = plain(s)
    s = s.replace("’", "'").replace("‘", "'").replace("“", '"').replace("”", '"')
    s = s.replace("—", " ").replace("–", " ")
    s = re.sub(r"[\"'.,;:!?()\[\]]", "", s)
    return re.sub(r"\s+", " ", s).strip().lower()


def sents(para):
    out = [s for s in SPLIT.split(para) if s.strip()]
    return out or [para]


def strip_lab(s):
    return re.sub(r"^\s*[A-G][.、．)]\s*", "", str(s)).strip()


def stats(a):
    paras = a["adapted"]
    toks = sum(wc(p) for p in paras)
    ss = [s for p in paras for s in sents(p)]
    lens = [wc(s) for s in ss]
    return dict(wc=toks, paras=len(paras), sents=len(ss),
                avg=round(toks / max(1, len(ss)), 1), longest=max(lens) if lens else 0,
                per_para=[len(BLANK.findall(p)) for p in paras])


# ── ① 结构与带宽 ──────────────────────────────────────────────────────
def c1(a):
    e, w = [], []
    st = stats(a)
    if not 220 <= st["wc"] <= 290:
        e.append(f"卷面 {st['wc']} 词，越出 220–290 带宽（超一个字也要继续删，不许改判据）")
    if not 4 <= st["paras"] <= 6:
        e.append(f"{st['paras']} 段，越出 4–6 段")
    nums = [int(x) for p in a["adapted"] for x in BLANK.findall(p)]
    if len(nums) != 15:
        e.append(f"共 {len(nums)} 空，必须 15 空")
    if sorted(nums) != list(range(1, len(nums) + 1)):
        e.append(f"空号不连续或有重号：{nums}")
    for i, k in enumerate(st["per_para"], 1):
        if not 3 <= k <= 5:
            e.append(f"P{i} 设 {k} 空，每段须 3–5 空")
    short = [i for i, p in enumerate(a["adapted"], 1) if wc(p) < 35]
    if short:
        w.append(f"P{short} 段词数 <35，段落太碎（15 空铺不满，跨段复现也做不出来）")
    return e, w, st


# ── ② 空位落点 ────────────────────────────────────────────────────────
def c2(a):
    """空位落点。

    「首空深度」按真题口径量的是**第 1 空之前已交代了多少词**（首句设空须 ≥14，
    任何情况 ≥9），不是每空前面的词数——后者会把正常的中段空全判成问题。
    """
    e, w = [], []
    seq = []                                   # (空号, 段号, 句号, 空前词数, 是否段末句, 是否全篇末句)
    for pi, p in enumerate(a["adapted"], 1):
        ss = sents(p)
        for si, s in enumerate(ss, 1):
            for n in BLANK.findall(s):
                head = s.split(f"[[{n}]]")[0]
                seq.append((int(n), pi, si, wc(head), si == len(ss),
                            pi == len(a["adapted"]) and si == len(ss)))
    for n, pi, si, head, last, verylast in seq:
        if last:
            e.append(f"第 {n} 空落在 P{pi} 段末句（段末句是下一段的引子，挖了就断链）")
        if verylast:
            e.append(f"第 {n} 空落在全篇末句（末句收立场，不设空）")
    # 首空深度：第 1 空之前的总词数
    art = " ".join(a["adapted"])
    k = art.find("[[1]]")
    if k < 0:
        e.append("改编稿里找不到 [[1]]（空号必须从 1 开始）")
    else:
        depth = wc(art[:k])
        first_sent = not re.search(r"[.!?][”\"’]?\s", art[:k])
        if first_sent and depth < 14:
            e.append(f"首句就设空，空前仅 {depth} 词（真题 8 篇首句设空一律 ≥14，中位 17）")
        if depth < 9:
            e.append(f"首空前仅 {depth} 词（真题最小 9），语境还没落地")
    # 一句一空
    for pi, p in enumerate(a["adapted"], 1):
        for si, s in enumerate(sents(p), 1):
            ns = BLANK.findall(s)
            if len(ns) > 1:
                e.append(f"P{pi} 第 {si} 句同句 {'/'.join(ns)} 两空：线索互相牵制，"
                         f"留语境依赖更强的一空、另一空把原文词还回去")
    return e, w, seq


# ── ③ 空距 ────────────────────────────────────────────────────────────
def c3(a, seq):
    e, w = [], []
    by = {}
    for n, pi, si, head, *_ in seq:
        by.setdefault(pi, []).append((n, si, head))
    for pi, rows in by.items():
        rows.sort()
        for (n1, s1, h1), (n2, s2, h2) in zip(rows, rows[1:]):
            if s2 - s1 <= 1 and h1 < 3 and h2 < 3:
                w.append(f"P{pi} 第 {n1}/{n2} 空连着两句开头（空距过近，读起来像填空练习）")
    return e, w


# ── ④ 选项形态 ────────────────────────────────────────────────────────
ADJ_LY = {"silly", "lovely", "friendly", "ugly", "lonely", "likely", "daily",
          "early", "elderly", "lively", "curly", "costly", "holy", "deadly"}


def shape(word):
    """粗判词形，只为把「一个副词混进三个形容词」这类真混排挑出来。"""
    x = word.lower()
    if x in ADJ_LY:
        return "base"
    if x.endswith("ing"):
        return "-ing"
    if x.endswith("ed"):
        return "-ed"
    if x.endswith("ly") and len(x) > 4:
        return "-ly"
    if x.endswith("est"):
        return "-est"
    if x.endswith("s") and not x.endswith("ss"):
        return "-s"
    return "base"


def c4(a):
    e, w = [], []
    qz = a["quiz"]
    if len(qz["opts"]) != 15:
        e.append(f"选项只有 {len(qz['opts'])} 组，必须 15 组")
    for i, opts in enumerate(qz["opts"], 1):
        body = [strip_lab(x) for x in opts]
        if len(body) != 4:
            e.append(f"第 {i} 空有 {len(body)} 项，必须四项")
            continue
        if len(set(x.lower() for x in body)) < 4:
            e.append(f"第 {i} 空有重复项：{body}")
        ln = [len(x) for x in body]
        if max(ln) - min(ln) > 6:
            e.append(f"第 {i} 空字符极差 {max(ln) - min(ln)}（{ln}），上限 6")
        for x in body:
            if re.search(r"[,;:]", x):
                e.append(f"第 {i} 空「{x}」含内部标点，等于给答案做记号")
            if " " in x:
                w.append(f"第 {i} 空「{x}」是多词项，计入短语空（全篇 ≤2）")
        sh = {shape(x.split()[0]) for x in body}
        # 只拦「真混排」：副词混进形容词/动词、-ing 混进 -ed/原形；
        # 不规则过去分词（broken／shone）会被判成 base，这类不报。
        bad = ("-ly" in sh and len(sh) > 1) or ("-ing" in sh and ({"-ed", "base"} & sh))
        if bad:
            w.append(f"第 {i} 空形态混排 {sorted(sh)}，请人工确认四项是否同词性")
        for x in body:
            if ABS.search(x):
                w.append(f"第 {i} 空「{x}」带绝对限定词，学生一眼排掉，四选一变三选一")
    return e, w


# ── ⑤ 答案分布 ────────────────────────────────────────────────────────
def c5(a):
    e, w = [], []
    ans = a["quiz"]["ans"]
    if len(ans) != 15:
        e.append(f"答案 {len(ans)} 个，必须 15 个")
        return e, w
    bad = [x for x in ans if x not in "ABCD"]
    if bad:
        e.append(f"答案字母越界：{bad}")
    cnt = {x: ans.count(x) for x in "ABCD"}
    if any(not 3 <= v <= 5 for v in cnt.values()):
        e.append(f"答案分布 {''.join(ans)}（{cnt}）：每字母须 3–5 次")
    s = "".join(ans)
    for p in (1, 2, 3):                        # 真周期：s[i] 与 s[i+p] 全部相等
        if all(s[i] == s[i + p] for i in range(len(s) - p)):
            e.append(f"答案出现周期循环（步长 {p}）：{s}")
            break
    for i, opts in enumerate(a["quiz"]["opts"], 1):
        body = [strip_lab(x) for x in opts]
        ln = [len(x) for x in body]
        k = ln["ABCD".index(ans[i - 1])]
        alone = (k == max(ln) and ln.count(k) == 1) or (k == min(ln) and ln.count(k) == 1)
        if alone and max(ln) - min(ln) >= 4:
            w.append(f"第 {i} 空正答独自{'最长' if k == max(ln) else '最短'}：{ln}"
                     f"（极差 {max(ln) - min(ln)}），学生按长度就能猜")
    return e, w


# ── ⑥ 解析完整 ────────────────────────────────────────────────────────
def c6(a):
    e, w = [], []
    qz = a["quiz"]
    bl = qz.get("bl") or []
    if len(bl) != 15:
        e.append(f"逐空解析 {len(bl)} 条，必须 15 条")
        return e, w
    for i, d in enumerate(bl, 1):
        for k in ("kind", "plot", "loc", "quote", "chain", "trap"):
            if not str(d.get(k, "")).strip():
                e.append(f"第 {i} 空缺 {k}（四件套＋情节位置，一件都不能少）")
        errs = d.get("errs") or []
        if len(errs) != 3:
            e.append(f"第 {i} 空错因 {len(errs)} 条，必须 3 条（不含正答）")
        labs = [x[0] for x in errs if x]
        if qz["ans"][i - 1] in labs:
            e.append(f"第 {i} 空答案 {qz['ans'][i - 1]} 同时出现在错因表里"
                     f"（打散选项只改 opts 忘改 errs 的典型症状）")
        if len(set(labs)) != len(labs):
            e.append(f"第 {i} 空同一字母解释了两次：{labs}")
        for x in errs:
            if len(x) < 3 or not str(x[2]).strip():
                e.append(f"第 {i} 空错因缺「错在哪一类」：{x}")
        if "根据上下文" in str(d.get("chain", "")) or "结合语境" in str(d.get("chain", "")):
            w.append(f"第 {i} 空推理链写了「根据上下文」这类空话，必须先引原句线索")
        if len(str(d.get("trap", ""))) < 8:
            w.append(f"第 {i} 空易错点太短，讲评时用不上")
    return e, w


# ── ⑦ 定位回读 ────────────────────────────────────────────────────────
def c7(a):
    e, w = [], []
    body = " ".join(nopunct(p) for p in a["adapted"])
    for i, d in enumerate(a["quiz"].get("bl") or [], 1):
        q = str(d.get("quote", ""))
        pieces = [p for p in re.split(r"…|\.\.\.|；|;", q) if len(re.findall(r"[A-Za-z]", p)) >= 12]
        if not pieces:
            w.append(f"第 {i} 空 quote 太短（<12 字母），回读等于没查")
            continue
        for p in pieces:
            if nopunct(p) not in body:
                e.append(f"第 {i} 空引文找不到：{plain(p)[:70]}")
    return e, w


# ── ⑧ 词汇口径 ────────────────────────────────────────────────────────
def c8(a, vocab):
    e, w = [], []
    words = []
    for opts in a["quiz"]["opts"]:
        for x in opts:
            words += [t.lower() for t in TOK.findall(strip_lab(x))]
    over = sorted({x for x in words if vocab.judge(x)})
    if over:
        e.append(f"选项里有课标外词：{over}（把题变成猜词，换课标内同场词）")
    raw = TOK.findall(BLANK.sub(" ", " ".join(a["adapted"])))
    proper = {t.lower() for t in raw if t[:1].isupper()}            # 文中大写过的词＝专名
    notes_low = {n[0].lower() for n in a.get("notes") or []}
    body_over = sorted({t.lower() for t in raw
                        if len(t) > 2 and t.lower() not in proper and t.lower() not in notes_low
                        and vocab.judge(t.lower())})
    if body_over:
        w.append(f"正文课标外词 {len(body_over)} 个：{body_over}")
    notes = {n[0].lower() for n in a.get("notes") or []}
    ans_words = set()
    for i, opts in enumerate(a["quiz"]["opts"], 1):
        ans_words.add(strip_lab(opts["ABCD".index(a["quiz"]["ans"][i - 1])]).lower())
    hit = notes & (ans_words | set(words))
    if hit:
        e.append(f"注释词 {sorted(hit)} 同时出现在选项或答案里——注释一加，题就废了")
    if notes:
        w.append(f"已加注 {len(notes)} 个边缘难词，交付时确认它们都没被设空")
    return e, w


# ── ⑨ 台账与语篇层 ────────────────────────────────────────────────────
def c9(a):
    e, w = [], []
    led = a.get("ledger") or []
    if len(led) != 15:
        e.append(f"挖空台账 {len(led)} 行，必须 15 行（每个空都要交代依据与情节位置）")
    else:
        for i, row in enumerate(led, 1):
            if len(row) != 6:
                e.append(f"台账第 {i} 行 {len(row)} 列，应为 6 列（空/考点/答案/锚段/依据/情节位置）")
                continue
            word = str(row[2]).strip().lower()
            opts = a["quiz"]["opts"][i - 1]
            body = [strip_lab(x).lower() for x in opts]
            if word not in body:
                e.append(f"台账第 {i} 行答案「{row[2]}」不在该空选项里")
            else:
                if "ABCD"[body.index(word)] != a["quiz"]["ans"][i - 1]:
                    e.append(f"台账第 {i} 行答案「{row[2]}」与 ans={a['quiz']['ans'][i - 1]} 不一致")
            if not str(row[4]).strip():
                e.append(f"台账第 {i} 行没写依据")
    # 短语空
    ph = []
    for i, opts in enumerate(a["quiz"]["opts"], 1):
        if len(strip_lab(opts["ABCD".index(a["quiz"]["ans"][i - 1])]).split()) > 1:
            ph.append(i)
    for i, d in enumerate(a["quiz"].get("bl") or [], 1):
        if "短语" in str(d.get("kind", "")) or "搭配" in str(d.get("kind", "")):
            ph.append(i)
    ph = sorted(set(ph))
    if len(ph) > 2:
        e.append(f"短语／搭配空 {len(ph)} 个（{ph}），上限 2 个（超了就是短语默写）")
    # D 层点名
    dtext = str((a.get("self_check") or {}).get("d_layer", ""))
    named = sorted({int(x) for x in re.findall(r"第\s*(\d+)\s*空", dtext)})
    if len(named) < 5:
        e.append(f"语篇层（D 层）只点名 {len(named)} 空 {named}，须 ≥5 并逐空写明依据"
                 f"（不点名，评委会按句内词汇题记账）")
    else:
        w.append(f"语篇层点名 {len(named)} 空：{named}")
    miss = [n for n in named if n not in range(1, 16)]
    if miss:
        e.append(f"D 层点名的空号不存在：{miss}")
    return e, w



# ── ⑩ 空型配比（对齐 508 篇真题实测）────────────────────────────────
POS_BAND = {"名词": (4, 7), "动词": (4, 7), "形容词": (1, 3),
            "副词": (0, 2), "短语": (0, 2), "虚词": (0, 1)}


def pos_of(kind):
    k = str(kind)
    for key in ("短语", "搭配", "名词", "动词", "形容词", "副词", "连词", "介词"):
        if key in k:
            return {"搭配": "短语", "连词": "虚词", "介词": "虚词"}.get(key, key)
    return "其他"


def c10(a):
    e, w = [], []
    led = a.get("ledger") or []
    if len(led) != 15:
        return e, w
    cnt = {k: 0 for k in list(POS_BAND) + ["其他"]}
    for row in led:
        cnt[pos_of(row[1])] += 1
    mix = "／".join(f"{k}{v}" for k, v in cnt.items() if v)
    w.append(f"空型配比 {mix}（真题口径：名词 4–7／动词 4–7／形容词 1–3／副词 0–2／短语 ≤2）")
    for k, (lo, hi) in POS_BAND.items():
        if not lo <= cnt[k] <= hi:
            e.append(f"{k}空 {cnt[k]} 个，越出 {lo}–{hi}（508 篇真题实测区间）")
    return e, w

def run(a, vocab):
    e1, w1, st = c1(a)
    e2, w2, seq = c2(a)
    e3, w3 = c3(a, seq)
    groups = [
        ("① 结构与带宽", e1, w1),
        ("② 空位落点", e2, w2),
        ("③ 空距", e3, w3),
    ]
    for name, fn in (("④ 选项形态", c4), ("⑤ 答案分布", c5), ("⑥ 解析完整", c6),
                     ("⑦ 定位回读", c7), ("⑧ 词汇口径", lambda x: c8(x, vocab)),
                     ("⑨ 台账与语篇层", c9), ("⑩ 空型配比", c10)):
        e, w = fn(a)
        groups.append((name, e, w))
    return st, groups


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", action="append", required=True, help="定义 ARTS 的 .py，可重复")
    ap.add_argument("--only", default=None, help="只查某一篇的 no")
    ap.add_argument("--quiet", action="store_true", help="只印结论，不印逐条")
    a = ap.parse_args()

    vocab = judge_mod()
    total_e = total_w = 0
    for art in load_arts(a.data):
        if a.only and art.get("no") != a.only:
            continue
        st, groups = run(art, vocab)
        print(f"\n{'=' * 74}\n{art['no']}　{art['title']}")
        print(f"  规模：{st['wc']} 词｜{st['paras']} 段｜{st['sents']} 句｜句均 {st['avg']}"
              f"｜最长句 {st['longest']}｜空 {sum(st['per_para'])}"
              f"（{'/'.join(map(str, st['per_para']))}）")
        for name, e, w in groups:
            total_e += len(e)
            total_w += len(w)
            mark = "✗ 有问题" if e else ("○ 提示" if w else "✓")
            print(f"  {name}　{mark}")
            if not a.quiet:
                for x in e:
                    print(f"      ! {x}")
                for x in w:
                    print(f"      · {x}")
    print(f"\n{'=' * 74}\n合计：{total_e} 处错误，{total_w} 处提示")
    if total_e:
        print("→ 有错误，不许交付。改完重跑，直到 0 错误。")
        sys.exit(1)
    print("→ 数据层全过；接下来出卷（make_cloze_sheet.py），再核成品。")


if __name__ == "__main__":
    main()
