# -*- coding: utf-8 -*-
"""
从「读后续写原题材料」里批量抽出：英文原文段落 + 两段提示句（段首语）。
用法：
    python parse_source.py input.docx            # 输出到 ./og.json
    python parse_source.py input.txt -o out.json
    python parse_source.py input.docx --dump     # 同时打印到屏幕

约定（与高考题型一致）：
    每篇以 "<序号>. 阅读下面材料" 开头；
    材料正文之后是 "注意：1. 续写词数应为150左右；2. ..."；
    "请按如下格式在答题卡的相应位置作答。" 之后的两行即 P1 / P2 的提示句（段首语）。

输出 JSON： [{"body":[段落...], "hints":[提示句1, 提示句2]}, ...]
"""
import argparse, html, json, re, sys, zipfile


def read_docx(path):
    z = zipfile.ZipFile(path)
    x = z.read("word/document.xml").decode("utf-8")
    x = re.sub(r"<w:br[^>]*/?>", "\n", x)
    x = re.sub(r"</w:p>", "\n", x)
    x = re.sub(r"<[^>]+>", "", x)
    x = html.unescape(x)
    lines = [l.strip() for l in x.split("\n")]
    lines = [l for l in lines if l and not l.startswith("<w:") and not re.match(r"^w:", l)]
    txt = "\n".join(lines)
    return re.sub(r"<w:[^>]*>", "", txt)


def read_txt(path):
    return open(path, encoding="utf-8").read()


# docx 抽取常把行末断字连字符留下： "and -went" / " reeled(卷线) in"
FIX = [
    (r" -(?=[A-Za-z])", " "),      # 断字连字符
    (r"\s+", " "),
]


def clean(s):
    for a, b in FIX:
        s = re.sub(a, b, s)
    return s.strip()


def parse(txt):
    starts = [m.start() for m in re.finditer(r"\d+\s*[.．]\s*阅读下面材料", txt)]
    if not starts:
        starts = [m.start() for m in re.finditer(r"阅读下面材料", txt)]
    starts.append(len(txt))
    out = []
    for i in range(len(starts) - 1):
        chunk = txt[starts[i]:starts[i + 1]]
        lines = [l.strip() for l in chunk.split("\n") if l.strip()]
        # 材料正文：跳过首行编号行，到“注意：”为止（有的卷子用 “1. 续写词数” 开头）
        hi = next((k for k, l in enumerate(lines)
                   if re.match(r"^注意|^1\s*[.．]\s*续写词数", l)), None)
        body = [clean(x) for x in lines[1:hi]] if hi else [clean(x) for x in lines[1:]]
        rest = lines[hi:] if hi else []
        k = next((k for k, l in enumerate(rest) if "作答" in l), None)
        if k is None:
            hints = ["", ""]
        else:
            hints = [clean(x) for x in rest[k + 1:k + 3]]
        while len(hints) < 2:
            hints.append("")
        hints = [h if h.endswith((".", "”", '"', "?", "!")) else h + "." for h in hints]
        # 高频错字：人名被拆开（"Carlo s"）
        hints = [re.sub(r"\bCarlo s\b", "Carlos", h) for h in hints]
        out.append({"body": body, "hints": hints})
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("src")
    ap.add_argument("-o", "--out", default="og.json")
    ap.add_argument("--dump", action="store_true")
    a = ap.parse_args()

    txt = read_docx(a.src) if a.src.lower().endswith(".docx") else read_txt(a.src)
    data = parse(txt)
    json.dump(data, open(a.out, "w", encoding="utf-8"), ensure_ascii=False, indent=1)

    print("篇数：%d" % len(data))
    for i, d in enumerate(data):
        words = sum(len(p.split()) for p in d["body"])
        flag = "" if (d["body"] and all(d["hints"])) else "  ← 需人工补"
        print("  第%2d篇  %2d段 / %4d词%s" % (i + 1, len(d["body"]), words, flag))
        if a.dump:
            print("     H1:", d["hints"][0][:90])
            print("     H2:", d["hints"][1][:90])
    print("已写出 →", a.out)


if __name__ == "__main__":
    main()
