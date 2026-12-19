#!/usr/bin/env python3
"""Render the offline class-review page from an anonymous JSON data file."""
from __future__ import annotations

import argparse
import json
import math
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent


def valid_box(box: object) -> bool:
    return (
        isinstance(box, list)
        and len(box) == 4
        and all(isinstance(x, (int, float)) and not isinstance(x, bool) and math.isfinite(x) and 0 <= x <= 1 for x in box)
        and box[2] > 0
        and box[3] > 0
        and box[0] + box[2] <= 1 + 1e-7
        and box[1] + box[3] <= 1 + 1e-7
    )


def validate(data: dict) -> None:
    samples = data.get("samples")
    if not isinstance(samples, list) or not samples:
        raise ValueError("samples must be a non-empty list")
    sample_ids: set[str] = set()
    note_ids: set[str] = set()
    image_re = re.compile(r"^data:image/(?:png|jpeg|webp);base64,[A-Za-z0-9+/]+={0,2}$")
    for sample in samples:
        sid = sample.get("id") if isinstance(sample, dict) else None
        notes = sample.get("notes") if isinstance(sample, dict) else None
        if not isinstance(sid, str) or not sid.strip() or sid in sample_ids or not isinstance(notes, list) or not notes:
            raise ValueError("sample id missing/duplicated, or notes missing")
        sample_ids.add(sid)
        image = sample.get("image", "")
        if image and (not isinstance(image, str) or not image_re.fullmatch(image)):
            raise ValueError(f"{sid}: image must be an embedded data URI")
        paragraphs = sample.get("paragraphs")
        if not image and (not isinstance(paragraphs, list) or not paragraphs or not all(isinstance(p, str) for p in paragraphs)):
            raise ValueError(f"{sid}: text samples need paragraphs")
        score = sample.get("score")
        if score is not None and (isinstance(score, bool) or not isinstance(score, (int, float)) or not math.isfinite(score) or not 0 <= score <= 25):
            raise ValueError(f"{sid}: score must be between 0 and 25")
        for note in notes:
            if not isinstance(note, dict):
                raise ValueError(f"{sid}: note must be an object")
            nid = note.get("id")
            required = ("type", "original", "prompt", "revision", "reason", "practice")
            if not isinstance(nid, str) or not nid.strip() or nid in note_ids or any(not isinstance(note.get(k), str) or not note[k].strip() for k in required):
                raise ValueError(f"{sid}: note id missing/duplicated or a required field is empty")
            note_ids.add(nid)
            boxes = note.get("boxes")
            if not isinstance(boxes, list) or not all(valid_box(b) for b in boxes) or (boxes and not image):
                raise ValueError(f"{nid}: invalid boxes or missing image")
            quote = note.get("quote")
            if not image and (not isinstance(quote, str) or not quote or not any(quote in p for p in paragraphs)):
                raise ValueError(f"{nid}: quote does not occur in the text sample")


def render(data: dict, template: Path = HERE / "class-review.html") -> str:
    validate(data)
    html = template.read_text(encoding="utf-8")
    payload = json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c")
    pattern = r'(<script id="review-data" type="application/json">)\n.*?\n(</script>)'
    result, count = re.subn(pattern, lambda m: m.group(1) + "\n" + payload + "\n" + m.group(2), html, count=1, flags=re.S)
    if count != 1:
        raise ValueError("template data slot not found")
    return result


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("data", type=Path, help="anonymous review JSON")
    parser.add_argument("output", type=Path, help="output HTML")
    args = parser.parse_args()
    data = json.loads(args.data.read_text(encoding="utf-8-sig"))
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(render(data), encoding="utf-8")
    print(f"Rendered {len(data['samples'])} sample(s) -> {args.output}")


if __name__ == "__main__":
    main()
