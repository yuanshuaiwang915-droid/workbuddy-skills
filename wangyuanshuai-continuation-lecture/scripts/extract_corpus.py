#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""从《续写积木块 · 情景例句与每日默写小纸条》docx 抽取第一部分，生成 corpus-blocks.md / .json。

用法：
    python scripts/extract_corpus.py <积木块.docx> [--outdir references]

默认源路径见 DEFAULT_SRC。docx 更新后重跑即可覆盖 references/corpus-blocks.*。
抽取后自动校验：44 个句式、每式 6 情绪、264 条例句，缺一即报错退出。
"""
import argparse
import html as H
import io
import json
import os
import re
import sys
import zipfile

DEFAULT_SRC = (r"D:\学海无涯\AI-全国英语教师作品荟萃（第1，2季）"
               r"\05_写作\03_写作语料与句式库"
               r"\010_续写积木块·情景例句与每日默写小纸条.docx")

EMO = {"喜": "joy", "怒": "anger", "哀": "sorrow",
       "惧": "fear", "惊": "surprise", "悔": "regret"}

HEAD = """# 续写积木块语料库 · 44 句式 × 六情绪

> **来源**：本文件由 `scripts/extract_corpus.py` 从本地 docx《续写积木块 · 情景例句与每日默写小纸条》
> （`{src}`）第一部分自动抽取，
> **{n} 天 × 6 情绪 = {total} 条例句，一条未删改**。第二部分「每日默写小纸条」与第三部分「参考答案」不在本库内。
>
> **用途**：讲评页第 ⑦ 节「一题两写 · 积木块升级范文」的**唯一溯源数据源**。升级版范文的每一句都必须能在本库
> 找到对应「第 N 天 · 句式 · 情绪词 · 语料原句」，**不许凭空编造出处**。

## 怎么用（教师口径）

**先定情绪 → 再挑句式 → 换掉主语与物象 → 检查是否服务情节。**

情绪词库（情感 n / 情感 adj 可替换的词）：

| 情绪 | 情感 n |
|---|---|
| 喜 joy | joy, delight, excitement, happiness |
| 怒 anger | anger, rage, fury, annoyance, irritation |
| 哀 sorrow | sorrow, sadness, grief, disappointment, loneliness |
| 惧 fear | fear, panic, terror, horror, dread |
| 惊 surprise | surprise, shock, astonishment, amazement, wonder |
| 悔 regret | regret, guilt, remorse, shame |

> 写升级版范文时，**情绪词必须从这张表里取**（可加修饰，如 `a wave of warmth` 的 warmth 属「暖」系，
> 归 joy 一档；`astonishment` 属惊；`pride` 属喜）。自造情绪词要在溯源里注明「非词库」。

---

## 句式总表（{n} 天速查）

| 天 | 类别 | 句式 |
|---|---|---|
"""

TAIL = """
---

## 逐日例句（每句式 × 六情绪）
"""


def read_lines(path):
    z = zipfile.ZipFile(path)
    x = z.read("word/document.xml").decode("utf-8")
    x = re.sub(r"</w:p>", "\n", x)
    x = re.sub(r"<w:tab[^>]*/>", "\t", x)
    t = H.unescape(re.sub(r"<[^>]+>", "", x))
    return [l.strip() for l in t.split("\n") if l.strip()]


def parse(lines):
    i1 = next(i for i, l in enumerate(lines) if l.startswith("第一部分"))
    i2 = next(i for i, l in enumerate(lines) if l.startswith("第二部分"))
    blocks, cur = [], None
    for l in lines[i1 + 1:i2]:
        m = re.match(r"^第(\d+)天\s*｜\s*(.+)$", l)
        if m:
            cur = {"day": int(m.group(1)), "cat": m.group(2).strip(),
                   "pattern": "", "ex": {}}
            blocks.append(cur)
            continue
        if cur is None:
            continue
        if l.startswith("句式："):
            cur["pattern"] = l[3:].strip()
            continue
        m = re.match(r"^【(.)】\s*(.+?)\s*——\s*(.+)$", l)
        if m:
            cur["ex"][m.group(1)] = {"en": m.group(2).strip(),
                                     "zh": m.group(3).strip()}
    return blocks


def validate(blocks):
    errs = []
    if len(blocks) != 44:
        errs.append("句式数应为 44，实际 %d" % len(blocks))
    for b in blocks:
        if not b["pattern"]:
            errs.append("第 %d 天缺句式" % b["day"])
        missing = [k for k in EMO if k not in b["ex"]]
        if missing:
            errs.append("第 %d 天缺情绪 %s" % (b["day"], "".join(missing)))
    total = sum(len(b["ex"]) for b in blocks)
    if total != 264:
        errs.append("例句总数应为 264，实际 %d" % total)
    if errs:
        sys.exit("抽取结果不完整：\n  " + "\n  ".join(errs))
    return total


def render(blocks, src):
    total = validate(blocks)
    out = [HEAD.format(src=src, n=len(blocks), total=total)]
    for b in blocks:
        out.append("| %d | %s | `%s` |" % (b["day"], b["cat"], b["pattern"]))
    out.append(TAIL)
    for b in blocks:
        out.append("### 第 %d 天 ｜ %s" % (b["day"], b["cat"]))
        out.append("")
        out.append("**句式**：`%s`" % b["pattern"])
        out.append("")
        out.append("| 情绪 | 语料原句 | 中文 |")
        out.append("|---|---|---|")
        for k in "喜怒哀惧惊悔":
            e = b["ex"][k]
            out.append("| %s %s | %s | %s |" % (k, EMO[k], e["en"], e["zh"]))
        out.append("")
    return "\n".join(out), total


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("src", nargs="?", default=DEFAULT_SRC)
    ap.add_argument("--outdir", default=os.path.join(
        os.path.dirname(os.path.abspath(__file__)), "..", "references"))
    a = ap.parse_args()

    if not os.path.exists(a.src):
        sys.exit("找不到源 docx：%s" % a.src)

    blocks = parse(read_lines(a.src))
    md, total = render(blocks, a.src)

    outdir = os.path.abspath(a.outdir)
    os.makedirs(outdir, exist_ok=True)
    md_path = os.path.join(outdir, "corpus-blocks.md")
    js_path = os.path.join(outdir, "corpus-blocks.json")
    io.open(md_path, "w", encoding="utf-8").write(md)
    json.dump(blocks, io.open(js_path, "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)

    print("句式 %d 天 / 例句 %d 条" % (len(blocks), total))
    print("写入", md_path)
    print("写入", js_path)


if __name__ == "__main__":
    main()
