#!/usr/bin/env python3
"""texts.json → 每篇一条 mp3：P1 男声(en-US-GuyNeural) + P2 女声(en-US-AriaNeural)，段间垫 0.8s，压 20k 单声道。
用法: gen_audio.py [文本目录=/tmp/cw_audio2]
坑位：语速用 -5% 整体传参；并发 ≤6；已存在且 >5KB 的跳过（断点续跑）。"""
import asyncio, json, os, shutil, subprocess, sys

import edge_tts

D = sys.argv[1] if len(sys.argv) > 1 else '/tmp/cw_audio2'
M = 'en-US-GuyNeural'
F = 'en-US-AriaNeural'
RATE = '-5%'
RAW = os.path.join(D, 'raw'); os.makedirs(RAW, exist_ok=True)
OUT = os.path.join(D, 'mp3'); os.makedirs(OUT, exist_ok=True)
# 本机适配：原版写死 macOS 路径 ~/.workbuddy/skills/generatevoice/bin/ffmpeg，
# Windows 下该目录不存在 → 依次尝试 FFMPEG 环境变量 → PATH 里的 ffmpeg → 原路径
FF = (os.environ.get('FFMPEG')
      or shutil.which('ffmpeg')
      or os.path.expanduser('~/.workbuddy/skills/generatevoice/bin/ffmpeg'))
if not os.path.exists(FF) and not shutil.which(FF):
    sys.exit('找不到 ffmpeg：请设环境变量 FFMPEG=<ffmpeg 可执行文件路径>，或把 ffmpeg 加进 PATH')
items = json.load(open(os.path.join(D, 'texts.json')))
sem = asyncio.Semaphore(6)

async def one(text, voice, out):
    if os.path.exists(out) and os.path.getsize(out) > 5000:
        return 'skip'
    async with sem:
        await edge_tts.Communicate(text, voice, rate=RATE).save(out)
    return 'ok'

async def main():
    jobs = []
    for it in items:
        jobs.append(one(it['t1'], M, os.path.join(RAW, it['key'] + 'a.mp3')))
        jobs.append(one(it['t2'], F, os.path.join(RAW, it['key'] + 'b.mp3')))
    print(await asyncio.gather(*jobs))

asyncio.run(main())
tot = 0
for it in items:
    a, b = os.path.join(RAW, it['key'] + 'a.mp3'), os.path.join(RAW, it['key'] + 'b.mp3')
    out = os.path.join(OUT, it['key'] + '.mp3')
    subprocess.run([FF, '-v', 'error', '-y', '-i', a, '-i', b, '-filter_complex',
        '[0:a]apad=pad_dur=0.8[a0];[1:a]apad=pad_dur=0.2[a1];[a0][a1]concat=n=2:v=0:a=1[out]',
        '-map', '[out]', '-ac', '1', '-ar', '22050', '-b:a', '20k', out], check=True)
    tot += os.path.getsize(out)
print('files', len(items), 'total bytes', tot)
