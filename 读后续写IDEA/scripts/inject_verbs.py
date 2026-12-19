#!/usr/bin/env python3
"""把 v.json（逐句「中文动词 → 英文提示」）按出现顺序写进课件 E 数组的 c 字段之后。
用法: inject_v.py <课件.html> [v.json]
会校验每个中文动词是否真的出现在该句译文中，未命中则报错列出。"""
import io, json, re, sys

HTML = sys.argv[1]
V = json.load(open(sys.argv[2] if len(sys.argv) > 2 else '/tmp/cw_audio/v.json'))
lines = io.open(HTML, encoding='utf-8').read().split('\n')
pat = re.compile(r'^(\s*)c:("(?:[^"\\]|\\.)*")(.*)$')
idx, miss = 0, []
out = []
for ln in lines:
    m = pat.match(ln)
    if m:
        idx += 1
        vs = V.get(str(idx), [])
        body = json.loads(m.group(2)) if m.group(2).startswith('"') else m.group(2)
        ok = []
        for w, e in vs:
            if w in body:
                ok.append('["%s","%s"]' % (w, e))
            else:
                miss.append('第%d句 动词「%s」不在译文中' % (idx, w))
        if ok:
            ln = '%sc:%s,v:[%s]%s' % (m.group(1), m.group(2), ','.join(ok), m.group(3))
    out.append(ln)
if miss:
    print('❌ 未命中 %d 项：' % len(miss)); [print('  -', x) for x in miss[:20]]
    sys.exit(1)
io.open(HTML, 'w', encoding='utf-8').write('\n'.join(out))
print('✅ 已写入 %d 条 v 字段' % idx)
