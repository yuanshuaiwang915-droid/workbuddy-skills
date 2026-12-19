# -*- coding: utf-8 -*-
"""选项/题干超纲词门禁（高考课标口径）。

判定基准：中考层（初中译林）∪ 高考课标 3100 ∪ 课标派生补录 ∪ 译林教材词表
∪ eread 内置 BASE_WORDS（数词、功能词）。**只判「完全陌生」为超纲**，
屈折/派生（-ed/-ing/-s/-ly/-ness 等，且词干在表内）放行——高考选项允许派生形。

判据与放行规则：
  ① 别名/缩写（CDC、THC、MASLD…）、人名地名等**专有名词**不计超纲（句中大写开头）；
  ② 题干一并扫（`--stems`，默认开），学生读不懂题干同样是超纲；
  ③ 只报「lookup 2」；lookup 1（派生可推测）不进报告，避免一堆 -ed 噪声。

用法：
  python check_vocab.py --data all11.py            # 扫选项 + 题干
  python check_vocab.py --data all11.py --no-stems # 只扫选项
  python check_vocab.py --words "plunged flocked"  # 单查几个词
"""
import argparse
import importlib.util
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
WL = os.path.join(os.path.expanduser("~"), ".workbuddy", "skills",
                  "eread-阅读难度测评", "wordlist")
EREAD = os.path.join(os.path.dirname(WL), "scripts", "eread.py")

ALLOW = {"cdc", "fda", "nyt", "ai", "unicef", "thc", "cbd", "meg", "masld",
         "mash", "nafld", "glp", "covid", "dna", "ceo", "gdp", "phd", "a.m."}
# 国籍／语言形容词：不在课标表，但高考卷面通用（且多由正文语境支撑）
NATIONALITY = {"spanish", "korean", "french", "german", "italian", "russian",
               "japanese", "chinese", "american", "british", "indian",
               "african", "european", "asian", "latin", "english"}
TOK = re.compile(r"[A-Za-z][A-Za-z'’\-]*")


def load_judge():
    """优先复用 eread 的 lookup（带 IRREGULAR 与构词法还原），缺则降级为本机词表。

    本机适配（2026-11-22）：未装 eread 时，合并
      · paperevaluation/assets/kebiao.json（高考课标 3160 词）
      · english-exam-studio/assets/reference-vocabulary.json（3500 + 核心688，4098 词条）
    两份本机已有词表，构造集合走 judge() 的纯比对分支；_lem 仍能做派生还原。
    装回 eread 后自动回到原路径，逻辑不变。
    """
    if not os.path.exists(EREAD):
        words = set()
        kb = os.path.expanduser("~/.workbuddy/skills/paperevaluation/assets/kebiao.json")
        rv = os.path.expanduser("~/.workbuddy/skills/english-exam-studio/assets/reference-vocabulary.json")
        if os.path.exists(kb):
            import json
            words |= set(json.load(open(kb, encoding="utf-8")))
        if os.path.exists(rv):
            import json
            d = json.load(open(rv, encoding="utf-8"))
            words |= set(d.get("entries", {}))
            words |= set(d.get("inflections", {}))
        # 轻量查表函数：让 judge() 走 _lem 派生还原分支（gently→gentle 等），
        # 否则 LOOKUP=None 只做字面比对会把课标派生词误判为超纲。
        def fallback_lookup(w):
            return 0 if w in words else 2
        return fallback_lookup, words
    spec = importlib.util.spec_from_file_location("eread_vocab", EREAD)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    basis = ",".join(os.path.join(WL, f) for f in (
        "中考课标1600.txt", "初中译林词汇.txt", "高考课标3100.txt",
        "课标派生补录.txt", "译林教材词表.txt") if os.path.exists(os.path.join(WL, f)))
    return mod.lookup, mod.load_wordlist(basis)


LOOKUP, WORDS = load_judge()


def judge(w):
    w2 = w.lower().replace("’", "'")
    if w2.endswith("'s"):
        w2 = w2[:-2]
    if w2.endswith("n't") or w2.endswith("'t"):
        w2 = w2[:-3] if w2.endswith("n't") else w2[:-2]
    if w2 in ALLOW or w2 in NATIONALITY:
        return 0
    if "-" in w2:                      # 合成词：ground-truth 拆开逐段判
        return max(judge(p) for p in w2.split("-") if p) if any(w2.split("-")) else 2
    if LOOKUP is None:
        return 0 if w2 in WORDS else 2
    return 0 if _lem(w2, 3) else 2


SUF = ("ations", "ation", "ments", "ment", "ness", "ities", "ity", "fully",
       "less", "ful", "ous", "ive", "able", "ible", "ings", "ing", "ers",
       "er", "est", "ly", "ed", "es", "s", "al", "ic", "ion", "ence",
       "ance", "ants", "ant", "ents", "ent", "ist", "ism", "ize", "ise",
       "en", "y")
PRE = ("un", "re", "dis", "in", "im", "non", "over", "under", "out", "mis",
       "pre", "de", "co")


def _cands(w):
    """剥一层词缀后的候选词干（含 +e／+r／去双写／i→y／补回辅音）。"""
    base = {w}
    if w.endswith("ed") and len(w) >= 4:
        base.add(w[:-1])           # liked → like、died → die、moved → move
    for p in PRE:
        if w.startswith(p) and len(w) > len(p) + 2:
            base.add(w[len(p):])
    res = set(base)
    for c in list(base):
        for suf in SUF:
            if c.endswith(suf) and len(c) - len(suf) >= 3:
                st = c[: -len(suf)]
                res |= {st, st + "e", st + "r"}
                if len(st) > 3 and st[-1] == st[-2]:
                    res.add(st[:-1])
                if st.endswith("i"):
                    res.add(st[:-1] + "y")
                if suf in ("ant", "ants", "ent", "ents"):
                    res.add(st + "ate")          # participant → participate
                res.add(st + st[-1])
    return res


IRR = getattr(LOOKUP, "__globals__", {}).get("IRREGULAR", {}) if LOOKUP else {}


def _lem(w, depth=3):
    """递归还原：词表内 → 真；不规则表命中 → 真；剥词缀后词干能还原 → 真。

    与 eread.lookup 的区别：**不走「词族整体收录」「前缀整体放行」这两条宽规则**，
    所以 stranded（词干 strand 不在表）、unruly（词干 ruly 不在表）会被判超纲——
    正是用户点名的那一类。
    """
    if w in WORDS:
        return True
    if depth <= 0:
        return False
    if w in IRR and _lem(IRR[w], depth - 1):
        return True
    for c in _cands(w):
        if c != w and c in WORDS:
            return True
        if c != w and len(c) > 3 and _lem(c, depth - 1):
            return True
    return False


def is_proper(tok, text, pos):
    """句中大写开头且不是句首 → 视为专有名词放行。"""
    if not tok[:1].isupper():
        return False
    before = text[:pos].rstrip()
    return bool(before) and before[-1] not in ".!?\"“”'‘’("


def oov(text):
    out = []
    for m in TOK.finditer(str(text)):
        w = m.group(0).strip("-'’")
        if len(w) <= 2:
            continue
        if is_proper(m.group(0), str(text), m.start()):
            continue
        if judge(w) == 2 and w not in out:
            out.append(w)
    return out


def bare(s):
    return re.sub(r"^[A-G]\.\s*", "", str(s).strip()).strip()


def scan(arts, stems=True):
    """返回 (hard, hint)。hard＝选项里凭空出现的超纲词；hint＝正文里本来就有的
    （说明卷面自带语境与注释，只提示不判错）。"""
    hard, hint = [], []
    for a in arts:
        no, kind = a.get("no"), a.get("kind", "read")
        text = " ".join(a.get("adapted") or [])
        intext = {w.lower().replace("’", "'") for w in TOK.findall(text)}
        intext |= {w.lower().replace("’", "'").rstrip("'s") for w in intext}
        items = []
        if kind == "read":
            for qi, q in enumerate(a.get("aq") or [], 1):
                if stems:
                    items.append((f"Q{qi} 题干", None, q.get("stem", "")))
                for lab, o in zip("ABCD", q["opts"]):
                    items.append((f"Q{qi}-{lab}", lab == q["ans"], bare(o)))
        elif kind == "seven":
            qz = a.get("quiz") or {}
            ans = qz.get("ans") or []
            for lab, o in zip("ABCDEFG", qz.get("opts") or []):
                items.append((lab, lab in ans, bare(o)))
        else:
            qz = a.get("quiz") or {}
            key = qz.get("ans") or ""
            for i, opts in enumerate(qz.get("opts") or [], 1):
                for lab, o in zip("ABCD", opts):
                    items.append((f"空{i}-{lab}", i <= len(key) and key[i - 1] == lab,
                                  bare(str(o))))
        for pos, right, txt in items:
            bad = oov(txt)
            if not bad:
                continue
            fresh = [w for w in bad if w.lower().replace("’", "'").rstrip("'s") not in intext]
            gone = [w for w in bad if w not in fresh]
            if fresh:
                hard.append((no, pos, right, txt, fresh))
            if gone:
                hint.append((no, pos, right, txt, gone))
    return hard, hint


def load_data(path):
    spec = importlib.util.spec_from_file_location("data_" + re.sub(r"\W", "_", path), path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod.ARTS


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", default="all11.py")
    ap.add_argument("--no-stems", action="store_true")
    ap.add_argument("--words", default="")
    a = ap.parse_args()

    if a.words:
        for w in a.words.split():
            print(judge(w), w)
        return

    path = a.data if os.path.isabs(a.data) else os.path.join(os.getcwd(), a.data)
    arts = load_data(path)
    hard, hint = scan(arts, stems=not a.no_stems)
    cur = None
    for no, pos, right, txt, bad in hard:
        if no != cur:
            cur = no
            print(f"\n=== {no}")
        tag = "★正答" if right else ("干扰" if right is False else "  ")
        print(f"  {pos:10s} {tag:4s} {txt[:66]}  ← {', '.join(bad)}")
    if hint:
        print("\n（提示）选项用词在正文里已出现，属卷面自带语境，不计超纲：")
        seen = []
        for no, pos, right, txt, bad in hint:
            seen.append(f"{no} {pos}: " + ", ".join(bad))
        print("   " + "；".join(seen))
    print(f"\n—— 超纲 {len(hard)} 处｜提示 {len(hint)} 处"
          "（基准：中考∪高考课标3100∪派生补录∪教材；专名/国籍词已放行）")
    if hard:
        sys.exit(1)


if __name__ == "__main__":
    main()
