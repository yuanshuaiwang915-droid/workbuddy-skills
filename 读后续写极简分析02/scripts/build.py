#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""读后续写极简分析02 · 成品拼装
把「数据 + 音频」注入模板，产出单文件 HTML。

用法:
  python3 scripts/build.py --data data.js [--snd snd.js] -o 读后续写练习.html
可选:
  --tpl  templates/template.html     其它模板
  --node /path/to/node               用于 JS 语法自检（有则查，无则跳过）
"""
import argparse, os, re, shutil, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
DEFAULT_TPL = os.path.join(ROOT, 'templates', 'template.html')
DATA_SLOT = 'const E=/*__DATA__*/[];'
SND_SLOT = '/*__SND__*/{}'


def die(msg):
    print('✗ ' + msg); sys.exit(1)


def js_syntax_ok(text, node):
    """把 data.js 丢给 node --check 做语法自检。"""
    if not node or not os.path.exists(node):
        return None
    import tempfile
    fd, p = tempfile.mkstemp(suffix='.js')
    os.close(fd)
    with open(p, 'w', encoding='utf-8') as f:
        f.write(text)
    r = subprocess.run([node, '--check', p], capture_output=True, text=True)
    os.remove(p)
    return r.returncode == 0, (r.stderr or '').strip()[:400]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--data', required=True, help='data.js（内含 const E=[...];）')
    ap.add_argument('--snd', default=None, help='snd.js（内含 window.SND={...};）')
    ap.add_argument('--tpl', default=DEFAULT_TPL)
    ap.add_argument('-o', '--out', required=True)
    ap.add_argument('--node', default=shutil.which('node') or '')
    a = ap.parse_args()

    for p in (a.data, a.tpl):
        if not os.path.exists(p):
            die('文件不存在: ' + p)

    tpl = open(a.tpl, encoding='utf-8').read()
    if DATA_SLOT not in tpl:
        die('模板缺少数据占位 ' + DATA_SLOT)
    if SND_SLOT not in tpl:
        die('模板缺少音频占位 ' + SND_SLOT)

    data = open(a.data, encoding='utf-8').read().strip()
    if not re.match(r'^(?:const|var|let)\s+E\s*=\s*\[', data) or not data.endswith('];'):
        die('data.js 必须是 `const E=[ ... ];`（以 `];` 结尾）')
    chk = js_syntax_ok(data, a.node)
    if chk is not None and not chk[0]:
        die('data.js 语法错误：\n' + chk[1])

    if a.snd:
        if not os.path.exists(a.snd):
            die('音频文件不存在: ' + a.snd)
        snd = open(a.snd, encoding='utf-8').read().strip()
        m = re.match(r'^window\.SND\s*=\s*(\{.*\})\s*;?$', snd, re.S)
        if not m:
            die('snd.js 必须是 `window.SND={...};`')
        snd = m.group(1)
    else:
        snd = '{}'
        print('! 未提供 --snd，成品无配音（跟读按钮将不可用）')

    out = tpl.replace(DATA_SLOT, data, 1).replace(SND_SLOT, snd, 1)
    if '__DATA__' in out or '__SND__' in out:
        die('占位未全部替换')
    open(a.out, 'w', encoding='utf-8').write(out)
    print('✓ 已生成 %s  (%.0f KB)' % (a.out, os.path.getsize(a.out) / 1024))
    print('  数据 %.1f KB ｜ 音频 %.1f KB' % (len(data) / 1024, len(snd) / 1024))


if __name__ == '__main__':
    main()
