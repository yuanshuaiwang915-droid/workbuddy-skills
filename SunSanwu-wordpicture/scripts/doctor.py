# -*- coding: utf-8 -*-
"""装完先跑这个：环境、依赖、源文件、脚本四项自检。

用法
  python3 scripts/doctor.py
  python3 scripts/doctor.py --word ability     # 再实测取一个词

输出 PASS / WARN / FAIL，结尾给结论。有任何 FAIL 就不该开始出图。
"""
import argparse, os, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
SRC = os.path.join(ROOT, 'assets', 'sources')

DB = os.path.join(SRC, 'vocab.db')
EXPECT = {'w3100': 3098, 'ext': 6434, 'pocket': 3100, 'note': 32214, 'dic': 54624}
SCRIPTS = ['lookup_word.py', 'lookup_full.py', 'check_sent.py', 'build_page.py',
           'build_duo.py', 'letter.py', 'fit_square.py', 'check.py',
           'pick_words.py', 'export_excel.py', 'make_deliver.py',
           'vocabdata.py', 'build_pack.py']

R = []


def add(level, item, msg):
    R.append((level, item, msg))
    icon = {'PASS': '✓', 'WARN': '!', 'FAIL': '✗'}[level]
    print(f'  {icon} [{level}] {item}: {msg}')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--word', default='ability', help='实测取词用的词')
    a = ap.parse_args()

    print(f'\n技能根目录  {ROOT}')
    print(f'Python     {sys.version.split()[0]}  {sys.executable}\n')

    # 1 环境
    if sys.version_info >= (3, 8):
        add('PASS', 'python', f'{sys.version.split()[0]} >= 3.8')
    else:
        add('FAIL', 'python', f'{sys.version.split()[0]} 太旧，需要 3.8+')

    # Pillow 是硬依赖；openpyxl / python-docx 只在读旧源表、建库时用
    for mod, pipname, need in [('PIL', 'Pillow', True),
                               ('openpyxl', 'openpyxl', True),
                               ('docx', 'python-docx', False)]:
        try:
            m = __import__(mod)
            v = getattr(m, '__version__', '') or ''
            add('PASS', mod, f'已安装 {v}'.strip())
        except Exception:
            add('FAIL' if need else 'WARN', mod,
                f'缺依赖：python3 -m pip install {pipname}'
                + ('' if need else '（仅在读旧源表 / 建库时才需要，日常出图可不管）'))

    # 2 词库
    if not os.path.isdir(SRC):
        add('FAIL', 'sources', f'找不到 {SRC}——压缩包没解压完整')
    elif not os.path.exists(DB):
        add('FAIL', 'vocab.db', '词库缺失：assets/sources/vocab.db 没跟着包，或没解压完整')
    else:
        size = os.path.getsize(DB)
        if size < 15_000_000:
            add('WARN', 'vocab.db', f'只有 {size/1e6:.1f}MB，疑似被截断（应 ≥ 15MB）')
        else:
            add('PASS', 'vocab.db', f'{size/1e6:.1f}MB')
        try:
            sys.path.insert(0, HERE)
            import vocabdata
            st = vocabdata.stats()
            for t, n in EXPECT.items():
                got = st.get(t, 0)
                add('PASS' if got == n else 'WARN', '表 ' + t,
                    f'{got} 条' + ('' if got == n else f'（应为 {n}）'))
        except Exception as e:
            add('FAIL', '词库读取', f'{type(e).__name__}: {e}')
        junk = [f for f in os.listdir(SRC) if f.lower().endswith(('.xlsx', '.xls', '.docx', '.doc'))]
        add('WARN' if junk else 'PASS', '包内源表',
            ('仍有 ' + '、'.join(junk) + '，建议移出技能目录') if junk else '无 xlsx/docx 残留')

    # 3 脚本
    for s in SCRIPTS:
        p = os.path.join(HERE, s)
        add('PASS' if os.path.exists(p) else 'FAIL', s,
            'ok' if os.path.exists(p) else '缺失')

    # 4 实测取词
    out = subprocess.run([sys.executable, os.path.join(HERE, 'lookup_word.py'),
                          a.word, '--no-dict'], capture_output=True, text=True)
    if out.returncode == 0 and '释义' in out.stdout:
        head = [l for l in out.stdout.splitlines() if l.startswith('===')]
        add('PASS', '实测取词', head[0].strip('= ') if head else a.word)
    else:
        add('FAIL', '实测取词', (out.stderr or out.stdout).strip().splitlines()[-1][:120])

    fails = [x for x in R if x[0] == 'FAIL']
    warns = [x for x in R if x[0] == 'WARN']
    print(f'\n{"="*52}')
    if fails:
        print(f'✗ 不可用：{len(fails)} 项 FAIL，先修再出图')
        sys.exit(1)
    print(f'✓ 可用{"（有 " + str(len(warns)) + " 项 WARN，注意）" if warns else ""}——可以开始：'
          f'python3 scripts/lookup_word.py 词 --note')


if __name__ == '__main__':
    main()
