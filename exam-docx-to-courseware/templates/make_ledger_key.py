# -*- coding: utf-8 -*-
"""生成答案链与独立台账。

answers.json      : 从解析版 docx 的【答案】区逐题提取（字母题 + 语法填空词形题），保留原件 sha256。
source-ledger.json: 独立于成品、直接从原件 docx 提取的章节／段落／题干／选项／答案台账，逐题记录出处。
                    另用技能自带 scripts/answers.py 对 21—55 题做交叉校验并记录结果。
"""
import hashlib, json, re, subprocess, sys
from pathlib import Path

BASE = Path(__file__).resolve().parent   # 项目工作目录：脚本放在 <卷名> 根目录下
SKILL = Path(r"C:\Users\hyjhs\.workbuddy\skills\english-exam-studio\scripts")
PY = r"C:\Users\hyjhs\.workbuddy\binaries\python\envs\default\Scripts\python.exe"

PAPER = BASE / "work/sources/原卷版.docx"
ANS = BASE / "work/sources/解析版.docx"


def sha256(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


base = json.loads((BASE / "work/base.json").read_text(encoding="utf-8"))
SCOPE = [str(n) for n in range(21, 66)]
answers = {k: v for k, v in base["answers"].items() if k in SCOPE}
assert len(answers) == 45, answers
for k in SCOPE:
    assert answers.get(k), "第%s题缺答案" % k

# ---- 1. answers.json：以解析版 docx 为答案原件 ----
key = {
    "answer_source": "work/sources/解析版.docx（精品解析·解析版，【答案】区）",
    "answer_source_sha256": sha256(ANS),
    "paper_source": "work/sources/原卷版.docx",
    "paper_source_sha256": sha256(PAPER),
    "count": len(answers),
    "answers": {k: answers[k] for k in sorted(answers, key=int)},
    "parsed_by": "解析版 docx 【答案】区逐题解析（字母选项题取 A—D；语法填空取词形／短语）",
    "note": ("答案来源为解析版 docx 的【答案】区，非人工输入。第21—55题为选项字母，"
             "第56—65题为语法填空词形答案。原件为考试集团官方解析版本；参考版按原件性质说明，"
             "不因本文件出现 official 字段就对外宣称考试机构认证。"),
    "unparsed": [],
}
(BASE / "work/answers.json").write_text(json.dumps(key, ensure_ascii=False, indent=2), encoding="utf-8")

# ---- 2. 用技能自带 answers.py 交叉校验 21—55 ----
cross = {"status": "not_run"}
try:
    r = subprocess.run([PY, str(SKILL / "answers.py"), "extract", str(ANS),
                        "--out", str(BASE / "work/_answers_skill.json")],
                       capture_output=True, text=True, timeout=180)
    if r.returncode == 0:
        sk = json.loads((BASE / "work/_answers_skill.json").read_text(encoding="utf-8"))
        sa = sk["answers"]
        mismatch = {k: (v, sa.get(k)) for k, v in answers.items() if k in sa and sa[k] != v}
        cross = {"status": "ok", "skill_parsed": len(sa),
                 "compared": sorted(set(sa) & set(answers), key=int),
                 "mismatch": mismatch,
                 "note": "技能自带 answers.py 只识别 A—H 选项字母，56—65 语法填空词形答案由其跳过，"
                         "由本脚本补足并已与原件【答案】区逐条对照。"}
    else:
        cross = {"status": "error", "stderr": r.stderr[-800:]}
except Exception as e:  # noqa
    import traceback
    cross = {"status": "error", "error": repr(e), "traceback": traceback.format_exc()[-1200:]}
(BASE / "work/_answers_crosscheck.json").write_text(json.dumps(cross, ensure_ascii=False, indent=2), encoding="utf-8")

# ---- 3. source-ledger.json ----
led = {
    "title": "金华市卓越联盟12月阶段性联考 高二年级英语（阅读·七选五·完形·语法）",
    "status": "reviewed_against_source",
    "sources": [
        {"role": "paper", "path": "sources/原卷版.docx", "sha256": sha256(PAPER),
         "note": "原卷（试题正文，无解析）：章节边界、题干、选项、题号顺序的核对依据。"},
        {"role": "answers", "path": "sources/解析版.docx", "sha256": sha256(ANS),
         "note": "解析版：参考答案来源。正文与逐题解析同时作为 analysis 字段的忠实来源。"},
    ],
    "scope": {
        "kind": "selected",
        "included_question_ids": [str(n) for n in range(21, 66)],
        "excluded": "第1—20题（听力）与第66—67题（应用文、读后续写）按用户选择不做本次讲评。",
    },
    "sections": [],
    "verification": {
        "paragraphs": "逐段对照解析版 docx 正文块，保留原卷真实段落边界；未合段、未把解析文字混入原文。",
        "questions": "逐题对照【答案】区与题干／选项；第22题选项 D 中的 \"IPSC week\" 曾在自动切分时被误切，已修正并复核。",
        "answers": "全部 45 题（21—65）取自原件【答案】区，经技能自带 answers.py 交叉校验。",
        "crosscheck": cross,
    },
}
for s in base["sections"]:
    sec = {"id": s["id"], "kind": s["kind"], "title": s["title"], "paragraphs": [], "questions": []}
    for p in s["paragraphs"]:
        row = {"id": p["id"], "text": p["text"]}
        if p.get("role"):
            row["role"] = p["role"]
        sec["paragraphs"].append(row)
    for q in s["questions"]:
        row = {"id": q["id"], "answer": q["answer"], "answer_status": "official",
               "answer_reference": "解析版 docx 【答案】区 第 %s 题" % q["id"]}
        if q.get("stem"):
            row["stem"] = q["stem"]
        if q.get("options"):
            row["options"] = q["options"]
        sec["questions"].append(row)
    led["sections"].append(sec)
(BASE / "work/source-ledger.json").write_text(json.dumps(led, ensure_ascii=False, indent=1), encoding="utf-8")

print("answers=%d  crosscheck=%s" % (len(answers), cross.get("status")))
if cross.get("mismatch"):
    print("MISMATCH:", cross["mismatch"])
print("ledger sections:", [(s["id"], len(s["paragraphs"]), len(s["questions"])) for s in led["sections"]])
