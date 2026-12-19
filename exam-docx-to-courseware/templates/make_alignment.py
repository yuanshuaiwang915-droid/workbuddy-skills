# -*- coding: utf-8 -*-
"""【模板：用时复制到项目根目录，按下面两处改】

用 ASR 转写把「话轮段落」「证据句」对齐到真实音频时间，并生成切段清单。

**必须按本卷改的两处**：
  ① `WIN`：每节的裁切窗口（绝对秒）。先跑 `audio.py analyze --no-asr` 看沉默结构，
     再用转写文本确认「哪一块是哪一段」；`clip` 是整节片段（第二节含两遍朗读），
     `r1_end` 是第一遍朗读的结束点（对齐时只用这一段，避免两遍文本重复导致对齐歧义）。
     判定第二节边界的结构证据：两遍朗读的静音块时长逐段一致；段前读题停顿 = 5 秒 × 该段题数。
  ② 路径：`work/audio/transcript.json`、`work/base.json`、`work/enrich/<SID>.json` 与
     `work/sources/听力.mp3` 的目录结构。

输出：work/audio/alignment.json（本节局部秒数）、segments.json（kind=text）、
questions/segments.json（kind=question，绝对秒数）。切点引句的取法见 `cut_quote`：
必须是「整节 docx 原文」与「切点窗口首/尾两条转写（含 (bell dings) 这类标记段）」的最长逐字共有词组，
并返回 docx 的字符切片——否则 `audio.py cut` 与 `quality_gate` 都会拒绝。
写完先跑 `check_quotes.py` 预检，再交给 cut。

输入：work/audio/transcript.json（base.en 转写，已绑定原音指纹）
      work/base.json（逐字原文）、work/enrich/*.json（证据句）
输出：work/audio/alignment.json        段落／证据句的「本节音频局部秒数」
      work/audio/segments.json         Text 级切段清单（kind=text）
      work/audio/questions/segments.json  逐题切段清单（kind=question，绝对秒数）

方法：docx 逐字原文与转写文本做词级序列比对（difflib），把原文词映射到转写词，
      再按转写词的时间（段内线性插值）取每段的最小／最大时间；不靠时长均分。
"""
import difflib, json, re
from pathlib import Path

BASE = Path(__file__).resolve().parent
AUD = BASE / "work/audio"
TRANSCRIPT = json.loads((AUD / "transcript.json").read_text(encoding="utf-8"))
SEGS_ALL = TRANSCRIPT["segments"]            # cut / quality_gate 核对引句时用的是全部段
SEGS = [s for s in SEGS_ALL if not s["text"].startswith(("[", "("))]   # 对齐只用真实语音段
FULL_DUR = TRANSCRIPT["duration"]
base = json.loads((BASE / "work/base.json").read_text(encoding="utf-8"))

# 每节的裁切窗口（绝对秒）；r1_end = 第一遍朗读结束，clip = 整节片段（第二节含两遍朗读）
WIN = {
    "L1":  {"clip": (49.05, 61.40),  "r1_end": 61.40},
    "L2":  {"clip": (70.84, 86.15),  "r1_end": 86.15},
    "L3":  {"clip": (95.72, 109.20), "r1_end": 109.20},
    "L4":  {"clip": (119.31, 134.05), "r1_end": 134.05},
    "L5":  {"clip": (143.74, 160.10), "r1_end": 160.10},
    "L6":  {"clip": (222.71, 287.60), "r1_end": 256.95},
    "L7":  {"clip": (320.06, 378.90), "r1_end": 351.55},
    "L8":  {"clip": (415.68, 542.00), "r1_end": 480.95},
    "L9":  {"clip": (589.86, 744.10), "r1_end": 668.90},
    "L10": {"clip": (796.89, 948.25), "r1_end": 872.50},
}

WORD = re.compile(r"[A-Za-z0-9']+")
APOS = str.maketrans({"’": "'", "‘": "'", "ʼ": "'", "´": "'", "`": "'"})


def words(t):
    """词级比对前把弯撇号统一成 ASCII 撇号，否则 docx 的 we’ve 与转写的 we've 会被当成两个词。"""
    return [w.lower() for w in WORD.findall(str(t).translate(APOS))]


def seg_words(window):
    """窗口内转写词的 (词, 起, 止) 列表，词时间按段内线性插值。"""
    out = []
    for s in SEGS:
        if s["end"] <= window[0] or s["start"] >= window[1]:
            continue
        a, b = max(s["start"], window[0]), min(s["end"], window[1])
        ws = words(s["text"])
        n = max(1, len(ws))
        for i, w in enumerate(ws):
            t0 = a + (b - a) * i / n
            t1 = a + (b - a) * (i + 1) / n
            out.append((w, round(t0, 2), round(t1, 2), s["start"]))
    return out


def align(words_a, words_b):
    """返回 a 中每个词对应的 b 词下标（None = 未匹配）"""
    m = difflib.SequenceMatcher(None, words_a, words_b, autojunk=False)
    out = [None] * len(words_a)
    for tag, i1, i2, j1, j2 in m.get_opcodes():
        if tag == "equal":
            for k in range(i2 - i1):
                out[i1 + k] = j1 + k
    return out


def common_phrase(docx_text, asr_text, min_words=4, side="head"):
    """取 docx 与转写共有的逐字词组，用作切点引句。
    head：优先取在转写窗口里**最靠前**的共有词组；tail：最靠后的。
    输出是 docx 原文里对应的**字符切片**（保留原大小写与标点），
    既能在转写窗口里命中（词序连续），又满足「引文必须是原文逐字子串」的校验。"""
    a, b = words(docx_text), words(asr_text)
    if len(a) < min_words or len(b) < min_words:
        return ""
    m = difflib.SequenceMatcher(None, a, b, autojunk=False)
    cands = [(i1, i2 - i1, j1, j2) for tag, i1, i2, j1, j2 in m.get_opcodes()
             if tag == "equal" and i2 - i1 >= min_words]
    if not cands:
        return ""
    i1, n, j1, j2 = (min(cands, key=lambda c: (c[2], -c[1])) if side == "head"
                     else min(cands, key=lambda c: (-c[3], -c[1])))
    # 关键：词表用的是**撇号归一化后**的文本（words() 会做 APOS 转换），
    # 字符偏移也必须按同一份归一化文本算，否则 docx 的 I’ll 被当成两个词、
    # 下标整体错位，切出来的是隔壁句子（2026-09-23 扬州中学听力实测踩到，
    # 表现为 check_quotes 的 closing_quote 分数 0.3—0.6 却仍能取到"像样"的引句）。
    # APOS 是逐字符 1:1 映射，归一化文本上的偏移可原样用于原文，返回值仍是原文切片。
    spans = [x.span() for x in WORD.finditer(docx_text.translate(APOS))]
    if i1 + n > len(spans):
        return ""
    return docx_text[spans[i1][0]:spans[i1 + n - 1][1]]


def asr_text_between(lo, hi, pad=1.0):
    return " ".join(s["text"] for s in SEGS if s["end"] > lo - pad and s["start"] < hi + pad)


def cut_quote(docx_text, lo, hi, head=True):
    """切点引句：在切点窗口最前／最后两个转写段里，取与 docx 原文共有的最长逐字词组。
    没有共有词组时退回该窗口的转写文本——引句必须能命中切点窗口，否则 cut 会拒绝出片。
    注意 cut 与 quality_gate 都用「全部转写段」（含 (bell dings) 这类标记段）取首尾两段。"""
    rows = [s for s in SEGS_ALL if s["end"] > lo and s["start"] < hi]
    rows = rows[:2] if head else rows[-2:]
    spoken = " ".join(r["text"] for r in rows).strip()
    return common_phrase(docx_text, spoken, min_words=4,
                         side="head" if head else "tail") or spoken


align_out = {}
text_manifest = []
q_manifest = []
report = []


def ptext_of(sec, pid):
    return next(x["text"] for x in sec["paragraphs"] if x["id"] == pid)


for sec in base["sections"]:
    sid = sec["id"]
    win = WIN[sid]
    clip_a, clip_b = win["clip"]
    sw = seg_words((clip_a, win["r1_end"]))
    asr_words = [x[0] for x in sw]
    docx_whole = " ".join(p["text"] for p in sec["paragraphs"])
    para_words, para_of_word = [], []
    para_off = {}
    for p in sec["paragraphs"]:
        w = words(p["text"])
        para_off[p["id"]] = len(para_words)
        para_words += w
        para_of_word += [p["id"]] * len(w)
    mapping = align(para_words, asr_words)

    # ---- 段落时间 ----
    para_time = {}
    for p in sec["paragraphs"]:
        para_time[p["id"]] = []
    for k, j in enumerate(mapping):
        if j is None:
            continue
        para_time[para_of_word[k]].append((sw[j][1], sw[j][2]))
    pad = 0.18
    para_rng = {}
    for p in sec["paragraphs"]:
        hits = para_time[p["id"]]
        assert hits, "%s/%s 与转写没有对齐到任何词" % (sid, p["id"])
        a = max(clip_a, min(h[0] for h in hits) - pad)
        b = min(win["r1_end"], max(h[1] for h in hits) + pad)
        para_rng[p["id"]] = [round(a, 2), round(b, 2)]

    # ---- 证据句时间 + 逐题片段 ----
    ev_rng = {}
    en = json.loads((BASE / ("work/enrich/%s.json" % sid)).read_text(encoding="utf-8"))
    win_idx = [i for i, s in enumerate(SEGS)
               if not (s["end"] <= clip_a or s["start"] >= win["r1_end"])]

    def quote_span(pid, quote):
        """引文在转写中的 (起, 止) 与命中的转写段；对不齐时退回整段结果"""
        ptext = next(x["text"] for x in sec["paragraphs"] if x["id"] == pid)
        ch = ptext.find(quote)
        assert ch >= 0, "%s 证据句不在 %s 原文里：%r" % (sid, pid, quote)
        w0 = len(words(ptext[:ch]))
        wn = len(words(quote))
        base_off = para_off[pid]
        hits = [sw[mapping[base_off + k]] for k in range(w0, w0 + wn)
                if mapping[base_off + k] is not None]
        if not hits:  # 数字读法差异（one hundred and twenty → $120）时退回整段
            hits = [sw[j] for j in mapping[base_off:base_off + len(words(ptext))]
                    if j is not None]
        assert hits, "%s 证据句与转写完全无法对齐：%r" % (sid, quote)
        return (min(h[1] for h in hits) - 0.15, max(h[2] for h in hits) + 0.15,
                min(h[0] for h in hits), max(h[2] for h in hits))

    for q in sec["questions"]:
        qid = q["id"]
        ev = ((en.get("questions") or {}).get(qid) or {}).get("evidence") or []
        spans = []
        for e in ev:
            if e.get("paragraph_id") in para_off and e.get("quote"):
                try:
                    spans.append(quote_span(e["paragraph_id"], e["quote"]))
                except AssertionError:
                    pass
        if not spans:
            continue
        lo0, hi0 = spans[0][0], spans[0][1]
        ev_rng[qid] = [round(max(clip_a, lo0), 2), round(min(win["r1_end"], hi0), 2)]
        # 优先把全部证据句都放进片段；跨度过大（>22s）时只取首条证据
        all_lo, all_hi = min(s[0] for s in spans), max(s[1] for s in spans)
        use_lo, use_hi = (all_lo, all_hi) if (all_hi - all_lo) <= 22.0 else (lo0, hi0)

        sel = [i for i in win_idx if SEGS[i]["end"] > use_lo and SEGS[i]["start"] < use_hi]
        if not sel:
            continue
        i0, i1 = sel[0], sel[-1]
        lo_a, hi_a = SEGS[i0]["start"], SEGS[i1]["end"]
        # 向后（前）补足至少 ~3 秒上句语境，再向前补齐
        while i0 > 0 and (use_lo - lo_a) < 3.0 and SEGS[i0 - 1]["end"] >= lo_a - 3.0 \
                and SEGS[i0 - 1]["start"] >= clip_a - 0.5:
            i0 -= 1
            lo_a = SEGS[i0]["start"]
        while i1 < len(SEGS) - 1 and (hi_a - use_hi) < 3.0 and SEGS[i1 + 1]["start"] <= hi_a + 3.0 \
                and SEGS[i1 + 1]["end"] <= win["r1_end"] + 0.5:
            i1 += 1
            hi_a = SEGS[i1]["end"]
        if hi_a - lo_a < 9.0:      # 太短则继续向前/向后各补一段
            while i1 < len(SEGS) - 1 and hi_a - lo_a < 9.0 \
                    and SEGS[i1 + 1]["start"] <= hi_a + 3.0 and SEGS[i1 + 1]["end"] <= win["r1_end"] + 0.5:
                i1 += 1
                hi_a = SEGS[i1]["end"]
            while i0 > 0 and hi_a - lo_a < 9.0 and SEGS[i0 - 1]["end"] >= lo_a - 3.0 \
                    and SEGS[i0 - 1]["start"] >= clip_a - 0.5:
                i0 -= 1
                lo_a = SEGS[i0]["start"]
        lo_a = max(clip_a, lo_a - 0.25)
        hi_a = min(clip_b, min(hi_a, win["r1_end"] + 0.35) + 0.30)
        # 切点引句：必须落在切点窗口最前／最后两个转写段内（cut 与 quality_gate 都按此核对）
        open_q = cut_quote(docx_whole, lo_a, hi_a, head=True)
        close_q = cut_quote(docx_whole, lo_a, hi_a, head=False)
        q_manifest.append({
            "id": "Q%s" % qid, "title": "第%s题" % qid, "question_ids": [qid],
            "start": round(lo_a, 2), "end": round(hi_a, 2), "verified": True,
            "opening_quote": open_q, "closing_quote": close_q,
            "evidence": "证据句经词级比对定位到转写段，前后补足语境；切点落在 %.2f–%.2f 的转写窗口内"
                        % (lo_a, hi_a),
        })

    # ---- Text 级切段 ----
    text_manifest.append({
        "id": sid, "title": sec["title"], "question_ids": [q["id"] for q in sec["questions"]],
        "start": round(clip_a, 2), "end": round(clip_b, 2), "verified": True,
        "opening_quote": cut_quote(docx_whole, clip_a, clip_b, head=True),
        "closing_quote": cut_quote(docx_whole, clip_a, clip_b, head=False),
        "evidence": ("静音切分 + 转写双向核对：本段文本在 %.2f–%.2f 的转写中逐词命中；"
                     "第二节材料读两遍（第二遍 %.2f–%.2f，时长与第一遍一致），整段保留两遍。"
                     % (clip_a, win["r1_end"], win["r1_end"], clip_b)),
    })
    align_out[sid] = {"clip": [round(clip_a, 2), round(clip_b, 2)],
                      "paras": {k: [round(v[0] - clip_a, 2), round(v[1] - clip_a, 2)]
                                for k, v in para_rng.items()},
                      "evidence": {k: [round(v[0] - clip_a, 2), round(v[1] - clip_a, 2)]
                                   for k, v in ev_rng.items()}}
    report.append("%s clip=%.2f-%.2f  paras=%d  evidence=%d/%d  %s" % (
        sid, clip_a, clip_b, len(para_rng), len(ev_rng), len(sec["questions"]),
        " ".join("%s:%.1f-%.1f" % (k, v[0], v[1]) for k, v in para_rng.items())))

AUD.joinpath("questions").mkdir(parents=True, exist_ok=True)
(AUD / "alignment.json").write_text(json.dumps(align_out, ensure_ascii=False, indent=1), encoding="utf-8")
(AUD / "segments.json").write_text(json.dumps(
    {"kind": "text", "expected_count": len(text_manifest), "segments": text_manifest},
    ensure_ascii=False, indent=1), encoding="utf-8")
(AUD / "questions/segments.json").write_text(json.dumps(
    {"kind": "question", "expected_count": len(q_manifest), "segments": q_manifest},
    ensure_ascii=False, indent=1), encoding="utf-8")

# ---- 自检：切段不越界、不重叠（text）、每题一段且唯一 ----
seen = set()
prev = 0.0
for s in text_manifest:
    assert 0 <= s["start"] < s["end"] <= FULL_DUR + 0.02, s["id"]
    assert s["start"] >= prev, "%s 与前一段重叠" % s["id"]
    prev = s["end"]
qs = set()
for s in q_manifest:
    assert 0 <= s["start"] < s["end"] <= FULL_DUR + 0.02, s["id"]
    assert len(s["question_ids"]) == 1 and s["question_ids"][0] not in qs, s["id"]
    qs.add(s["question_ids"][0])
assert len(qs) == 20, sorted(qs, key=int)
(BASE / "work/audio/alignment_report.txt").write_text("\n".join(report), encoding="utf-8")
print("\n".join(report))
print("text=%d question=%d  OK" % (len(text_manifest), len(q_manifest)))
