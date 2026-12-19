#!/usr/bin/env python3
"""把 <outdir>/mp3/*.mp3 以 base64 内嵌进课件（window.AUD），键名与 data-k 对应。
用法: inject_audio.py <课件.html> [文本目录=/tmp/cw_audio]
重复注入安全：先移除旧的 <script>window.AUD=...</script> 再插入。"""
import base64, io, json, os, re, sys

HTML = sys.argv[1]
D = sys.argv[2] if len(sys.argv) > 2 else '/tmp/cw_audio2'
items = json.load(open(os.path.join(D, 'texts.json')))
pairs = []
for it in items:
    p = os.path.join(D, 'mp3', it['key'] + '.mp3')
    if not os.path.exists(p):
        print('⚠️ 缺', p); continue
    b = open(p, 'rb').read()
    pairs.append('"%s":"data:audio/mpeg;base64,%s"' % (it['key'], base64.b64encode(b).decode()))
js = '<script>window.AUD={' + ','.join(pairs) + '};</script>\n'
s = io.open(HTML, encoding='utf-8').read()
s = re.sub(r'<script>window\.AUD=\{.*?\};</script>\n', '', s, flags=re.S)
anchor = '<script>\nconst G=[' if '<script>\nconst G=[' in s else '<script>\n'
assert anchor in s, '未找到脚本插入点'
s = s.replace(anchor, js + anchor, 1)
io.open(HTML, 'w', encoding='utf-8').write(s)
print('✅ 注入完成，文件大小', os.path.getsize(HTML))
