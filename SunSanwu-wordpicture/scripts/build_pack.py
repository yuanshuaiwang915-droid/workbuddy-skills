# -*- coding: utf-8 -*-
"""把五份源表压成 assets/sources/vocab.db（SQLite + 逐条 zlib）。

技能包里只留这一个词库文件，源表移到包外保管。

用法
  python3 scripts/build_pack.py
  python3 scripts/build_pack.py --out /tmp/vocab.db --src-dir ~/Documents/词表源文件_勿外传
"""
import argparse
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import vocabdata as vd


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--out', default=vd.DB)
    ap.add_argument('--src-dir', default=vd.SRC, help='五份源表所在目录')
    a = ap.parse_args()
    src = {
        '3100': os.path.join(a.src_dir, '课标词汇3100_含派生词.xlsx'),
        'ext': os.path.join(a.src_dir, '课标增补词汇.xlsx'),
        'note': os.path.join(a.src_dir, '整词解说vocabulary.xlsx'),
        'dict': os.path.join(a.src_dir, '高阶英汉词典35.xlsx'),
        'pocket': os.path.join(a.src_dir, '口袋书3098_短语版.docx'),
    }
    print('建库 →', a.out)
    vd.build_pack(out=a.out, src=src)
    print('表条数：', vd.stats() if a.out == vd.DB else '（非默认路径，未统计）')


if __name__ == '__main__':
    main()
