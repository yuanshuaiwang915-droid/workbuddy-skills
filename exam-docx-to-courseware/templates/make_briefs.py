# -*- coding: utf-8 -*-
"""生成每节的填写任务书 work/enrich/<SID>_TASK.md（含原文与逐题自带解析）"""
import json
from pathlib import Path

BASE = Path(__file__).resolve().parent   # 项目工作目录：脚本放在 <卷名> 根目录下
base = json.loads((BASE / "work/base.json").read_text(encoding="utf-8"))
sm = {s["id"]: s for s in base["sections"]}

KIND_CN = {"reading": "阅读理解", "seven": "七选五", "cloze": "完形填空", "grammar": "语法填空"}

for sid in ["A", "B", "C", "D", "S", "E", "G"]:
    s = sm[sid]
    L = []
    L.append("# 任务：%s 节（%s）教学增强数据" % (sid, KIND_CN[s["kind"]]))
    L.append("")
    L.append("先读同目录下的 `_RULES.md`（填写规范与校验规则），再读 `work/base.json` 里 id 为 `%s` 的一节。" % sid)
    L.append("输出写到：`work/enrich/%s.json`" % sid)
    L.append("自检：`python check_section.py %s` 必须 `RESULT: ALL_PASS`" % sid)
    L.append("")
    L.append("题目范围：第 %s—%s 题，共 %d 题。" % (s["questions"][0]["id"], s["questions"][-1]["id"], len(s["questions"])))
    L.append("")
    L.append("## 原文段落（id 与文本，逐字；引用必须与此一致）")
    L.append("")
    for p in s["paragraphs"]:
        L.append("- **%s**%s" % (p["id"], "（role=heading，标题段）" if p.get("role") == "heading" else ""))
        L.append("")
        L.append("  ```")
        L.append("  " + p["text"])
        L.append("  ```")
        L.append("")
    if s["kind"] == "seven":
        L.append("## 七选五共享选项 A—G")
        L.append("")
        for k, v in s["shared_options"].items():
            L.append("- **%s.** %s" % (k, v))
        L.append("")
    L.append("## 题目与标准答案")
    L.append("")
    for q in s["questions"]:
        L.append("### 第 %s 题　答案：**%s**" % (q["id"], q["answer"]))
        L.append("")
        if q.get("stem"):
            L.append("题干：%s" % q["stem"])
            L.append("")
        if q.get("options"):
            for k, v in q["options"].items():
                L.append("- %s. %s" % (k, v))
            L.append("")
        if q.get("doc_analysis"):
            L.append("原件自带解析（可作 analysis 基础，也可据此写 type_note / solve_steps；请忠实于它的判断）：")
            L.append("")
            L.append("> " + q["doc_analysis"])
            L.append("")
    (BASE / ("work/enrich/%s_TASK.md" % sid)).write_text("\n".join(L), encoding="utf-8")
    print("wrote", sid, len(L), "lines")
