# -*- coding: utf-8 -*-
"""把《高考课标词汇表.docx》《高中译林版新教材词汇表.docx》解析成可核查的词集。
修正点（2026-09-22）：原解析按 [,、/] 整体切分，会把 'be (am, are, is)' 这类
带括号条目的主体词切碎丢弃（曾漏掉 be/a/an 等），本版先剥括号再切分。"""
import re, json, sys

def _clean_variants(t):
    """返回一条词目可能包含的所有词形（含括号内、斜杠、等号后）"""
    out = []
    t = t.replace('\xa0', ' ').strip()
    if not t: return out
    # 括号内容单独作为变体（如 also/informal 标注会被后续正则滤掉）
    for inner in re.findall(r'[（(]([^）)]*)[）)]', t):
        out.append(inner)
    base = re.sub(r'[（(][^）)]*[）)]', ' ', t)      # 剥括号后的主体
    base = re.sub(r'=.*$', '', base)                # 等号后的说明
    out.append(base)
    return out

def _add(s, bag):
    s = s.strip().strip('.,;:')
    if not s: return
    s = re.sub(r"^(to|a|an|the)\s+", "", s, flags=re.I)   # 'to do' 之类
    for seg in re.split(r'[/,、]', s):
        seg = seg.strip().lower().strip(".'")
        if not seg: continue
        if re.fullmatch(r"[a-z][a-z' \-]{0,28}", seg):
            bag.add(seg)

def load_docx(path):
    from docx import Document
    d = Document(path)
    bag = set()
    for p in d.paragraphs:
        t = p.text.strip()
        if not t: continue
        for v in _clean_variants(t):
            _add(v, bag)
    return bag

def build(kb_path, yl_path=None, out_kb='kb.json', out_yl='yl.json'):
    kb = load_docx(kb_path)
    json.dump(sorted(kb), open(out_kb, 'w'), ensure_ascii=False)
    print('课标词集:', len(kb))
    if yl_path:
        yl = load_docx(yl_path)
        json.dump(sorted(yl), open(out_yl, 'w'), ensure_ascii=False)
        print('译林词集:', len(yl), '| 并集:', len(kb | yl))
    return kb

if __name__ == '__main__':
    build(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else None,
          sys.argv[3] if len(sys.argv) > 3 else 'kb.json',
          sys.argv[4] if len(sys.argv) > 4 else 'yl.json')
