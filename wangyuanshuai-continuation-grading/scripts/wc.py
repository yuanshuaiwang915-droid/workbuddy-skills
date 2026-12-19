# -*- coding: utf-8 -*-
"""高考读后续写词数实算（据 rubric-25.md §6，H1—H3 的前置条件）。

规则（照 §6 词数统计规则 1—6 实现）：
  1. 只算学生续写正文，两个给定的段首句不计入（自动剥除并单列其词数）
  2. 连写形式按一个词计：well-known / don't / It's 各计 1 词（空白切分天然满足）
  3. 阿拉伯数字、人名、地名按一个词计
  4. 必须实算，不许目测 —— 本脚本就是那个"实算"
  5. 报告须写明 word_count=<正文词数>，已扣除段首句 <N> 词
  6. [无法识别] 片段不参与计数，须注明

用法：
    python wc.py 学生续写.txt
    python wc.py 学生续写.txt --openings "Tom waited at the door." --openings "Then she saw the letter."
    python wc.py 学生续写.txt --openings-file 段首句.txt --json
    echo "..." | python wc.py - --openings-file 段首句.txt
"""
import argparse
import json
import re
import sys

UNRECOGNIZED = re.compile(r"\[\s*无法识别[^\]]*\]")
TOKEN = re.compile(r"[A-Za-z0-9]")


def load_text(path):
    if path == "-":
        return sys.stdin.read()
    with open(path, encoding="utf-8") as f:
        return f.read()


def norm(s):
    """归一化：破折号两侧不带空格时会被算成一个词，先换成空格（与「作文批改单」同口径）。"""
    for dash in ("\u2014", "\u2013", "\u2015"):
        s = s.replace(dash, " ")
    return s.replace("\u00a0", " ")


def wc(s):
    return len([w for w in norm(s).split() if TOKEN.search(w)])


def norm_tok(t):
    """去掉 token 首尾标点再比较：学生的段首句末尾常写成逗号或大写不同，词序列一致即可识别。"""
    return re.sub(r"^[^\w']+|[^\w']+$", "", t).lower()


def strip_openings(text, openings):
    """段首句常出现在 P1/P2 的开头，先按词序列剥除（对标点不敏感，每句只剥第一个匹配位置）。"""
    spans = [m.span() for m in re.finditer(r"\S+", text)]
    keys = [norm_tok(text[a:b]) for a, b in spans]
    keep = [True] * len(spans)
    n_op = 0
    for op in openings:
        want = [norm_tok(x) for x in re.findall(r"\S+", op)]
        want = [w for w in want if w]
        if not want:
            continue
        hit = None
        for i in range(len(keys) - len(want) + 1):
            if keys[i:i + len(want)] == want:
                hit = i
                break
        if hit is None:
            continue
        for j in range(hit, hit + len(want)):
            keep[j] = False
        n_op += 1
    gaps = [i for i, k in enumerate(keep) if not k]
    # 用等长哨兵替换而非拼接，原文本里的换行与空白一概保留（否则段落结构会被压平）
    out = text
    for i in gaps:
        a, b = spans[i]
        out = out[:a] + "\x00" * (b - a) + out[b:]
    removed = " ".join(text[spans[i][0]:spans[i][1]] for i in gaps)
    return out.replace("\x00", ""), wc(removed), n_op


def paragraphs(text):
    blocks = [b.strip() for b in re.split(r"\n\s*\n", text) if b.strip()]
    return [b for b in blocks if wc(b)]


def main():
    ap = argparse.ArgumentParser(description="读后续写词数实算（扣除段首句）")
    ap.add_argument("file", help="学生续写文本；- 表示读 stdin")
    ap.add_argument("--openings", action="append", default=[],
                    help="给定的段首句（可重复两次）")
    ap.add_argument("--openings-file", help="段首句文件，一行一个")
    ap.add_argument("--require", type=int, default=150, help="题面要求词数，默认 150")
    ap.add_argument("--json", action="store_true", help="输出 JSON")
    a = ap.parse_args()

    raw = load_text(a.file)
    ops = list(a.openings)
    if a.openings_file:
        ops += [l.strip() for l in load_text(a.openings_file).splitlines() if l.strip()]

    n_unrec = len(UNRECOGNIZED.findall(raw))
    clean = UNRECOGNIZED.sub(" ", raw)

    # 段首句可能单独成行给出，也可能已写在正文开头两种情况都要扣掉
    body, op_words, n_stripped = strip_openings(clean, ops)
    raw_with_ops = wc(clean)
    body_words = wc(body)
    assert body_words + op_words == raw_with_ops, "剥除段首句后词数不平"

    paras = [wc(p) for p in paragraphs(body)]
    r = {
        "word_count": body_words,
        "openings_words": op_words,
        "openings_given": len(ops),
        "openings_stripped_from_body": n_stripped,
        "unrecognized_segments": n_unrec,
        "paragraphs": paras,
        "requirement": a.require,
    }

    hits = []
    if body_words < 130:
        hits.append(("H1", "词数 <130：总分减 2 分（正式口径）", 2))
    if body_words < 110:
        hits.append(("H2", "词数 <110：在 H1 基础上再扣 1 分（累计 3 分）【推断】", 3))
    if body_words <= 90:
        hits.append(("H3", "词数 ≤90：总分封顶 15 分（不超第三档）【推断】", None))
    if len(paras) != 2:
        hits.append(("H4", "段数 ≠2：未写成两段/漏写一段，扣 3 分【推断】", 3))
    if len(paras) == 2 and max(paras) >= sum(paras) * 2 / 3:
        hits.append(("B/-/-", "两段严重失衡（一段 ≥2/3）：Structure 维度 -0.5", 0.5))
    r["penalty_hits"] = [{"code": c, "note": n, "points": p} for c, n, p in hits]

    if a.json:
        print(json.dumps(r, ensure_ascii=False, indent=2))
        return

    print("=" * 56)
    print("读后续写词数实算（rubric-25 · §6）")
    print("=" * 56)
    print("正文词数        : %d 词（不含段首句）" % body_words)
    print("已扣除段首句    : %d 词（给定 %d 句，正文内联剥除 %d 句）"
          % (op_words, len(ops), n_stripped))
    print("含段首句总词数  : %d 词" % raw_with_ops)
    print("题面要求        : %d 词%s"
          % (a.require, "（达标）" if body_words >= a.require * 0.9 else "（★ 低于要求）"))
    print("段落分布        : " + " ／ ".join("P%d %d 词" % (i + 1, w) for i, w in enumerate(paras)))
    print("[无法识别] 片段 : %d 处（不参与计数，须在报告中注明）" % n_unrec)
    print("-" * 56)
    if not hits:
        print("硬伤判定        : 无 词数类硬伤")
    else:
        print("硬伤判定        :")
        for c, n, p in hits:
            print("   [%s] %s" % (c, n))
    print("-" * 56)
    print("报告必须明示    : word_count=%d，已扣除段首句 %d 词" % (body_words, op_words))


if __name__ == "__main__":
    main()
