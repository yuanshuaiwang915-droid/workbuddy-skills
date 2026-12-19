#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""读后续写极简分析02 · 从成品 HTML 反抽数据
用途：以做好的课件为底改新篇时，先把 `const E=[...];` 抽出来存成 data.js。

用法:
  python3 scripts/extract_data.py --html 读后续写练习.html -o data.js
"""
import argparse, os, sys


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--html', required=True)
    ap.add_argument('-o', '--out', required=True)
    a = ap.parse_args()
    t = open(a.html, encoding='utf-8').read()
    lines = t.split('\n')
    i = None
    for k, l in enumerate(lines):
        if l.strip() in ('const E=[', 'const E= ['):
            i = k; break
    if i is None:
        print('✗ 找不到 `const E=[`'); sys.exit(1)
    j = None
    for k in range(i + 1, len(lines)):
        if lines[k].strip() == '];':
            j = k; break
    if j is None:
        print('✗ 找不到 E 的结尾 `];`'); sys.exit(1)
    open(a.out, 'w', encoding='utf-8').write('\n'.join(lines[i:j + 1]) + '\n')
    print('✓ 已抽出 %s（第 %d–%d 行，%.1f KB）' % (a.out, i + 1, j + 1, os.path.getsize(a.out) / 1024))


if __name__ == '__main__':
    main()
