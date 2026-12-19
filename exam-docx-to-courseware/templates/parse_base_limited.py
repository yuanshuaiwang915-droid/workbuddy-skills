# -*- coding: utf-8 -*-
"""生成 work/base.json —— 限时训练5（阅读 A—D + 七选五 + 完形 + 语法填空，共 45 题）

两份原件分工（本卷没有「解析内嵌【答案】」的整卷解析版）：
  原卷版.docx = 限时训练5.docx        —— 正文、题干、选项、空位的核对依据
  解析版.docx = 限时训练5 答案.docx   —— 答案（"N. 答案：X"）与自带解析（题意 / 解析 / 选项分析）

已知原件瑕疵（已在代码中处理）：
  * 第 24、28、32 题的题干在 docx 里丢了题号（每篇第一题都丢了），按篇内期望题号补齐；
  * 完形与语法填空的空位在原卷里不是下划线，而是「空白 + 数字 + 空白」，需按区间还原成 {{n}}。
"""
import json, re
from pathlib import Path
import docx

BASE = Path(__file__).resolve().parent
PAPER = BASE / "work/sources/原卷版.docx"
ANALYSIS = BASE / "work/sources/解析版.docx"

# 各节期望题号
RANGES = {
    "A": (21, 23), "B": (24, 27), "C": (28, 31), "D": (32, 35),
    "S": (36, 40), "E": (41, 55), "G": (56, 65),
}
TITLES = {
    "A": "阅读 A 篇 · 柏林马拉松参赛指南",
    "B": "阅读 B 篇 · 张桂梅与华坪女高",
    "C": "阅读 C 篇 · 「棉花糖」行星 WASP-107b",
    "D": "阅读 D 篇 · 用冰「打印」人工血管",
    "S": "七选五 · 老年犬的照护",
    "E": "完形填空 · Kate 的娃娃订单",
    "G": "语法填空 · 三星堆新馆",
}
OPT_SPLIT = re.compile(r"(?=[A-D][.．])")   # 只在「字母 + 句点」处切，避免切断真实单词
Q_HEAD = re.compile(r"^(\d{1,2})[.．]\s*(.*)$")
OPT_HEAD = re.compile(r"^[A-D][.．]")


def paras(path):
    return [p.text for p in docx.Document(str(path)).paragraphs]


def squeeze(t):
    return " ".join(t.split())


def split_options(s):
    out = {}
    for part in [x.strip() for x in OPT_SPLIT.split(s) if x.strip()]:
        m = re.match(r"^([A-D])[.．]\s*(.*)$", part)
        if m:
            out[m.group(1)] = m.group(2).strip()
    return dict(sorted(out.items()))


def cut_stem_options(t):
    stem, opts = t, {}
    m = OPT_SPLIT.search(t)
    if m and m.start() > 0:
        stem, opts = t[:m.start()], split_options(t[m.start():])
    return stem.strip(), opts


def blankize(t, lo, hi):
    """原卷的完形／语法填空空位是「数字被空白夹住」（少数带下划线），还原成 {{n}}"""
    def ok(n):
        return lo <= int(n) <= hi

    def rep(m):
        return "{{%s}}" % m.group(1) if ok(m.group(1)) else m.group(0)

    t = re.sub(r"(?<![\w.])(\d{1,2})_{2,}(?=\s*\()", rep, t)                     # 59__(offer)
    t = re.sub(r"(?<![\w.])(\d{1,2})(?=\s*(?:\(|[A-Za-z]|[.,;:]|$))", rep, t)   # 「  41   was」／段首「40   Spend」／段末「…behavior.   37」
    t = " ".join(t.split())
    t = re.sub(r"\s+([.,;:])", r"\1", t)
    return t


def stem_of(paras_text, qid):
    """取包含该空位的句子作为小题题干"""
    pat = "{{%s}}" % qid
    for p in paras_text:
        if pat in p:
            for s in re.split(r"(?<=[.!?])\s+", p):
                if pat in s:
                    return s.strip()
    return ""


# ============================================================ 原卷版
P_RAW = paras(PAPER)
P_TXT = [squeeze(t) for t in P_RAW]
assert len(P_RAW) > 100


def find(pred, start=0):
    for i in range(start, len(P_TXT)):
        if pred(P_TXT[i]):
            return i
    return -1


iA = find(lambda t: t == "A")
iB = find(lambda t: t == "B", iA + 1)
iC = find(lambda t: t == "C", iB + 1)
iD = find(lambda t: t == "D", iC + 1)
iS = find(lambda t: t == "【七选五】")
iE = find(lambda t: t == "【完形】")
iG = find(lambda t: t == "【语法填空】")
assert 0 < iA < iB < iC < iD < iS < iE < iG, (iA, iB, iC, iD, iS, iE, iG)

BOUND = {"A": (iA, iB), "B": (iB, iC), "C": (iC, iD), "D": (iD, iS),
         "S": (iS, iE), "E": (iE, iG), "G": (iG, len(P_TXT))}


# ---------------------------------------------------------- 阅读 A—D
def parse_reading(sid, start, stop):
    lo, hi = RANGES[sid]
    expect = [str(n) for n in range(lo, hi + 1)]
    paras_out, questions = [], []
    used = set()
    i = start + 1
    while i < stop:
        t = P_TXT[i]
        if not t:
            i += 1
            continue
        if OPT_HEAD.match(t):
            assert questions, "段落 %d 的选项没有归属题目：%s" % (i, t[:60])
            questions[-1]["options"].update(split_options(t))
            i += 1
            continue
        m = Q_HEAD.match(t)
        if m and not OPT_HEAD.match(m.group(2)):
            qid = m.group(1)
            stem, opts = cut_stem_options(m.group(2))
            assert qid in expect and qid not in used, "意外题号 %s @%d" % (qid, i)
            used.add(qid)
            questions.append({"id": qid, "stem": stem, "options": opts})
            i += 1
            continue
        if t.endswith("?") and t not in used:
            # 原卷丢了题号的题干（24 / 28 / 32）——按篇内顺序补
            rest = [x for x in expect if x not in used]
            assert rest, "多出一个无题号题干 @%d: %s" % (i, t[:60])
            used.add(rest[0])
            questions.append({"id": rest[0], "stem": t, "options": {}})
            i += 1
            continue
        paras_out.append(t)
        i += 1
    assert sorted(used, key=int) == expect, (sid, sorted(used, key=int), expect)
    return paras_out, questions


# ---------------------------------------------------------- 七选五
def parse_seven(start, stop):
    lo, hi = RANGES["S"]
    paras_out, shared = [], {}
    i = start + 1
    while i < stop:
        t = P_TXT[i]
        if not t:
            i += 1
            continue
        m = re.match(r"^([A-G])[.．]\s*(.*)$", t)
        if m:
            shared[m.group(1)] = m.group(2).strip()
            i += 1
            continue
        paras_out.append(blankize(t, lo, hi))
        i += 1
    return paras_out, dict(sorted(shared.items()))


# ---------------------------------------------------------- 完形 / 语法填空
def parse_fill(sid, start, stop):
    lo, hi = RANGES[sid]
    paras_out, qopts = [], {}
    i = start + 1
    while i < stop:
        t = P_TXT[i]
        if not t:
            i += 1
            continue
        m = re.match(r"^(\d{1,2})[.．]\s*([A-D][.．].*)$", t)
        if m:
            qopts[m.group(1)] = split_options(m.group(2))
            i += 1
            continue
        paras_out.append(blankize(t, lo, hi))
        i += 1
    return paras_out, qopts


# ============================================================ 解析版：答案 + 自带解析
A_RAW = paras(ANALYSIS)
A_TXT = [squeeze(t) for t in A_RAW]

KEY, EXPL = {}, {}
ANS_HEAD = re.compile(r"^(\d{1,2})[.．]\s*答案\s*[:：]\s*(.+)$")
cur = None
for t in A_TXT:
    if not t:
        continue
    m = ANS_HEAD.match(t)
    if m:
        cur = m.group(1)
        ans = m.group(2).strip()
        a2 = re.match(r"^([A-D])[.．]\s*(.*)$", ans)   # 完形：「B. Excitement」
        KEY[cur] = (a2.group(1) if a2 else ans)
        EXPL[cur] = []
        continue
    if cur:
        EXPL[cur].append(t)
EXPL = {k: "\n".join(v).strip() for k, v in EXPL.items()}

# 汇总行（与逐题解析互为独立的两条解析路径）
SUM_LETTERS, SUM_GRAMMAR = {}, []
for t in A_TXT[:10]:
    for m in re.finditer(r"(\d{1,2})\s*-\s*(\d{1,2})\s*([A-H]{2,})", t):
        a, b, letters = int(m.group(1)), int(m.group(2)), m.group(3)
        assert b - a + 1 == len(letters), t
        for k, ch in enumerate(letters):
            SUM_LETTERS[str(a + k)] = ch
# 语法填空汇总行的数字标签有缺失（56、61 丢了），按顺序与 56—65 对齐
skim = " ".join(A_TXT[4:7]).replace("　", " ")
plain = re.sub(r"^\s*语法填空\s*[：:]\s*", "", skim)
SUM_GRAMMAR = [x.strip() for x in re.sub(r"\d{1,2}\s*[.．]", "|", plain).split("|") if x.strip()]
if len(SUM_GRAMMAR) == 9:
    for idx, tk in enumerate(SUM_GRAMMAR):   # 56、61 两个标签丢了，会出现一个合并 token
        parts = tk.split()
        if len(parts) == 2:
            SUM_GRAMMAR = SUM_GRAMMAR[:idx] + parts + SUM_GRAMMAR[idx + 1:]
            break
assert len(SUM_GRAMMAR) == 10, SUM_GRAMMAR
for n, w in zip(range(56, 66), SUM_GRAMMAR):
    SUM_LETTERS[str(n)] = w

# ============================================================ 组装 sections
sections, answers = [], {}

for sid in ["A", "B", "C", "D"]:
    start, stop = BOUND[sid]
    ptext, qs = parse_reading(sid, start, stop)
    for k, q in enumerate(qs):
        q["answer"] = KEY.get(q["id"], "")
        q["doc_analysis"] = EXPL.get(q["id"], "")
        assert len(q["options"]) == 4, (q["id"], sorted(q["options"]))
    sections.append({
        "id": sid, "kind": "reading", "title": TITLES[sid], "expected_option_count": 4,
        "paragraphs": [{"id": "%s-p%d" % (sid, n + 1), "text": t} for n, t in enumerate(ptext)],
        "questions": qs,
    })

ptext, shared = parse_seven(*BOUND["S"])
sections.append({
    "id": "S", "kind": "seven", "title": TITLES["S"], "expected_option_count": 7,
    "shared_options": shared,
    "paragraphs": [{"id": "S-p%d" % (n + 1), "text": t} for n, t in enumerate(ptext)],
    "questions": [{"id": str(n), "stem": "", "answer": KEY.get(str(n), ""),
                   "options": shared, "doc_analysis": EXPL.get(str(n), "")} for n in range(36, 41)],
})

ptext, qopts = parse_fill("E", *BOUND["E"])
sections.append({
    "id": "E", "kind": "cloze", "title": TITLES["E"], "expected_option_count": 4,
    "paragraphs": [{"id": "E-p%d" % (n + 1), "text": t} for n, t in enumerate(ptext)],
    "questions": [{"id": str(n), "stem": stem_of(ptext, n), "options": qopts.get(str(n), {}),
                   "answer": KEY.get(str(n), ""), "doc_analysis": EXPL.get(str(n), "")}
                  for n in range(41, 56)],
})

ptext, _ = parse_fill("G", *BOUND["G"])
sections.append({
    "id": "G", "kind": "grammar", "title": TITLES["G"], "expected_option_count": 0,
    "paragraphs": [{"id": "G-p%d" % (n + 1), "text": t} for n, t in enumerate(ptext)],
    "questions": [{"id": str(n), "stem": stem_of(ptext, n), "options": {},
                   "answer": KEY.get(str(n), ""), "doc_analysis": EXPL.get(str(n), "")}
                  for n in range(56, 66)],
})

# 篇章小标题
HEADINGS = {"A-p1", "A-p2", "A-p4", "A-p9", "A-p11"}   # Berlin Marathon 指南的四个栏目小标题
for s in sections:
    for p in s["paragraphs"]:
        if p["id"] in HEADINGS:
            p["role"] = "heading"
    for q in s["questions"]:
        answers[q["id"]] = q["answer"]

out = {"sections": sections, "answers": answers}
(BASE / "work/base.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")

# ============================================================ 自检报告
rep, cross = [], []
for s in sections:
    rep.append("")
    rep.append("=== %s %s (%s) paras=%d qs=%d" % (s["id"], s["title"], s["kind"], len(s["paragraphs"]), len(s["questions"])))
    for p in s["paragraphs"]:
        rep.append("   %s%s | %s" % (p["id"], "[H]" if p.get("role") == "heading" else "", p["text"][:150]))
    for q in s["questions"]:
        bad = []
        if not q["answer"]:
            bad.append("NO_ANSWER")
        if not q["doc_analysis"]:
            bad.append("NO_ANALYSIS")
        if s["kind"] in ("reading", "cloze") and len(q["options"]) != 4:
            bad.append("OPTS=%d %s" % (len(q["options"]), sorted(q["options"])))
        if s["kind"] in ("cloze", "grammar") and "{{%s}}" % q["id"] not in q["stem"]:
            bad.append("NO_BLANK_STEM")
        if bad:
            rep.append("  !! %s %s" % (q["id"], ",".join(bad)))
        rep.append("  %s ans=%s opts=%s stem=%s" % (q["id"], q["answer"], "".join(sorted(q["options"])), q["stem"][:100]))
print("sections=%d questions=%d" % (len(sections), sum(len(s["questions"]) for s in sections)))
print("answers:", " ".join("%s=%s" % (k, v) for k, v in answers.items()))

# 两条独立解析路径比对
for k in map(str, range(21, 66)):
    a, b = answers.get(k, ""), SUM_LETTERS.get(k, "")
    if a != b:
        cross.append("%s: per-question=%r summary=%r" % (k, a, b))
rep.append("")
rep.append("== 逐题解析 vs 汇总行 差异：%s" % (cross or "无"))
(BASE / "work/base_report.txt").write_text("\n".join(rep), encoding="utf-8")
print("cross-diff:", cross or "none")
