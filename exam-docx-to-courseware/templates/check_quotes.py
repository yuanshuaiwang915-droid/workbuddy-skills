# -*- coding: utf-8 -*-
"""校验切段清单的首尾引句能否通过 build/quality_gate 对音频边界的核对
（条件与 quality_gate.audit_exam 中 audio_boundary_text 完全一致：段数≥3、是本节原文逐字子串、
且与切点窗口最前／最后两段转写的相似度 ≥0.65）。用法：python check_quotes.py
"""
import difflib, json, re, sys
from pathlib import Path

BASE = Path(__file__).resolve().parent
SEGS = json.loads((BASE / "work/audio/transcript.json").read_text(encoding="utf-8"))["segments"]
base = json.loads((BASE / "work/base.json").read_text(encoding="utf-8"))
WHOLE = {s["id"]: " ".join(p["text"] for p in s["paragraphs"]) for s in base["sections"]}


def words(t):
    return re.findall(r"[a-z]+", str(t).lower())


def norm(t):
    return re.sub(r"\s+", " ", str(t).translate(str.maketrans(
        {"“": '"', "”": '"', "‘": "'", "’": "'"}))).strip()


def judge(quote, rows, section_text):
    a = words(quote)
    spoken = " ".join(r.get("text", "") for r in rows)
    b = words(spoken)
    score = max((difflib.SequenceMatcher(None, a, b[i:i + len(a)]).ratio()
                 for i in range(max(1, len(b) - len(a) + 1))), default=0.0)
    return (len(a) >= 3 and norm(quote) in norm(section_text) and score >= .65), score


ALIGN = json.loads((BASE / "work/audio/alignment.json").read_text(encoding="utf-8"))
Q2S = {qid: sid for sid, v in ALIGN.items() for qid in v["evidence"]}

bad = 0
for kind, path in (("TEXT", "work/audio/segments.json"),
                   ("Q", "work/audio/questions/segments.json")):
    data = json.loads((BASE / path).read_text(encoding="utf-8"))
    for s in data["segments"]:
        sid = s["id"] if kind == "TEXT" else Q2S[s["question_ids"][0]]
        rows = [r for r in SEGS if r["end"] > s["start"] and r["start"] < s["end"]]
        o = judge(s["opening_quote"], rows[:2], WHOLE[sid])
        c = judge(s["closing_quote"], rows[-2:], WHOLE[sid])
        bad += 0 if (o[0] and c[0]) else 1
        print("%-4s %-5s [%s] open=%-5s %.2f close=%-5s %.2f %s"
              % (kind, s["id"], sid, o[0], o[1], c[0], c[1], "" if (o[0] and c[0]) else "<== FAIL"))
print("RESULT:", "ALL_PASS" if not bad else "%d FAIL" % bad)
sys.exit(1 if bad else 0)
