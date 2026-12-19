# -*- coding: utf-8 -*-
"""把 extracted.json 渲染成可读的块序列文本，便于人工/模型核对"""
import json, sys, os
from pathlib import Path

src = Path(sys.argv[1])
out = Path(sys.argv[2])
d = json.loads(src.read_text(encoding="utf-8"))
lines = []
for i, b in enumerate(d["blocks"]):
    if b["type"] == "paragraph":
        t = b["text"]
        if t.strip():
            lines.append("[%03d] %s" % (i, t))
    else:
        lines.append("[%03d] <TABLE %d行>" % (i, len(b["rows"])))
        for r in b["rows"]:
            cells = [c.strip() for c in r]
            lines.append("      | " + " | ".join(cells) + " |")
out.write_text("\n".join(lines), encoding="utf-8")
print("blocks=%d lines=%d" % (len(d["blocks"]), len(lines)))
print("images:", d.get("images"))
