#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""交付前结构校验：括号嵌套、卡片计数、角标残留、占位符残留。

用法:
    python check_markup.py 讲义.html
    python check_markup.py 讲义.html --kind imitation

退出码 0 = 全部通过；1 = 有问题（明细见输出）。
"""
import argparse
import re
import sys

TAG = re.compile(r'<span class="([^"]*)"|</span>', re.I)


def check_sentences(html):
    """逐句检查 .mod 是否零嵌套，返回 (问题列表, 句子数)。"""
    problems = []
    blocks = re.findall(r'<p class="orig">(.*?)</p>', html, re.S)
    if not blocks:
        problems.append("未找到 <p class=\"orig\">，请确认原句使用 class=\"orig\"")
    for idx, raw in enumerate(blocks, 1):
        stack, nested = [], False
        for m in TAG.finditer(raw):
            if m.group(0).lower().startswith("</"):
                if stack:
                    stack.pop()
                continue
            is_mod = "mod" in m.group(1).split()
            if is_mod and any(stack):   # mod 内又开 mod → 套叠
                nested = True
            stack.append(is_mod)
        if nested:
            plain = re.sub(r"<[^>]+>", "", raw)
            problems.append(f"第 {idx} 句存在括号套叠：{plain[:70]}…")
    return problems, len(blocks)


def check_badges(html):
    bad = []
    for kw in ("单层", "嵌套 2 层", "嵌套 3 层", 'class="badge"'):
        if kw in html:
            bad.append(f"残留层级角标：{kw}")
    if re.search(r"嵌套\s*\d+\s*层", html):
        bad.append("残留“嵌套 N 层”字样")
    return bad


STOP = set("""a an the is are am was were be been being of to in on at for with and or but it its
they them their we us our you your i my me he she his her this that these those there here
do does did not no so as if when how what who which""".split())
SUF = [("ies", "y"), ("es", ""), ("s", ""), ("ing", ""), ("ed", "")]


def _base(w):
    for a, b in SUF:
        if w.endswith(a) and len(w) - len(a) >= 3:
            return w[: len(w) - len(a)] + b
    return w


def _toks(s):
    return [x for x in re.findall(r"[A-Za-z']+", s.lower()) if x not in STOP]


def check_t3_distinct(html, allow_placeholder=False):
    """任务3 示例必须"换场景"，不能只是把原句／任务1／任务2 换掉一两个词。
    判据：示例中的实词，有多少个在参照句里找不到（含词形变化）；≤2 视为换词而非换场景。"""
    problems, rows = [], []
    cards = re.findall(r'<article class="card".*?</article>', html, re.S)
    for c in cards:
        m = re.search(r'class="no">([A-Za-z0-9\-]+)', c)
        no = m.group(1) if m else "?"
        ms = re.search(r'<p class="src">.*?</p>', c, re.S)
        if not ms:
            continue
        src = re.sub(r"<[^>]+>", "", ms.group(0)).replace("原句：", "")
        refs = [_toks(src)]
        for blk in re.findall(r'<div class="ans">.*?</div>', c, re.S):
            for t in re.findall(r"<p>(.*?)</p>", blk, re.S):
                refs.append(_toks(re.sub(r"<[^>]+>", "", t)))
        meg = re.search(r'<div class="eg">.*?</div>', c, re.S)
        if not meg:
            continue
        for k, ex in enumerate(re.findall(r"<p>.*?</p>", meg.group(0), re.S), 1):
            e = re.sub(r"<[^>]+>", "", ex).strip()
            if "示例" in e or not e:
                continue        # 模板占位行
            te = _toks(e)
            if not te:
                continue
            n = min(sum(1 for w in te if _base(w) not in {_base(x) for x in r}) for r in refs)
            rows.append((no, k, n, e))
            if n <= 2:
                problems.append(f"{no} 例{k} 只换了 {n} 个实词，属换词不换场景：{e[:50]}…")
    if rows:
        lo = min(r[2] for r in rows)
        print(f"任务3 反雷同：{len(rows)} 条示例，最少新增实词 {lo} 个"
              f"（判据 ≤2 视为雷同{'，模板豁免' if allow_placeholder else ''}）")
    return problems


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("html")
    ap.add_argument("--kind", choices=["analysis", "imitation"], default="analysis")
    ap.add_argument("--expect", type=int, default=0, help="预期句子数（0 表示不校验）")
    ap.add_argument("--allow-placeholder", action="store_true", help="校验模板本身时允许保留 __UNIT__ 等占位符")
    args = ap.parse_args()

    raw_html = open(args.html, encoding="utf-8").read()
    # 注释里会写「不添加单层角标」「复制一张 article」之类说明，先剔除，避免误报
    html = re.sub(r"<!--.*?-->", "", raw_html, flags=re.S)
    problems = []

    cards = len(re.findall(r'<article class="card"', html))
    problems += check_badges(html)

    if not args.allow_placeholder and ("__UNIT__" in html or "__TITLE__" in html):
        problems.append("模板占位符未替换（__UNIT__ / __TITLE__）")

    if not re.search(r"<!DOCTYPE html>", html, re.I):
        problems.append("缺少 <!DOCTYPE html>")

    if args.kind == "analysis":
        p, n = check_sentences(html)
        problems += p
        if args.expect and n != args.expect:
            problems.append(f"原句数 {n} ≠ 预期 {args.expect}")
        for lab in ("结构分析", "翻译", "语法点"):
            if lab not in html:
                problems.append(f"缺少说明行：{lab}")
        print(f"原句 {n} 句 ｜ 卡片 {cards} 张")
    else:
        ans = len(re.findall(r'class="ans"', html))
        frames = len(re.findall(r'class="frame"', html))
        t3 = len(re.findall(r'<details class="t3"', html))
        eg = len(re.findall(r'class="eg"', html))
        slots = len(re.findall(r'<li><span class="n">', html))
        rub = len(re.findall(r'class="rubric"', html))
        print(f"卡片 {cards} 张 ｜ 骨架 {frames} 个 ｜ 任务1/2 答案 {ans} 个 ｜ 任务3 {t3} 道")
        if ans % 2:
            problems.append(f"答案数 {ans} 不是 2 的倍数")
        if frames != cards:
            problems.append(f"骨架框 {frames} ≠ 卡片 {cards}（每句都要给骨架）")
        if args.expect and cards != args.expect:
            problems.append(f"卡片 {cards} ≠ 预期 {args.expect}")
        if 'id="tgl"' not in html:
            problems.append("缺少隐藏答案按钮 id=\"tgl\"")
        if t3:
            print(f"任务3 明细：示例块 {eg} ｜ 信息槽 {slots}（应为 {t3 * 3}）｜ 评分要点 {rub}")
            if t3 != cards:
                msg = f"任务3 {t3} 道 ≠ 卡片 {cards}（若要全句覆盖应相等）"
                if args.allow_placeholder:
                    print("  · 提示：" + msg + "（模板只演示一道，可忽略）")
                else:
                    problems.append(msg)
            if eg != t3:
                problems.append(f"任务3 示例块 {eg} ≠ 任务3 道数 {t3}（每题一个示例块）")
            ex1 = html.count("<p>① ")
            ex2 = html.count("<p>② ")
            if ex1 != t3 or ex2 != t3:
                problems.append(f"示例句数 ①{ex1} ②{ex2}，应为每题各 1 条（共 {t3} 条）")
            if slots != t3 * 3:
                problems.append(f"信息槽 {slots} ≠ 任务3 道数×3 = {t3 * 3}（每题三个槽）")
            if rub != t3:
                problems.append(f"评分要点 {rub} ≠ 任务3 道数 {t3}（每题一份）")
            if 'id="exp"' not in html:
                problems.append("缺少展开挑战题按钮 id=\"exp\"")
            tp = check_t3_distinct(html, args.allow_placeholder)
            if args.allow_placeholder:
                tp = [x for x in tp if "__" not in x]
            problems += tp

    if problems:
        print("\n❌ 有问题：")
        for x in problems:
            print("  - " + x)
        return 1
    print("\n✅ 全部通过")
    return 0


if __name__ == "__main__":
    sys.exit(main())
