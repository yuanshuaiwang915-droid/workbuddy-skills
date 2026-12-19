#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
paper_metrics.py —— 高中英语模拟卷命题质量评分的「机检」工具（配合 paperevaluation skill）

子命令
  docx2txt  <in.docx> <out.txt>                     把试卷/答案 docx 导出为纯文本（段落＋表格）
  kbbuild   <课标词汇表.docx> [out.json]             构建课标词表（默认写到 assets/kebiao.json）
  wc        <txt> --segs "A篇=6-16;B篇=26-35"        各篇词数 + 阈值判定（行号 1-based 闭区间）
  newword   <txt> --segs "..." [--noted a,b]         生词率（先做词形还原，课标词变形不算生词）
  cloze     <txt>                                    完形/语填挖空间隔（识别 41 / __41__ 空号）
  dist      <txt> [--range 21-35]                    答案字母分布

示例
  PY=/Users/sunsanwu/.workbuddy/binaries/python/envs/default/bin/python
  $PY paper_metrics.py docx2txt 试卷.docx /tmp/paper.txt
  $PY paper_metrics.py wc /tmp/paper.txt --segs "A篇=7-16;B篇=27-35;C篇=52-58;D篇=70-75;七选五=92-96;完形=108-112;语填=130-135"
  $PY paper_metrics.py newword /tmp/paper.txt --segs "A篇=7-16" --noted "premiere,helium,unshackle"
  $PY paper_metrics.py cloze /tmp/paper.txt
  $PY paper_metrics.py dist /tmp/answer.txt --range 21-35
"""
import argparse, json, os, re, sys
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))
DEFAULT_KB_DOCX = "/Users/sunsanwu/Documents/高考课标词汇表.docx"
DEFAULT_KB_JSON = os.path.join(HERE, "..", "assets", "kebiao.json")

# B3 词数阈值（2026-10-03 修订）
THRESHOLDS = {"reading": (220, 350), "cloze": (200, 300), "grammar": (170, 240), "seven": (0, 9999)}

# ---------------------------------------------------------------- 词形还原
PRE = ["un", "in", "im", "il", "ir", "dis", "non", "re", "pre", "post", "over", "under", "mis",
       "anti", "co", "de", "en", "em", "inter", "multi", "semi", "sub", "super", "trans", "out",
       "up", "down", "fore", "mid", "pro", "extra", "auto", "bi", "counter", "micro", "mini",
       "neo", "pan", "tri", "ultra", "vice"]
SUF = ["ations", "ation", "ions", "ion", "ments", "ment", "ness", "ful", "less", "able", "ible", "ive", "ials",
       "ial", "ous", "ities", "ity", "ized", "izes", "izing", "ize", "ises", "ise", "ance",
       "ence", "ists", "ist", "ism", "ship", "hood", "ward", "wise", "like", "free", "ings",
       "ing", "ers", "er", "ors", "or", "est", "ed", "es", "s", "ly", "y", "ish", "ated", "ates",
       "ate", "en", "fy", "dom", "th", "als", "al", "ics", "ic", "age", "ancy", "ent", "ant",
       "ary", "ory", "some", "fold", "nesses"]
IRR = {"was": "be", "were": "be", "been": "be", "being": "be", "am": "be", "are": "be", "is": "be",
       "does": "do", "did": "do", "done": "do", "doing": "do", "don": "do", "had": "have",
       "has": "have", "women": "woman", "men": "man", "children": "child", "feet": "foot",
       "teeth": "tooth", "lives": "life", "better": "good", "best": "good", "worse": "bad",
       "worst": "bad", "further": "far", "made": "make", "met": "meet", "sat": "sit",
       "took": "take", "taken": "take", "brought": "bring", "grew": "grow", "grown": "grow",
       "kept": "keep", "found": "find", "said": "say", "won": "win", "began": "begin",
       "begun": "begin", "beginning": "begin", "chose": "choose", "chosen": "choose",
       "went": "go", "gone": "go", "saw": "see", "seen": "see", "hidden": "hide", "hid": "hide",
       "knew": "know", "known": "know", "thought": "think", "felt": "feel", "left": "leave",
       "meant": "mean", "paid": "pay", "laid": "lay", "led": "lead", "held": "hold",
       "sold": "sell", "told": "tell", "stood": "stand", "built": "build", "sent": "send",
       "spent": "spend", "lost": "lose", "got": "get", "came": "come", "planning": "plan",
       "using": "use", "running": "run", "stopped": "stop", "planned": "plan",
       "referred": "refer", "preferred": "prefer"}
CLITIC = ["n’t", "’t", "'t", "n't", "’re", "'re", "’ve", "'ve", "’ll", "'ll", "’d", "'d", "'s", "’s"]

# 义务教育阶段基础词（高中课标表通常不收，但显然不是生词）——一律不算生词
BASE = set("""
one ones once two twice three four five six seven eight nine ten eleven twelve thirteen
fifteen twenty thirty forty fifty sixty seventy eighty ninety hundred thousand million billion
dozen first second third fourth fifth sixth seventh eighth ninth tenth last next
yes yeah ok okay hello hi goodbye bye mom dad mum grandma grandpa baby kid kids
today tomorrow yesterday morning afternoon evening night week month year
food water air money home house room bed table chair door window
big small large little long short tall high low fast slow hot cold warm cool
""".split())


def candidates(w):
    out = {w}
    if w.endswith("s") and len(w) > 3:
        out |= {w[:-1], w[:-2] if w.endswith("es") else w}
    if w.endswith("es") and len(w) > 4:
        out |= {w[:-2], w[:-1]}
    if w.endswith("ied") and len(w) > 4:
        out.add(w[:-3] + "y")
    if w.endswith("ing") and len(w) > 5:
        out |= {w[:-3], w[:-3] + "e", w[:-4]}
    if w.endswith("ed") and len(w) > 4:
        out |= {w[:-2], w[:-1], w[:-3]}
    if w.endswith("ly") and len(w) > 4:
        out.add(w[:-2])
    if w.endswith("er") and len(w) > 4:
        out |= {w[:-2], w[:-1]}
    if w.endswith("est") and len(w) > 5:
        out |= {w[:-3], w[:-2]}
    for s in SUF:
        if len(w) > len(s) + 2 and w.endswith(s):
            b = w[:-len(s)]
            out |= {b, b + "e", b + "y", b[:-1] + "y", b[:-1]}
    for p in PRE:
        if len(w) > len(p) + 2 and w.startswith(p):
            b = w[len(p):]
            out |= {b, b + "e"}
    return out


def compound(w, kb):
    """复合词（footprint / worldwide / knockout）：两段都在课标表内 → 视为可推断"""
    for i in range(3, len(w) - 2):
        a, b = w[:i], w[i:]
        if a in kb and b in kb:
            return True
        if a in kb and in_kb(b, kb, 1):
            return True
    return False


def in_kb(w, kb, depth=3):
    """词形还原后能否回到课标词表：能 → 不算生词"""
    w = w.lower().strip("’'-")
    if not w or len(w) <= 2:
        return True
    if w in kb or w in IRR or w in BASE:
        return True
    for c in CLITIC:
        if w.endswith(c):
            stem = w[:-len(c)].strip("’'")
            if stem in kb or stem in IRR or stem in BASE:
                return True
    if depth <= 0:
        return False
    for c in candidates(w):
        if c in kb or c in IRR or in_kb(c, kb, depth - 1):
            return True
    if depth >= 2 and compound(w, kb):
        return True
    return False


def tokens(t):
    return re.findall(r"[A-Za-z][A-Za-z'’-]*", t)


# ---------------------------------------------------------------- 通用
def read_lines(path):
    return open(path, encoding="utf-8").read().split("\n")


def parse_segs(spec):
    """'A篇=6-16;B篇=26-35' → [('A篇', 6, 16), ...]（1-based 闭区间）"""
    segs = []
    for part in spec.split(";"):
        part = part.strip()
        if not part:
            continue
        name, rng = part.split("=")
        a, b = rng.split("-")
        segs.append((name.strip(), int(a), int(b)))
    return segs


def slice_text(lines, a, b):
    return "\n".join(lines[a - 1:b])


def load_kb(args_kb):
    path = args_kb or DEFAULT_KB_JSON
    if not os.path.exists(path):
        if os.path.exists(DEFAULT_KB_DOCX):
            path = build_kb(DEFAULT_KB_DOCX, path)
        else:
            sys.exit("找不到课标词表：请先运行 kbbuild，或确认 %s 存在" % DEFAULT_KB_DOCX)
    return set(json.load(open(path, encoding="utf-8")))


def build_kb(docx_path, out_path):
    from docx import Document
    d = Document(docx_path)
    words = set()

    def harvest(text):
        for piece in re.split(r"[/,;；（）()\s　]+", text.lower()):
            w = re.sub(r"[^a-z'’-]", "", piece)
            if len(w) > 1:
                words.add(w)

    for p in d.paragraphs:
        harvest(p.text)
    for tb in d.tables:
        for r in tb.rows:
            for c in r.cells:
                harvest(c.text)
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    json.dump(sorted(words), open(out_path, "w", encoding="utf-8"))
    print("课标词表已构建：%d 条 → %s" % (len(words), out_path))
    return out_path


# ---------------------------------------------------------------- 子命令
def cmd_docx2txt(a):
    from docx import Document
    from docx.table import Table
    from docx.text.paragraph import Paragraph

    def blocks(doc):
        for ch in doc.element.body.iterchildren():
            if ch.tag.endswith("}p"):
                yield Paragraph(ch, doc)
            elif ch.tag.endswith("}tbl"):
                yield Table(ch, doc)

    doc = Document(a.docx)
    out = open(a.out, "w", encoding="utf-8")
    for b in blocks(doc):
        if isinstance(b, Paragraph):
            out.write(b.text.rstrip() + "\n")
        else:
            for r in b.rows:
                out.write(" | ".join(c.text.strip() for c in r.cells) + "\n")
    out.close()
    print("已导出 %d 段/表行 → %s" % (len(doc.paragraphs), a.out))


def cmd_kbbuild(a):
    build_kb(a.docx, a.out or DEFAULT_KB_JSON)


def cmd_wc(a):
    lines = read_lines(a.txt)
    segs = parse_segs(a.segs)
    kinds = {"reading": "reading", "cloze": "cloze", "grammar": "grammar"}
    ok = 0
    print("%-8s %6s %14s %s" % ("语篇", "词数", "阈值", "判定"))
    for name, x, y in segs:
        t = slice_text(lines, x, y)
        n = len(tokens(t))
        kind = "reading"
        if "完形" in name:
            kind = "cloze"
        elif "语填" in name or "语法" in name:
            kind = "grammar"
        lo, hi = THRESHOLDS[kinds.get(kind, "reading")]
        good = lo <= n <= hi
        ok += 1 if good else 0
        print("%-8s %6d %14s %s" % (name, n, "%d—%d" % (lo, hi), "达标" if good else "不达标"))
    rate = ok / max(1, len(segs)) * 100
    score = 2 if rate >= 90 else (1 if rate >= 70 else 0)
    print("\n达标 %d/%d = %.0f%% → B3 = %d 分" % (ok, len(segs), rate, score))


def cmd_newword(a):
    lines = read_lines(a.txt)
    kb = load_kb(a.kb)
    noted = set(w.strip().lower() for w in (a.noted or "").split(",") if w.strip())
    segs = parse_segs(a.segs)
    tot_w = tot_u = 0
    print("%-8s %6s %8s %8s %s" % ("语篇", "总词", "生词型", "型符比", "判定"))
    for name, x, y in segs:
        t = slice_text(lines, x, y)
        ws = tokens(t)
        types = {}
        for w in ws:
            lw = w.lower()
            if len(lw) <= 2:
                continue
            if w[0].isupper() and lw not in kb:      # 专有名词：不计入分子分母
                continue
            if lw in noted:                          # 已加注：视为已处理
                continue
            if "-" in w:
                parts = [p for p in w.split("-") if len(p) > 2]
                if parts and all(in_kb(p, kb) for p in parts):
                    continue
            if in_kb(lw, kb):
                continue
            types[lw] = types.get(lw, 0) + 1
        n, u = len(ws), len(types)
        tot_w += n
        tot_u += u
        rate = u / max(1, n) * 100
        print("%-8s %6d %8d %7.1f%% %s" % (name, n, u, rate,
                                           "达标" if rate <= 3 else ("偏高" if rate <= 5 else "超标")))
        if types:
            print("         → " + ", ".join(sorted(types)[:40]))
    all_rate = tot_u / max(1, tot_w) * 100
    score = 3 if all_rate <= 3 else (2 if all_rate <= 5 else 0)
    print("\n全卷型符比 %.1f%%（%d/%d）→ 机械判定 B4 = %d 分" % (all_rate, tot_u, tot_w, score))
    print("注意：仍须人工复核「可推断 vs 必须加注」——有不可推断且未加注者，B4 直接记 0 分。")


def cmd_cloze(a):
    """挖空间隔：完形默认 41-55，语填默认 56-65；用 --nums 覆盖，--lines 限定行区间"""
    raw = open(a.txt, encoding="utf-8").read()
    if a.lines:
        lo_l, hi_l = [int(x) for x in a.lines.split("-")]
        raw = "\n".join(raw.split("\n")[lo_l - 1:hi_l])
    lo, hi = (41, 55) if not a.nums else [int(x) for x in a.nums.split("-")]
    nums_re = "|".join(str(n) for n in range(lo, hi + 1))
    pat = re.compile(r"(?:(?<=[\s_])|^)(%s)(?=[\s_.,;:])" % nums_re)
    hits = [int(m.group(1)) for m in pat.finditer(raw)]
    if not hits:
        sys.exit("未识别到空号：请用 --lines 指定正文行区间、--nums 指定空号范围（如 --nums 56-65）")
    # pat 含 1 个捕获组 → split 结果为 [文本, 空号, 文本, 空号, ...]，文本在偶数位
    slots = pat.split(raw)
    texts = slots[0::2]
    gaps = [len(t and tokens(t) or []) for t in texts[1:-1]]
    print("空号范围 %d—%d，识别到 %d 个空：%s" % (lo, hi, len(hits), hits))
    print("相邻空间隔（词）：", gaps)
    bad = [(i + lo, g) for i, g in enumerate(gaps) if g < 12]
    avg = sum(gaps) / max(1, len(gaps))
    print("\n平均间隔 %.1f 词；间隔 <12 词的有 %d 处：%s" % (avg, len(bad), bad))
    same = [n for i, n in enumerate(hits[:-1]) if hits[i + 1] == n + 1 and gaps[i] < 8]
    print("C6 判定：%s%s" % ("达标" if not bad else "不达标",
                             "" if not bad else "（间隔 <12 词）" + ("；疑似同句两空：" + str(same) if same else "")))
    print("提示：同句设两空另需肉眼确认——若某两空之间没有句号且在同一个句子内，即为同句两空。")


def cmd_dist(a):
    """答案分布：兼容 '21-23 DAB'、'21. A'、表格 '21 | A' 三种写法"""
    t = open(a.txt, encoding="utf-8").read()
    c = Counter()
    for m in re.finditer(r"\b(\d{2})\s*[-—~]\s*(\d{2})\s*[：:\s]\s*([A-G]{2,})", t):
        lo, hi, s = int(m.group(1)), int(m.group(2)), m.group(3)
        if hi - lo + 1 == len(s):
            for i, ch in enumerate(s):
                c[ch] += 1
    if not c:
        for m in re.finditer(r"\b(\d{2})\s*[.．、：:）\)\s]\s*([A-D])(?![a-z])", t):
            c[m.group(2)] += 1
    if a.range:
        # 精确重扫：仅在有 range 时按区间过滤（需题号，退回逐题模式）
        lo, hi = [int(x) for x in a.range.split("-")]
        c = Counter()
        for m in re.finditer(r"\b(\d{2})\s*[-—~]\s*(\d{2})\s*[：:\s]\s*([A-G]{2,})", t):
            a1, b1, s = int(m.group(1)), int(m.group(2)), m.group(3)
            for i, ch in enumerate(s):
                if lo <= a1 + i <= hi:
                    c[ch] += 1
        if not c:
            for m in re.finditer(r"\b(\d{2})\s*[.．、：:）\)\s]\s*([A-D])(?![a-z])", t):
                if lo <= int(m.group(1)) <= hi:
                    c[m.group(2)] += 1
    total = sum(c.values())
    if not total:
        sys.exit("未识别到答案：请确认文本含 '21-23 DAB' 或 '21. A' 形式的答案串")
    print("题数 %d，分布：" % total)
    for k in sorted(c):
        print("  %s：%d（%.0f%%）" % (k, c[k], c[k] / total * 100))
    print("E6 判定：%s" % ("均衡" if max(c.values()) / total <= 0.4 else "失衡（某选项占比过高）"))


def main():
    ap = argparse.ArgumentParser(description="高中英语模拟卷机检工具")
    sub = ap.add_subparsers(dest="cmd", required=True)

    p = sub.add_parser("docx2txt")
    p.add_argument("docx")
    p.add_argument("out")
    p.set_defaults(func=cmd_docx2txt)

    p = sub.add_parser("kbbuild")
    p.add_argument("docx")
    p.add_argument("out", nargs="?")
    p.set_defaults(func=cmd_kbbuild)

    p = sub.add_parser("wc")
    p.add_argument("txt")
    p.add_argument("--segs", required=True)
    p.set_defaults(func=cmd_wc)

    p = sub.add_parser("newword")
    p.add_argument("txt")
    p.add_argument("--segs", required=True)
    p.add_argument("--kb")
    p.add_argument("--noted", default="")
    p.set_defaults(func=cmd_newword)

    p = sub.add_parser("cloze")
    p.add_argument("txt")
    p.add_argument("--lines", help="正文行区间，如 108-112（完形）")
    p.add_argument("--nums", help="空号范围，如 41-55（完形）或 56-65（语填）")
    p.set_defaults(func=cmd_cloze)

    p = sub.add_parser("dist")
    p.add_argument("txt")
    p.add_argument("--range")
    p.set_defaults(func=cmd_dist)

    a = ap.parse_args()
    a.func(a)


if __name__ == "__main__":
    main()
