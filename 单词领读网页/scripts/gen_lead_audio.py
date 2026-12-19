# -*- coding: utf-8 -*-
"""为「单词领读」生成每个词条的男声+女声连读 mp3（中间不停）。

输出：audio_w/u{单元序号}_{序号}.mp3
音色：英式男声 en-GB-RyanNeural + 英式女声 en-GB-SoniaNeural
      （词汇表音标为英式，故用英音；改音色只动 VOICES）
用法：python gen_lead_audio.py [--only u0]
"""
import asyncio, json, os, re, shutil, subprocess, sys, tempfile

BASE = os.getcwd()
WL = os.path.join(BASE, 'wordlist.json')
OUTDIR = os.path.join(BASE, 'audio_w')
TMP = os.path.join(BASE, '.tts_tmp')
# Windows 上 ffmpeg 通常在 PATH；macOS 旧路径保留为 fallback
FFMPEG = os.environ.get('FFMPEG_BIN') or shutil.which('ffmpeg') or os.path.expanduser('~/.workbuddy/skills/generatevoice/bin/ffmpeg')
VOICES = [('M', 'en-GB-RyanNeural'), ('F', 'en-GB-SoniaNeural')]
CONC = 8
RATE = '-10%'          # 领读稍慢一点，方便跟读

def speakable(w):
    s = w
    s = re.sub(r'\([^)]*\)', ' ', s)          # 去掉 (on sth) 这类补语括号
    s = re.sub(r"\bsb's\b", 'someone’s', s)
    s = re.sub(r"\bsb\b", 'someone', s)
    s = re.sub(r"\bsth\b", 'something', s)
    s = re.sub(r'\s+', ' ', s).strip()
    return s

async def one(text, voice, path, sem, logs):
    import edge_tts
    for attempt in range(4):
        try:
            async with sem:
                c = edge_tts.Communicate(text, voice, rate=RATE)
                await c.save(path)
            if os.path.getsize(path) > 800:
                return True
        except Exception as e:
            logs.append(f'retry {attempt} {voice} {text!r}: {e}')
            await asyncio.sleep(0.8 * (attempt + 1))
    return False

async def run(units, only=None):
    os.makedirs(OUTDIR, exist_ok=True)
    os.makedirs(TMP, exist_ok=True)
    sem = asyncio.Semaphore(CONC)
    logs = []
    jobs = []
    for ui, (uname, items) in enumerate(units.items()):
        if only is not None and f'u{ui}' != only:
            continue
        for ni, it in enumerate(items):
            out = os.path.join(OUTDIR, f'u{ui}_{ni}.mp3')
            if os.path.exists(out) and os.path.getsize(out) > 800:
                continue
            txt = speakable(it['w'])
            for tag, voice in VOICES:
                p = os.path.join(TMP, f'u{ui}_{ni}_{tag}.mp3')
                jobs.append((one(txt, voice, p, sem, logs), out, p))
    print(f'待合成 {len(jobs)} 段音频', flush=True)
    done = 0
    BATCH = 60
    for i in range(0, len(jobs), BATCH):
        chunk = jobs[i:i + BATCH]
        res = await asyncio.gather(*[c[0] for c in chunk])
        for ok, (_, out, p) in zip(res, chunk):
            if not ok:
                print('  合成失败', p, flush=True)
        # 拼接本批已就绪的
        groups = {}
        for ok, (_, out, p) in zip(res, chunk):
            if ok:
                groups.setdefault(out, []).append(p)
        for out, ps in groups.items():
            parts = [p for p in ps]
            if len(parts) < len(VOICES):
                continue
            parts = [p for p in parts]      # 顺序天然为 VOICES 顺序（男→女）
            cmd = [FFMPEG, '-v', 'error', '-y']
            for p in parts:
                cmd += ['-i', p]
            fc = ''.join(f'[{k}:a]apad=pad_dur=0.2[a{k}];' for k in range(len(parts))) + \
                 ''.join(f'[a{k}]' for k in range(len(parts))) + f'concat=n={len(parts)}:v=0:a=1[out]'
            cmd += ['-filter_complex', fc, '-map', '[out]', '-ac', '1', '-ar', '22050', '-b:a', '32k', out]
            subprocess.run(cmd, check=False)
        done += len(chunk)
        print(f'  ...{done}/{len(jobs)}', flush=True)
    for f in os.listdir(TMP):
        try: os.remove(os.path.join(TMP, f))
        except OSError: pass
    try: os.rmdir(TMP)
    except OSError: pass
    n = len([f for f in os.listdir(OUTDIR) if f.endswith('.mp3')])
    print(f'完成，audio_w 共 {n} 个 mp3', flush=True)
    if logs:
        print('异常记录:', len(logs), logs[:5])

if __name__ == '__main__':
    units = json.load(open(WL, encoding='utf-8'))
    only = None
    if '--only' in sys.argv:
        only = sys.argv[sys.argv.index('--only') + 1]
    asyncio.run(run(units, only))
