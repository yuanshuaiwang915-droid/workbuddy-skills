#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
build_class_review.py —— 应用文「看卷讲评」投屏页：匿名 JSON → 单文件离线 HTML

用法：
  python build_class_review.py data.json 讲评页.html

数据（全部脱敏，**不许带姓名／考号／二维码**）：
  {
    "title":   "应用文｜看卷讲评",
    "summary": "个案示范 · 匿名誊录排版，非真实扫描卷 · 不代表班级共性",
    "task":    "题干原文或要点（可选，显示在卷面上方）",
    "samples": [
      {
        "id": "样卷 A",
        "source": "文字誊录 · 非扫描件",
        "wordNote": "要求 80 词，共写 91 词",
        "score": 9,                       # 0–15，仅教师模式显示
        "band": "第三档（7–9 分）",
        "scoreNote": "……",
        "paragraphs": ["Dear Ms. Green,", "……", {"text": "Li Hua", "align": "right"}],
        "image": "data:image/png;base64,…",     # 可选：脱敏答题卡照片
        "notes": [
          {"id": "A1", "type": "中式表达",
           "quote": "Many students went there to read books",   # 必须在 paragraphs 里出现
           "original": "学生原句（一字不改）",
           "prompt":   "先让学生自己说改法的追问",
           "revision": "建议改句",
           "reason":   "这样改的理由",
           "practice": "当堂练习一句",
           "boxes": [[0.12, 0.34, 0.55, 0.05]]}              # 仅 image 样卷用，归一化坐标
        ]
      }
    ]
  }

校验（任何一项不过就报错，不出页）：
  · 样卷 id 唯一、批注 id 全局唯一；样卷不许出现 name／student／考号 等字段
  · type 只能是行内标签词表里的 16 个（12 个语言表层 ＋ 4 个语用标记）
  · score 在 0–15；文字样卷的 quote 必须能在 paragraphs 里找到
  · boxes 只能是 4 个 0–1 的数且不越界；没有 image 就不许有 boxes

只依赖标准库。产出是**单文件、离线可用**的 HTML（数据内嵌，不联网）。
"""
from __future__ import annotations

import argparse
import json
import math
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent

FULL_MARK = 15

LANG_TAGS = [
    "拼写错误", "单复数错误", "词性误用", "时态错误", "语态错误", "介词错误",
    "冠词错误", "主谓一致错误", "动词不定式错误", "搭配错误", "用词错误", "大小写错误",
]
PRAG_TAGS = ["语气不当", "中式表达", "缺对照", "要点缺失"]
ALLOWED_TYPES = set(LANG_TAGS) | set(PRAG_TAGS)

NOTE_REQUIRED = ("id", "type", "original", "prompt", "revision", "reason", "practice")
FORBIDDEN_KEYS = {"name", "student", "student_name", "studentname", "no", "exam_no",
                  "examno", "姓名", "考号", "学号"}
IMAGE_RE = re.compile(r"^data:image/(?:png|jpeg|webp);base64,[A-Za-z0-9+/]+={0,2}$")


def para_text(p) -> str:
    """段落可以是字符串，也可以是 {"text": ..., "align": "right"}。"""
    if isinstance(p, str):
        return p
    if isinstance(p, dict) and isinstance(p.get("text"), str):
        return p["text"]
    return ""


def valid_box(box) -> bool:
    return (
        isinstance(box, list)
        and len(box) == 4
        and all(isinstance(x, (int, float)) and not isinstance(x, bool)
                and math.isfinite(x) and 0 <= x <= 1 for x in box)
        and box[2] > 0
        and box[3] > 0
        and box[0] + box[2] <= 1 + 1e-7
        and box[1] + box[3] <= 1 + 1e-7
    )


def validate(data: dict) -> None:
    samples = data.get("samples")
    if not isinstance(samples, list) or not samples:
        raise ValueError("samples 必须是非空列表")

    sample_ids: set[str] = set()
    note_ids: set[str] = set()

    for sample in samples:
        if not isinstance(sample, dict):
            raise ValueError("sample 必须是对象")
        sid = sample.get("id")
        if not isinstance(sid, str) or not sid.strip() or sid in sample_ids:
            raise ValueError("样卷 id 缺失或重复：%r" % (sid,))
        sample_ids.add(sid)

        leaked = FORBIDDEN_KEYS & {k.lower() for k in sample}
        if leaked:
            raise ValueError("%s 带了会露身份的字段 %s——投屏页必须匿名"
                             % (sid, "／".join(sorted(leaked))))

        notes = sample.get("notes")
        if not isinstance(notes, list) or not notes:
            raise ValueError("%s 没有批注" % sid)

        image = sample.get("image", "")
        if image and (not isinstance(image, str) or not IMAGE_RE.fullmatch(image)):
            raise ValueError("%s：image 必须是内嵌的 data URI（脱敏图片）" % sid)

        paragraphs = sample.get("paragraphs")
        if not image:
            if (not isinstance(paragraphs, list) or not paragraphs
                    or not all(para_text(p) for p in paragraphs)):
                raise ValueError("%s：文字样卷需要 paragraphs" % sid)
        texts = [para_text(p) for p in (paragraphs or []) if para_text(p)]

        score = sample.get("score")
        if score is not None:
            if (isinstance(score, bool) or not isinstance(score, (int, float))
                    or not math.isfinite(score) or not 0 <= score <= FULL_MARK):
                raise ValueError("%s：应用文分数须在 0–%d 之间" % (sid, FULL_MARK))

        for note in notes:
            if not isinstance(note, dict):
                raise ValueError("%s：note 必须是对象" % sid)
            nid = note.get("id")
            if not isinstance(nid, str) or not nid.strip() or nid in note_ids:
                raise ValueError("%s：批注 id 缺失或重复：%r" % (sid, nid))
            note_ids.add(nid)
            empty = [k for k in NOTE_REQUIRED
                     if not isinstance(note.get(k), str) or not note[k].strip()]
            if empty:
                raise ValueError("%s：批注字段为空 %s" % (nid, "／".join(empty)))
            if note["type"] not in ALLOWED_TYPES:
                raise ValueError("%s：type「%s」不在行内标签词表里（%s）"
                                 % (nid, note["type"], "／".join(LANG_TAGS + PRAG_TAGS)))

            boxes = note.get("boxes")
            if not isinstance(boxes, list) or not all(valid_box(b) for b in boxes):
                raise ValueError("%s：boxes 坐标非法（须为 4 个 0–1 的数且不越界）" % nid)
            if boxes and not image:
                raise ValueError("%s：有 boxes 却没有 image" % nid)

            quote = note.get("quote")
            if not image:
                if not isinstance(quote, str) or not quote:
                    raise ValueError("%s：文字样卷的批注必须给 quote" % nid)
                if not any(quote in t for t in texts):
                    raise ValueError("%s：quote 在卷面里找不到——%r" % (nid, quote))


def render(data: dict, template: Path = HERE / "class-review.html") -> str:
    validate(data)
    html = template.read_text(encoding="utf-8")
    payload = json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c")
    pattern = r'(<script id="review-data" type="application/json">)\n.*?\n(</script>)'
    result, count = re.subn(pattern, lambda m: m.group(1) + "\n" + payload + "\n" + m.group(2),
                            html, count=1, flags=re.S)
    if count != 1:
        raise ValueError("模板里找不到数据槽 review-data")
    return result


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("data", type=Path, help="匿名讲评 JSON")
    parser.add_argument("output", type=Path, help="输出 HTML")
    args = parser.parse_args()

    data = json.loads(args.data.read_text(encoding="utf-8-sig"))
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(render(data), encoding="utf-8")
    n_notes = sum(len(s.get("notes") or []) for s in data["samples"])
    print("已生成: %s　%d 份样卷 / %d 条批注" % (args.output, len(data["samples"]), n_notes))


if __name__ == "__main__":
    main()
