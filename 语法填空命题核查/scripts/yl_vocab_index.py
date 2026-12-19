#!/usr/bin/env python3
"""译林版高中英语新教材词汇表解析器。

用法：
    python3 yl_vocab_index.py "/path/to/高中译林版新教材词汇表（每页一单元）.docx" 词1 词2 ...
    python3 yl_vocab_index.py <docx> --dump          # 输出全部词条（JSON）
    python3 yl_vocab_index.py <docx> --star          # 只列出带 * 的课标外词条

返回结构：{"word": ["选择性必修三", "选择性必修三U1", false]}
    [0] 册别   [1] 单元   [2] True 表示该词条带 *（《课标》之外的词，命题应回避）

要点：
  - 词表按「必修·第一册 → 必修一Unit 1 → 词条…」的分级结构排列，先扫册别与单元标记；
  - 词条行格式有两种：`word /fa/ pos. 中文 (页码)` 与短语 `word 中文 (2)`；
  - 词表只收「各单元生词」，故 drink / grow / deep 这类初中词查不到 —— 这不等于超纲，
    判超纲要另用「高考课标词汇表」比对（见 kebiao_vocab_check.py）。
"""
import re
import json
import sys

from docx import Document


def build_index(docx_path):
    d = Document(docx_path)
    raw = [p.text.strip().replace("\xa0", " ") for p in d.paragraphs if p.text.strip()]
    book = None
    unit = None
    index = {}
    for t in raw:
        if re.match(r"^(必修|选择性必修)·第", t):
            book = t
            continue
        m = re.match(r"^(必修|选择性必修)([一二三四])\s*Unit\s*(\d+)", t)
        if m:
            unit = "%s%sU%s" % (m.group(1), m.group(2), m.group(3))
            continue
        m = re.match(r"^(\*?)([A-Za-z][A-Za-z\-\' ]*?)(?:\s+/[^/]+/\s*|\s+)(.*)$", t)
        if not m:
            continue
        star = m.group(1) == "*"
        w = m.group(2).strip().lower()
        if len(w) < 2:
            continue
        if w not in index:
            index[w] = [book, unit, star]
    return index


def main():
    if len(sys.argv) < 2:
        print(__doc__)
        return
    idx = build_index(sys.argv[1])
    args = sys.argv[2:]
    if not args:
        print("词条数:", len(idx))
        return
    if args[0] == "--dump":
        json.dump(idx, open("yl_index.json", "w", encoding="utf-8"), ensure_ascii=False)
        print("已写出 yl_index.json，共", len(idx), "条")
        return
    if args[0] == "--star":
        for w, (b, u, s) in idx.items():
            if s:
                print("%-20s [%s]" % (w, u))
        return
    for w in args:
        info = idx.get(w.lower())
        if info:
            print("  ✓ %-18s [%s]%s" % (w, info[1], "  ★课标外" if info[2] else ""))
        else:
            print("  — %-18s 不在译林版词汇表（可能是初中词或超纲词）" % w)


if __name__ == "__main__":
    main()
