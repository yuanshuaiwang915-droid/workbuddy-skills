#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""paraphrase_check.py —— Q1「正答改写体检」（本机替代版）

原技能 questionskill 的 Q1 指向 `~/.workbuddy/skills/paraphrase-英文改写/scripts/paraphrase_check.py`，
**本机没有装那个技能**。本脚本按 questionskill 里写明的五项检查重建：

    实词复现率 ≤40% ｜ 词数差 ±30% ｜ 数字·专名·时间·地点一致 ｜ 极性无漂移 ｜ 不引入新超纲词

用法：
    python paraphrase_check.py --orig "定位句" --para "正答" --context answer --kb <kebiao.json>
    python paraphrase_check.py --orig "..." --para "..." --context option      # 只取两项
    python paraphrase_check.py --orig "..." --para "..." --context sentence     # 整句改写，五项全跑

口径（照 SKILL.md 的 ★Q1 说明执行）：
    · context=answer  —— 正答若明显短于定位句，词数差一项会 FAIL，属正常；以「实词复现率 + 数字专名」定性，
      词数改按「选项之间差 ≤3 词、正答与干扰项差 ≤30%」人工裁定，报告里要写明机器 FAIL 的原因。
    · context=option  —— 只跑两项（实词复现率、数字专名），其余不判。
    · context=sentence—— 五项全判，用于 paraphrase-英文改写 的整句场景。
"""
import argparse
import json
import re
import sys

# ── 停用词 / 功能词：不算「实词」 ─────────────────────────────
FUNC = set("""a an the and or but if while because so that than then thus
of to in on at by for with without from into over under between among
is am are was were be been being do does did done have has had having
it its this these those there here he she they them his her their you your we our us i me my
as not no nor only just also very more most much many some any all both each every
can could may might must shall should will would""".split())

NEG = {"not", "no", "never", "none", "nothing", "nobody", "neither", "nor",
       "without", "hardly", "barely", "scarcely", "cannot", "isn't", "don't", "doesn't", "didn't"}
MODAL = {"must", "should", "may", "might", "can", "could", "ought", "need", "shall", "will", "would"}
ABS = {"all", "only", "every", "always", "never", "none", "entire", "entirely",
       "completely", "totally", "absolutely", "any", "no"}
CMP = {"more", "most", "less", "least", "fewer", "fewest", "better", "best", "worse", "worst",
       "higher", "highest", "lower", "lowest", "bigger", "biggest", "greater", "greatest", "than"}

WORD = re.compile(r"[A-Za-z][A-Za-z'\-]*")
NUM = re.compile(r"\d[\d,.]*%?")
SUFFIX = ["ational", "ations", "ation", "ingly", "ingly", "ness", "ment", "able", "ible",
          "ally", "ing", "ies", "ied", "ed", "es", "ly", "er", "est", "s", "'s"]


def words(s):
    return [w.lower().strip("'-") for w in WORD.findall(s) if w.strip("'-")]


def stem(w):
    """极简词形还原：屈折 + 常见派生，够用来查课标表。"""
    base = w
    for suf in SUFFIX:
        if base.endswith(suf) and len(base) - len(suf) >= 3:
            base = base[: -len(suf)]
            break
    return base


def load_kb(path):
    if not path:
        return None
    try:
        data = json.load(open(path, encoding="utf-8"))
        return set(x.lower() for x in data) if isinstance(data, list) else set()
    except Exception as e:
        print("! 课标表读取失败：%s" % e)
        return None


def in_kb(w, kb):
    if kb is None:
        return True
    for cand in (w, stem(w), w.rstrip("s"), w.rstrip("d")):
        if cand in kb:
            return True
    return False


def content(s):
    return [w for w in words(s) if w not in FUNC]


def proper(s):
    """专名：句首以外的首字母大写词（句首词单独处理，避免误判）。"""
    toks = re.findall(r"[A-Za-z][A-Za-z'\-]*", s)
    out = set()
    for i, t in enumerate(toks):
        if t[0].isupper() and i > 0 and t.lower() not in FUNC:
            out.add(t)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--orig", required=True, help="定位句原文")
    ap.add_argument("--para", required=True, help="改写后的正答／选项")
    ap.add_argument("--context", default="answer", choices=["answer", "option", "sentence"])
    ap.add_argument("--kb", default="", help="课标词表 kebiao.json（不给则跳过超纲检查）")
    ap.add_argument("--max-overlap", type=float, default=0.40)
    ap.add_argument("--len-tol", type=float, default=0.30)
    a = ap.parse_args()

    kb = load_kb(a.kb)
    co, cp = content(a.orig), content(a.para)
    wo, wp = words(a.orig), words(a.para)

    rows, fails = [], 0

    # 1 实词复现率
    so, sp = set(co), set(cp)
    hit = so & sp
    rate = len(hit) / max(1, len(so))
    ok = rate <= a.max_overlap
    fails += 0 if ok else 1
    rows.append(("实词复现率", "%.1f%% (%d/%d)" % (rate * 100, len(hit), len(so)),
                 "PASS" if ok else "FAIL", "≤%d%%" % int(a.max_overlap * 100),
                 "复现：" + (", ".join(sorted(hit)) if hit else "无")))

    # 2 词数差
    diff = (len(wp) - len(wo)) / max(1, len(wo))
    ok2 = abs(diff) <= a.len_tol
    check2 = True
    if a.context == "option":
        check2 = False
    if check2:
        fails += 0 if ok2 else 1
    rows.append(("词数差", "%+.1f%% (%d vs %d 词)" % (diff * 100, len(wp), len(wo)),
                 ("PASS" if ok2 else "FAIL") if check2 else "人工",
                 "±%d%%" % int(a.len_tol * 100),
                 "" if check2 else "选项口径：只取两项，长度另按「选项间 ≤3 词」裁定"))

    # 3 数字 / 专名
    num_o, num_p = NUM.findall(a.orig), NUM.findall(a.para)
    pr_o, pr_p = proper(a.orig), proper(a.para)
    miss_num = [x for x in num_o if x not in num_p]
    miss_pr = sorted(pr_o - pr_p)
    ok3 = not miss_num and not miss_pr
    fails += 0 if ok3 else 1
    rows.append(("数字/专名", "数字 %d→%d，专名 %d→%d" % (len(num_o), len(num_p), len(pr_o), len(pr_p)),
                 "PASS" if ok3 else "FAIL", "必须一致",
                 ("缺：" + ", ".join(miss_num + miss_pr)) if (miss_num or miss_pr) else ""))

    # 4 极性
    def pol(ws):
        s = set(ws)
        return {"否定": bool(s & NEG), "情态": bool(s & MODAL), "绝对": bool(s & ABS), "比较": bool(s & CMP)}

    po, pp = pol(wo), pol(wp)
    drift = [k for k in po if po[k] != pp[k]]
    ok4 = not drift
    if a.context != "sentence":
        pass
    fails += 0 if ok4 else 1
    rows.append(("极性", " / ".join("%s%s" % (k, "有" if po[k] else "无") for k in po),
                 "PASS" if ok4 else "FAIL", "必须无漂移",
                 ("漂移：" + "、".join("%s %s→%s" % (k, "有" if po[k] else "无", "有" if pp[k] else "无") for k in drift)) if drift else ""))

    # 5 超纲词
    if kb is None:
        rows.append(("超纲词", "—", "跳过", "不引入新超纲词", "未提供 --kb"))
    else:
        new_out = sorted({w for w in wp if not in_kb(w, kb)} - {w for w in wo if not in_kb(w, kb)})
        ok5 = not new_out
        fails += 0 if ok5 else 1
        rows.append(("超纲词", "新增 %d" % len(new_out), "PASS" if ok5 else "FAIL",
                     "不引入新超纲词", ", ".join(new_out[:12])))

    print("=== Q1 正答改写体检（context=%s）===" % a.context)
    print("%-12s %-26s %-6s %-14s %s" % ("检查项", "实测", "判定", "阈值", "说明"))
    for r in rows:
        print("%-12s %-26s %-6s %-14s %s" % r)

    total = fails == 0
    print("\n总判定：%s" % ("全部通过" if total else "%d 项未过" % fails))
    if a.context == "answer" and not total:
        print("提示：若未过项只有「词数差」，且正答本就比定位句短，按 ★Q1 口径属正常——"
              "改按「选项之间长度差 ≤3 词、正答与干扰项 ≤30%」人工裁定，并在自检表写明原因。")
    return 0 if total else 1


if __name__ == "__main__":
    sys.exit(main())
