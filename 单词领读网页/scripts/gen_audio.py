# -*- coding: utf-8 -*-
"""为每条例句生成 generatevoice(Edge TTS) mp3，命名 audio/<idx>.mp3（idx 与 all.json 行序一致）。
不调用任何 delete/replace（规避沙箱删除守卫），直接由 edge-tts 写出 mp3。
断点续跑：已存在且 >2000 字节视为完成跳过。"""
import asyncio, os, json, sys
import edge_tts

VOICE = 'en-US-AriaNeural'
BASE = os.environ.get('VOCAB_BASE') or os.getcwd()
OUT = sys.argv[2] if len(sys.argv) > 2 else os.path.join(BASE, 'audio')
SRC = sys.argv[1] if len(sys.argv) > 1 else os.path.join(BASE, 'all.json')
SEM = asyncio.Semaphore(10)
rows = json.load(open(SRC, encoding='utf-8'))
os.makedirs(OUT, exist_ok=True)
done = 0
lock = asyncio.Lock()

async def proc(i, text):
    global done
    if not (text or '').strip():        # 只有释义、没有例句的词条（教材词汇表补入）→ 无音频
        return
    final = os.path.join(OUT, f'{i}.mp3')
    try:
        if os.path.getsize(final) > 2000:
            async with lock:
                done += 1
            return
    except OSError:
        pass
    try:
        comm = edge_tts.Communicate(text, VOICE)
        await comm.save(final)
    except Exception as e:
        print('ERR', i, str(e)[:160])
    async with lock:
        done += 1
        if done % 100 == 0:
            print('progress', done, '/', len(rows), flush=True)

async def main():
    await asyncio.gather(*[proc(i, r['en']) for i, r in enumerate(rows)])

if __name__ == '__main__':
    asyncio.run(main())
    print('TOTAL', len(rows), flush=True)
