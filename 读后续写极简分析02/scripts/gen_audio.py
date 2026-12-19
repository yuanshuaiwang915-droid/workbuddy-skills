#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""读后续写极简分析02 · 范文逐句配音（Edge TTS）
产出 snd.js（window.SND={ "P1_P1_01": "data:audio/mpeg;base64,…" }），供 build.py 注入。

文本源格式（Python 文件，见 templates/sents.example.py）：
  S = {"1": {"p1": ["句1", "句2", ...], "p2": [...]},
       "2": {"p1": [...], "p2": [...]}}
键名规则：P{篇号}_P{段号}_{序号两位}  例如 P2_P1_03

用法（二选一）:
  python3 scripts/gen_audio.py --from-data data.js -o snd.js     ← 推荐：直接取范文句
  python3 scripts/gen_audio.py --texts sents.py  -o snd.js       ← 手写文本源
可选:
  --voice-p1 en-US-GuyNeural     （默认男声）
  --voice-p2 en-US-AriaNeural    （默认女声）
  --rate -5%                     （默认 -5%，稍慢便于跟读）
  --merge 旧snd.js               （保留其它篇已有的音频键）
  --ffmpeg /path/to/ffmpeg       （默认用 generatevoice 技能自带的）
"""
import argparse, asyncio, base64, importlib.util, json, os, shutil, subprocess, sys

DEF_FF = os.path.expanduser('~/.workbuddy/skills/generatevoice/bin/ffmpeg')


def load_S(path):
    spec = importlib.util.spec_from_file_location('sents_src', path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    if not hasattr(mod, 'S'):
        print('✗ 文本源里没有 S'); sys.exit(1)
    return mod.S


def jobs_from_data(path, v1, v2):
    """从 data.js 的 model 里直接取范文句（键即 m.k）"""
    node = shutil.which('node')
    if not node:
        print('✗ 需要 node 才能解析 data.js'); sys.exit(1)
    js = ("const fs=require('fs');let s=fs.readFileSync(0,'utf8');"
          "s=s.replace(/^\\s*(?:const|var|let)\\s+E\\s*=/,'globalThis.E=');"
          "eval(s);process.stdout.write(JSON.stringify(globalThis.E));")
    r = subprocess.run([node, '-e', js], input=open(path, encoding='utf-8').read(),
                       capture_output=True, text=True)
    if r.returncode != 0:
        print('✗ data.js 解析失败:\n' + r.stderr[:500]); sys.exit(1)
    jobs = []
    for e in json.loads(r.stdout):
        for m in e.get('model') or []:
            voice = v1 if m.get('p') == 1 else v2
            jobs.append((m['k'], m['en'], voice, os.path.join('.', m['k'] + '.mp3')))
    return jobs


def ffmpeg_bin(p):
    if p and os.path.exists(p):
        return p
    if os.path.exists(DEF_FF):
        return DEF_FF
    from shutil import which
    return which('ffmpeg')          # 可能为 None → 不压缩


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--texts', default=None, help='手写文本源（含 S）')
    ap.add_argument('--from-data', dest='from_data', default=None,
                    help='从 data.js 的 model 直接取范文句（推荐）')
    ap.add_argument('-o', '--out', required=True)
    ap.add_argument('--voice-p1', default='en-US-GuyNeural')
    ap.add_argument('--voice-p2', default='en-US-AriaNeural')
    ap.add_argument('--rate', default='-5%')
    ap.add_argument('--merge', default=None)
    ap.add_argument('--ffmpeg', default=None)
    ap.add_argument('--work', default='/tmp/cw_audio02')
    a = ap.parse_args()

    import edge_tts
    if not a.texts and not a.from_data:
        print('✗ 请给 --from-data data.js 或 --texts sents.py'); sys.exit(1)
    os.makedirs(a.work, exist_ok=True)

    if a.from_data:
        jobs = jobs_from_data(os.path.abspath(a.from_data), a.voice_p1, a.voice_p2)
        jobs = [(k, t, v, os.path.join(a.work, k + '.mp3')) for k, t, v, _ in jobs]
    else:
        S = load_S(a.texts)
        jobs = []      # (key, text, voice, path)
        for pid, d in S.items():
            for para, arr in d.items():
                for i, t in enumerate(arr):
                    key = 'P%s_%s_%02d' % (pid, para.upper(), i + 1)
                    voice = a.voice_p1 if para.lower() == 'p1' else a.voice_p2
                    jobs.append((key, t, voice, os.path.join(a.work, key + '.mp3')))

    async def one(text, voice, path):
        if os.path.exists(path) and os.path.getsize(path) > 800:
            return
        for k in range(3):
            try:
                await edge_tts.Communicate(text, voice, rate=a.rate).save(path)
                return
            except Exception as e:
                print('  retry', os.path.basename(path), e)
                await asyncio.sleep(1.5)
        raise RuntimeError('配音失败: ' + path)

    sem = asyncio.Semaphore(6)

    async def guard(j):
        async with sem:
            await one(j[1], j[2], j[3])

    async def run_all():
        await asyncio.gather(*[guard(j) for j in jobs])

    if jobs:
        asyncio.run(run_all())

    ff = ffmpeg_bin(a.ffmpeg)
    res = {}
    for key, t, voice, path in jobs:
        src = path
        if ff:
            small = path.replace('.mp3', '_s.mp3')
            subprocess.run([ff, '-v', 'error', '-y', '-i', path, '-ac', '1',
                            '-ar', '22050', '-b:a', '24k', small], check=True)
            src = small
        else:
            print('! 未找到 ffmpeg，音频不压缩，成品会偏大')
        res[key] = 'data:audio/mpeg;base64,' + base64.b64encode(open(src, 'rb').read()).decode()

    if a.merge and os.path.exists(a.merge):
        old = json.loads(open(a.merge, encoding='utf-8').read().strip()[len('window.SND='):].rstrip(';'))
        keep = {k: v for k, v in old.items() if k not in res}
        res.update(keep)
        print('  合并保留 %d 条旧音频' % len(keep))

    res = dict(sorted(res.items()))
    js = 'window.SND=' + json.dumps(res, ensure_ascii=False) + ';'
    open(a.out, 'w', encoding='utf-8').write(js)
    print('✓ 配音 %d 句 → %s (%.0f KB)' % (len(jobs), a.out, os.path.getsize(a.out) / 1024))


if __name__ == '__main__':
    main()
