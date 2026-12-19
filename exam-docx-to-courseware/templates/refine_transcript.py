# -*- coding: utf-8 -*-
"""把 ASR 转写的时间轴校准到真实波形（work/audio/speech_gt.json）。

背景（本机实测）：whisper.cpp 在**长停顿之后的第一个转写段**会把前面整段静音算进自己的
起点（例：L10 首段被标成 738.72，真值是 760.05；L1 首段被标成 48.00，真值是 51.50），
于是段内按线性插值分给每个词的时间会整体偏早 10—20 秒，「重听关键句」会切错位置。
段与段之间的相对时间本身是准的，所以只需把「落在静音里的起点／终点」吸附到相邻语音块。

做法：只在**本卷各节材料的裁切窗口**内做吸附（窗口内没有提示音，全是朗读语音），
窗口外的行原样保留（它们只是中文口令/提示音，不参与对齐）。

输出：work/audio/transcript.json（校准版，保留原始 ASR 的 source_audio_sha256 与 duration）
      原始版另存 work/audio/transcript_raw.json 备查。
"""
import json, shutil
from pathlib import Path

BASE = Path(__file__).resolve().parent
AUD = BASE / "work/audio"
raw_path, refined_path = AUD / "transcript.json", AUD / "transcript_raw.json"
if not raw_path.is_file():
    raise SystemExit("先跑 audio.py analyze 生成 transcript.json")

# 每节材料的裁切窗口（绝对秒）：clip = 交付片段（第二节含两遍朗读），r1_end = 第一遍结束
WIN = {
    "L1":  {"clip": (51.10, 63.00),   "r1_end": 63.00},
    "L2":  {"clip": (75.30, 91.50),   "r1_end": 91.50},
    "L3":  {"clip": (103.75, 115.05), "r1_end": 115.05},
    "L4":  {"clip": (127.40, 138.20), "r1_end": 138.20},
    "L5":  {"clip": (150.50, 165.80), "r1_end": 165.80},
    "L6":  {"clip": (236.10, 291.15), "r1_end": 262.90},
    "L7":  {"clip": (303.50, 377.95), "r1_end": 351.45},
    "L8":  {"clip": (419.20, 523.25), "r1_end": 470.45},
    "L9":  {"clip": (574.50, 703.20), "r1_end": 638.10},
    "L10": {"clip": (759.65, 955.20), "r1_end": 856.50},
}

raw = json.loads(raw_path.read_text(encoding="utf-8"))
gt = json.loads((AUD / "speech_gt.json").read_text(encoding="utf-8"))


def in_block(t, blocks):
    return any(a - 0.02 <= t <= b + 0.02 for a, b in blocks)


rows = raw["segments"]
out, fixed = [], []
for w in WIN.values():
    lo, hi = w["clip"][0], w["r1_end"]          # 对齐只用第一遍朗读
    blocks = [(a, b) for a, b in gt if a >= lo - 0.5 and b <= hi + 0.5]
    if not blocks:
        continue
    for r in rows:
        if r["end"] <= lo or r["start"] >= hi:
            continue
        # 提示音等标记行（(bell dings)）不属于朗读内容，交付片段里也没有它 → 丢弃
        if r["text"].lstrip().startswith(("(", "[")):
            fixed.append((r["start"], -1.0, r["text"][:30]))
            continue
        a, b = max(r["start"], lo), min(r["end"], hi)
        # 起点落在静音里 → 吸附到其后最近的语音块起点
        if not in_block(a, blocks):
            nxt = [x for x, _ in blocks if x > a - 0.02]
            if nxt:
                fixed.append((r["start"], round(nxt[0], 3), r["text"][:30]))
                a = nxt[0]
        # 终点落在静音里 → 吸附到其前最近的语音块终点（吸附后必须仍然合法）
        if not in_block(b, blocks):
            prv = [y for _, y in blocks if y < b + 0.02]
            if prv and prv[-1] > a + 0.05:
                b = min(prv[-1], b)
        if b - a > 0.05:
            out.append({"start": round(a, 3), "end": round(b, 3), "text": r["text"].strip()})

# 未被吸附的行（窗口外的中文口令 / 提示音）原样并入，保持时间有序
kept = [r for r in rows if not any(
    (r["end"] > w["clip"][0] and r["start"] < w["r1_end"]) for w in WIN.values())]
merged = sorted(out + kept, key=lambda r: (r["start"], r["end"]))
# 去重（同一行可能被多窗口处理）
final, seen = [], set()
for r in merged:
    key = (r["start"], r["end"], r["text"])
    if key in seen or not r["text"]:
        continue
    seen.add(key)
    final.append(r)

shutil.copy2(raw_path, refined_path)
(raw_path).write_text(json.dumps({**raw, "segments": final, "timeline_refined": True},
                                 ensure_ascii=False, indent=1), encoding="utf-8")
(AUD / "refine_report.txt").write_text("\n".join(
    "%8.2f → %8.2f  %s" % (a, b, t) for a, b, t in fixed), encoding="utf-8")
print("原始段 %d → 校准段 %d；吸附修正 %d 处" % (len(rows), len(final), len(fixed)))
for a, b, t in fixed:
    print("  %8.2f → %8.2f  %s" % (a, b, t))
