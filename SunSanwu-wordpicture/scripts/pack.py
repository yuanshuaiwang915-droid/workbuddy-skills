# -*- coding: utf-8 -*-
"""把整个技能打成可分发的 zip（给别人装）。

用法
  python3 scripts/pack.py                 # 产物落在技能上级目录
  python3 scripts/pack.py --out /tmp/x.zip

排除 __pycache__ / .DS_Store / *.pyc / data/words.json（那是具体项目的词条数据，不该随技能分发）。
"""
import argparse, os, zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
NAME = os.path.basename(ROOT)

SKIP_DIRS = {'__pycache__', '.git', '.ipynb_checkpoints'}
SKIP_FILES = {'.DS_Store', 'words.json'}
SKIP_EXT = {'.pyc', '.pyo'}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--out', default=os.path.join(os.path.dirname(ROOT), NAME + '.zip'))
    a = ap.parse_args()

    n = 0
    with zipfile.ZipFile(a.out, 'w', zipfile.ZIP_DEFLATED, compresslevel=6) as z:
        for dirpath, dirnames, filenames in os.walk(ROOT):
            dirnames[:] = [d for d in dirnames if d not in SKIP_DIRS]
            for f in filenames:
                if f in SKIP_FILES or os.path.splitext(f)[1] in SKIP_EXT:
                    continue
                p = os.path.join(dirpath, f)
                rel = os.path.relpath(p, ROOT)
                z.write(p, os.path.join(NAME, rel))
                n += 1
    size = os.path.getsize(a.out) / 1e6
    print(f'{n} 个文件 -> {a.out}  ({size:.1f} MB)')
    print('接收方：解压到 ~/.workbuddy/skills/ ，再跑 python3 scripts/doctor.py')


if __name__ == '__main__':
    main()
