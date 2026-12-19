# -*- coding: utf-8 -*-
"""生成 work/base.json：从解析版 docx 机械提取篇章、题目、选项、答案、文档自带解析。"""
import json, re
from pathlib import Path

BASE = Path(__file__).resolve().parent   # 项目工作目录：脚本放在 <卷名> 根目录下
SRC = BASE / "work/raw/analysis/extracted.json"
blocks = json.loads(SRC.read_text(encoding="utf-8"))["blocks"]
TXT = [" ".join(b["text"].split()) for b in blocks if b["type"] == "paragraph"]

def startswith_single(t, pat):
    return re.match(pat, t) is not None

def idx(pred, start=0):
    for i in range(start, len(TXT)):
        if pred(TXT[i]):
            return i
    return -1

I = {}
I["reading"] = idx(lambda t: startswith_single(t, r"^第二部分\s*阅读理解"))
I["seven"]   = idx(lambda t: startswith_single(t, r"^第二节（共5小题"))
I["cloze"]   = idx(lambda t: startswith_single(t, r"^第一节\s*完形填空"))
I["grammar"] = idx(lambda t: startswith_single(t, r"^第二节语法填空"))
I["writing"] = idx(lambda t: startswith_single(t, r"^第四部分|^第一节应用文写作"))
assert all(v > 0 for v in I.values()), I

OPT_SPLIT = re.compile(r"(?=[A-D]\.)")   # 只在“字母+句点”处切，避免把 IPSC week 这类词切断
Q_HEAD = re.compile(r"^(\d{1,2})[\.\s]+(.*)$")
ANS_LINE = re.compile(r"^【答案】(.*)$")
QEXPL = re.compile(r"^【(\d{1,2})题详解】$")

def split_options(s):
    s = re.sub(r"^\d{1,2}[\.\s]+", "", s.strip())
    out = {}
    for p in [x.strip() for x in OPT_SPLIT.split(s) if x.strip()]:
        m = re.match(r"^([A-H])[\.\s]\s*(.*)$", p)
        if m:
            out[m.group(1)] = m.group(2).strip()
    return dict(sorted(out.items()))

def cut_stem_options(t):
    """把 '21. stem A. x B. y' 拆成 stem 与 options"""
    stem, opts = t, {}
    m = OPT_SPLIT.search(t)
    if m and m.start() > 0:
        stem, opts = t[:m.start()], split_options(t[m.start():])
    return stem.strip(), opts

# ---------------- 各节正文终点：首个「【答案】」 ----------------
def content_end(start, stop):
    for i in range(start, stop):
        if TXT[i].startswith("【答案】"):
            return i
    return stop

# ---------------- 答案解析：全卷答案 + 逐题详解 ----------------
ANSWERS, EXPL = {}, {}
cur_q = None
for i, t in enumerate(TXT):
    m = ANS_LINE.match(t)
    if m:
        tail = m.group(1)
        # 语法填空答案区：答案可能是单词／短语，且续行分散在后续块
        if re.search(r"\b5[6-9]\.|\b6[0-5]\.", t) and not re.search(r"\b5[6-9]\.\s*[A-Z]\b", t):
            buf = tail
            j = i + 1
            while j < len(TXT) and TXT[j] and not TXT[j].startswith("【"):
                buf += " " + TXT[j]
                j += 1
            for a in re.finditer(r"(\d{1,2})\.\s*(.+?)(?=\s+\d{1,2}\.\s|$)", " ".join(buf.split())):
                if 56 <= int(a.group(1)) <= 65:
                    ANSWERS[a.group(1)] = a.group(2).strip()
        for a in re.finditer(r"(\d{1,2})[\.\s]+([A-Z])\b", tail):
            ANSWERS.setdefault(a.group(1), a.group(2))
        cur_q = None
        continue
    m = QEXPL.match(t)
    if m:
        cur_q = m.group(1)
        EXPL[cur_q] = ""
        continue
    if cur_q and t and not t.startswith("【"):
        EXPL[cur_q] = (EXPL[cur_q] + " " + t).strip()
        continue
    if t.startswith("【"):
        cur_q = None

# ---------------- 阅读 A-D ----------------
sections = []
passages = []
i, end = I["reading"], I["seven"]
cur = None
while i < end:
    t = TXT[i]
    if t in ("A", "B", "C", "D") and (cur is None or cur["questions"]):
        cur = {"label": t, "paras": [], "questions": []}
        passages.append(cur)
        i += 1
        continue
    if not t or startswith_single(t, r"^第一节（共15小题|^阅读下面短文|^第二部分"):
        i += 1
        continue
    if t.startswith("【"):
        # 第一题答案出现后，本段正文结束，跳到下一篇
        i += 1
        continue
    mq = Q_HEAD.match(t)
    if mq and cur is not None and not re.match(r"^[A-D][\.\s]", t):
        stem, opts = cut_stem_options(mq.group(2))
        cur["questions"].append({"id": mq.group(1), "stem": stem, "options": opts})
        i += 1
        while i < end and re.match(r"^[A-D][\.\s]", TXT[i]):
            cur["questions"][-1]["options"].update(split_options(TXT[i]))
            i += 1
        continue
    if cur is not None and cur["questions"]:
        # 题目已开始，后面是解析 —— 丢弃
        i += 1
        continue
    if cur is not None:
        cur["paras"].append(t)
    i += 1

for p in passages:
    pid = p["label"]
    sq = []
    for n, q in enumerate(p["questions"]):
        q["answer"] = ANSWERS.get(q["id"], "")
        q["doc_analysis"] = EXPL.get(q["id"], "")
        sq.append(q)
    sections.append({
        "id": pid, "kind": "reading", "title": "阅读理解 " + pid,
        "expected_option_count": 4,
        "paragraphs": [{"id": "%s-p%d" % (pid, n + 1), "text": t} for n, t in enumerate(p["paras"])],
        "questions": sq,
    })

# ---------------- 阅读 A 的小标题角色 ----------------
AHEAD = {"INTERNATIONAL PUBLIC SPEAKING COMPETITION", "KEY FACTS", "IN BRIEF", "THE DATES", "WHAT TO EXPECT"}

# ---------------- 七选五 ----------------
i, end = I["seven"], content_end(I["seven"], I["cloze"])
paras, shared = [], {}
while i < end:
    t = TXT[i]
    if not t or startswith_single(t, r"^第二节（共5小题|^根据短文内容|^第三部分") or t.startswith("【"):
        i += 1
        continue
    m = re.match(r"^([A-G])\.\s*(.*)$", t)
    if m:
        shared[m.group(1)] = m.group(2).strip()
        i += 1
        continue
    if Q_HEAD.match(t) and not re.search(r"_{3,}|\{\{", t):
        i += 1
        continue
    paras.append(re.sub(r"_{2,}\s*(\d{1,2})\s*_{2,}", r"{{\1}}", t))
    i += 1

sections.append({
    "id": "S", "kind": "seven", "title": "七选五",
    "expected_option_count": 7, "shared_options": dict(sorted(shared.items())),
    "paragraphs": [{"id": "S-p%d" % (n + 1), "text": t} for n, t in enumerate(paras)],
    "questions": [{"id": str(n), "answer": ANSWERS.get(str(n), ""),
                   "options": dict(sorted(shared.items())),
                   "doc_analysis": EXPL.get(str(n), "")} for n in range(36, 41)],
})

# ---------------- 完形 ----------------
def parse_fill(start, end, kind, sid, trange, skip):
    paras, qopts, qstem = [], {}, {}
    i = start
    while i < end:
        t = TXT[i]
        if not t or any(startswith_single(t, p) for p in skip) or t.startswith("【"):
            i += 1
            continue
        mfull = re.match(r"^(\d{1,2})\.\s+(.*)$", t)
        if mfull and re.match(r"^[A-D][\.\s]", mfull.group(2)) and not re.search(r"_{3,}|\{\{", t):
            qopts[mfull.group(1)] = split_options(mfull.group(2))
            i += 1
            continue
        body = re.sub(r"_{2,}\s*(\d{1,2})\s*_{2,}", r"{{\1}}", t)
        paras.append(body)
        i += 1
    return paras, qopts

skip_cloze = [r"^第一节\s*完形填空", r"^阅读下面短文", r"^第三部分", r"^第二节语法填空", r"^非选择题部分", r"^注意："]
paras, qopts = parse_fill(I["cloze"], content_end(I["cloze"], I["grammar"]), "cloze", "E", range(41, 56), skip_cloze)

def stem_of(paras, qid, width=0):
    pat = "{{%s}}" % qid
    for p in paras:
        if pat in p:
            # 取包含空位的句子
            segs = re.split(r"(?<=[.!?])\s+", p)
            for s in segs:
                if pat in s:
                    s = s.replace(pat, "____")
                    return s.strip()
    return ""

sections.append({
    "id": "E", "kind": "cloze", "title": "完形填空", "expected_option_count": 4,
    "paragraphs": [{"id": "E-p%d" % (n + 1), "text": t} for n, t in enumerate(paras)],
    "questions": [{"id": str(n), "stem": stem_of(paras, n), "options": qopts.get(str(n), {}),
                   "answer": ANSWERS.get(str(n), ""), "doc_analysis": EXPL.get(str(n), "")}
                  for n in range(41, 56)],
})

# ---------------- 语法填空 ----------------
skip_gram = [r"^第二节语法填空", r"^阅读下面短文", r"^第四部分", r"^第一节应用文写作", r"^注意：", r"^非选择题部分"]
gparas, _ = parse_fill(I["grammar"], content_end(I["grammar"], I["writing"]), "grammar", "G", range(56, 66), skip_gram)
sections.append({
    "id": "G", "kind": "grammar", "title": "语法填空", "expected_option_count": 0,
    "paragraphs": [{"id": "G-p%d" % (n + 1), "text": t} for n, t in enumerate(gparas)],
    "questions": [{"id": str(n), "stem": stem_of(gparas, n), "options": {},
                   "answer": ANSWERS.get(str(n), ""), "doc_analysis": EXPL.get(str(n), "")}
                  for n in range(56, 66)],
})

# ---------------- 标记阅读 A 小标题 ----------------
for s in sections:
    if s["id"] == "A":
        for p in s["paragraphs"]:
            if p["text"] in AHEAD:
                p["role"] = "heading"

out = {"sections": sections, "answers": ANSWERS}
(BASE / "work/base.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")

# ---------------- 自检报告 ----------------
rep = []
rep.append("answers(21-65): " + " ".join("%s=%s" % (k, ANSWERS.get(k, "?")) for k in map(str, range(21, 66))))
for s in sections:
    rep.append("")
    rep.append("=== %s %s (%s) paras=%d qs=%d" % (s["id"], s["title"], s["kind"], len(s["paragraphs"]), len(s["questions"])))
    for q in s["questions"]:
        bad = []
        if not q["answer"]:
            bad.append("NO_ANSWER")
        if not q["doc_analysis"]:
            bad.append("NO_ANALYSIS")
        if s["kind"] in ("reading", "cloze") and len(q["options"]) != s["expected_option_count"]:
            bad.append("OPTS=%d" % len(q["options"]))
        if s["kind"] == "grammar" and "____" not in q["stem"]:
            bad.append("NO_BLANK_STEM")
        if bad:
            rep.append("  !! %s %s | stem=%s" % (q["id"], ",".join(bad), q["stem"][:70]))
    for p in s["paragraphs"]:
        rep.append("   %s%s | %s" % (p["id"], "[H]" if p.get("role") == "heading" else "", p["text"][:110]))
(BASE / "work/base_report.txt").write_text("\n".join(rep), encoding="utf-8")
print("sections=%d questions=%d" % (len(sections), sum(len(s["questions"]) for s in sections)))
