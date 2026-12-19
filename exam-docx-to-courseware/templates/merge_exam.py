# -*- coding: utf-8 -*-
"""merge_exam.py —— 把 base.json（机械提取）与 enrich/<SID>.json（教学增强）合并成 exam.json。

enrich/<SID>.json 结构：
{
  "section": { teaching_overview, reading_strategy, reading_overview, paragraph_analysis,
               structure, teaching_marks, sentences, close_reading_sentences,
               sentence_selection, quick_words, vocabulary, writing_bank,
               shared_options_zh, seven_logic_version },
  "translations": { "A-p1": "中文译文", ... },
  "questions": { "21": { question_type, type_note, solve_steps, pitfall, evidence,
                         distractors, strategy, stem_zh, options_zh, teaching,
                         knowledge, single_drills, logic_links }, ... }
}
"""
import json, re, sys
from pathlib import Path

BASE = Path(__file__).resolve().parent
ORDER = ["A", "B", "C", "D", "S", "E", "G"]
QTYPES = {"A": "reading", "B": "reading", "C": "reading", "D": "reading",
          "S": "seven", "E": "cloze", "G": "grammar"}
SRC_DOC = "《精品解析：(练手）浙江省金华市卓越联盟2025-2026学年高二上学期12月月考英语试题（解析版）.docx》"


def build_section(bs, en):
    """bs = base.json 里的 section；en = enrich/<SID>.json 的对象"""
    sid = bs["id"]
    out = {
        "id": sid,
        "kind": bs["kind"],
        "title": bs["title"],
        "paragraphs": [],
        "questions": [],
    }
    if bs.get("expected_option_count"):
        out["expected_option_count"] = bs["expected_option_count"]
    if bs["kind"] == "seven":
        out["shared_options"] = bs["shared_options"]

    en = en or {}
    sec = en.get("section", {}) or {}
    trans = en.get("translations", {}) or {}
    qen = en.get("questions", {}) or {}

    for p in bs["paragraphs"]:
        row = {"id": p["id"], "text": p["text"]}
        if p.get("role"):
            row["role"] = p["role"]
        t = trans.get(p["id"], "")
        if t:
            row["translation"] = t
        out["paragraphs"].append(row)

    for q in bs["questions"]:
        qid = q["id"]
        row = {
            "id": qid,
            "stem": q.get("stem", ""),
            "options": q.get("options", {}),
            "answer": q["answer"],
            "answer_status": "official",
            "answer_source": SRC_DOC + " 【答案】第 %s 题" % qid,
        }
        if q.get("share_stem_from"):  # 七选五无独立题干时以中文位置说明作 stem
            row["stem"] = q.get("stem", "")
        extra = qen.get(qid, {}) or {}
        for k in ("stem", "question_type", "type_note", "solve_steps", "pitfall", "evidence",
                  "distractors", "strategy", "stem_zh", "options_zh", "teaching",
                  "knowledge", "single_drills", "logic_links", "answer"):
            if k in extra:
                row[k] = extra[k]
        row["analysis"] = extra.get("analysis") or q.get("doc_analysis", "")
        for k in ("analysis", "type_note", "solve_steps", "pitfall", "evidence",
                  "distractors", "strategy", "stem_zh", "options_zh", "teaching",
                  "question_type"):
            if k not in row:
                row[k] = [] if k == "solve_steps" else ("" if k not in ("evidence", "distractors", "options_zh") else
                                                       ([] if k == "evidence" else {}))
        out["questions"].append(row)

    for k in ("teaching_overview", "reading_strategy", "reading_overview", "paragraph_analysis",
              "structure", "teaching_marks", "sentences", "close_reading_sentences",
              "sentence_selection", "quick_words", "vocabulary", "writing_bank",
              "shared_options_zh"):
        if k in sec:
            out[k] = sec[k]
    if bs["kind"] == "seven":
        out.setdefault("seven_logic_version", sec.get("seven_logic_version", "1.7.5"))

    # 生词速查的本节词频由程序统计，避免手写出错
    whole = " ".join(p["text"] for p in out["paragraphs"])
    for w in out.get("quick_words", []) or []:
        term = w.get("word", "")
        if term:
            w["occurrences"] = len(re.findall(r"\b" + re.escape(term) + r"\b", whole, re.I))
        if not w.get("lemma"):
            w["lemma"] = term.lower()
    return out


def build_exam(title="金华市卓越联盟12月联考 · 高二英语", subtitle="课堂讲评",
               only=None, digest=None):
    base = json.loads((BASE / "work/base.json").read_text(encoding="utf-8"))
    smap = {s["id"]: s for s in base["sections"]}
    ids = only or ORDER
    sections = []
    for sid in ids:
        ep = BASE / ("work/enrich/%s.json" % sid)
        en = json.loads(ep.read_text(encoding="utf-8")) if ep.is_file() else {}
        sections.append(build_section(smap[sid], en))
    qids = [q["id"] for s in sections for q in s["questions"]]
    exam = {
        "exam_name": "金华卓越联盟高二12月联考",
        "title": title,
        "subtitle": subtitle,
        "expected_question_ids": qids,
        "sections": sections,
        "teaching_edition": {"version": "1.7.5", "basis": "教师课堂讲评增强版",
                             "date": "2026-09-21"},
    }
    if digest is None:
        dp = BASE / "work/digest.json"
        digest = json.loads(dp.read_text(encoding="utf-8")) if dp.is_file() else None
    if digest:
        exam["vocabulary_digest"] = digest
    return exam


if __name__ == "__main__":
    ex = build_exam()
    (BASE / "work/exam.json").write_text(json.dumps(ex, ensure_ascii=False, indent=1), encoding="utf-8")
    print("sections=%d questions=%d" % (len(ex["sections"]), len(ex["expected_question_ids"])))
