# -*- coding: utf-8 -*-
"""把 audio_w/*.mp3 内嵌成 data URI，产出「单文件版」HTML——拷给谁都能直接双击打开。
用法： python3 inline_audio.py <源HTML> <输出HTML>
"""
import re, base64, os, sys

SRC = sys.argv[1] if len(sys.argv) > 1 else '词汇短语闯关.html'
DST = sys.argv[2] if len(sys.argv) > 2 else '单词领读-单文件版.html'

s = open(SRC, 'rb').read()
cache = {}
cnt = [0]


def rep(m):
    p = m.group(0).decode()
    if p not in cache:
        with open(p, 'rb') as f:
            cache[p] = base64.b64encode(f.read())
    cnt[0] += 1
    return b'data:audio/mpeg;base64,' + cache[p]


out = re.sub(rb'audio_w/u[0-9]+_[0-9]+\.mp3', rep, s)

# 封面背景图同样内嵌，让单文件版彻底自包含
if os.path.exists('home_bg.jpg'):
    bg = 'data:image/jpeg;base64,' + base64.b64encode(open('home_bg.jpg', 'rb').read()).decode()
    out, nbg = re.subn(rb'home_bg\.jpg', bg.encode(), out)
    print('封面背景图内嵌 %d 处' % nbg)

# 单文件版不含 45MB 的例句朗读音频 → 关掉该功能，点了给明确提示而不是静默 404
out, n = re.subn(rb'let SENT_AUDIO = true;', b'let SENT_AUDIO = false;', out)
open(DST, 'wb').write(out)

left = re.findall(rb'audio_w/u[0-9]+_[0-9]+\.mp3', out) + re.findall(rb'home_bg\.jpg', out)
print('内嵌音频 %d 个（唯一 %d）；残留外链 %d；例句朗读开关已关闭 %d 处' % (cnt[0], len(cache), len(left), n))
print('输出 %s  %.1f MB' % (DST, os.path.getsize(DST) / 1048576))
