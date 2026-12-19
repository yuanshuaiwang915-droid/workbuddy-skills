# -*- coding: utf-8 -*-
"""抓取每个单词的音标(IPA)与汉语释义(含词性)，写入 dict_cache.json。
数据源：有道 jsonapi（ec 块：usphone/ukphone 音标，trs 释义含词性）。
带并发 + 重试 + 本地缓存；失败词留空，不阻断。"""
import urllib.request, json, ssl, re, time, sys, os
from concurrent.futures import ThreadPoolExecutor, as_completed

ctx = ssl.create_default_context(); ctx.check_hostname=False; ctx.verify_mode=ssl.CERT_NONE
CACHE = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.getcwd(), 'dict_cache.json')
OUT = CACHE

def get(url, t=20):
    req = urllib.request.Request(url, headers={'User-Agent':'Mozilla/5.0','Referer':'https://dict.youdao.com/'})
    return urllib.request.urlopen(req, timeout=t, context=ctx).read().decode('utf-8','ignore')

def fetch_one(w):
    """返回 (word, ipa, zh)"""
    try:
        raw = get('https://dict.youdao.com/jsonapi?q=' + urllib.parse.quote(w), t=20)
        j = json.loads(raw)
        ec = j.get('ec') or {}
        wd = (ec.get('word') or [{}])[0] if isinstance(ec.get('word'), list) else {}
        ipa = (wd.get('usphone') or wd.get('ukphone') or '').strip()
        # 释义：取每条 trs 的第一义（含词性），拼成 "n. 潜力；adj. 潜在的"
        senses = []
        for tr in (wd.get('trs') or []):
            node = tr.get('tr') or []
            if not node: continue
            inner = node[0] if isinstance(node[0], dict) else {}
            lst = inner.get('l') or {}
            items = lst.get('i') if isinstance(lst, dict) else []
            if isinstance(items, str): items = [items]
            txt = ''.join(items).strip()
            # 去掉首尾多余标点
            txt = txt.strip(' .;；、')
            if txt: senses.append(txt)
        zh = '；'.join(senses)
        return (w, ipa, zh)
    except Exception as e:
        return (w, '', '')

def load_cache():
    if os.path.exists(CACHE):
        try: return json.load(open(CACHE, encoding='utf-8'))
        except: return {}
    return {}

def main():
    if sys.argv[1:2] == ['--file']:
        words = [l.strip() for l in open(sys.argv[2], encoding='utf-8') if l.strip()]
    else:
        words = sys.argv[1:]
    cache = load_cache()
    todo = [w for w in words if w not in cache]
    print('need fetch', len(todo), 'cached', len(cache))
    def worker(w):
        for attempt in range(4):
            try:
                return fetch_one(w)
            except Exception:
                time.sleep(0.5 + attempt*0.7)
        return (w, '', '')
    if todo:
        with ThreadPoolExecutor(max_workers=8) as ex:
            futs = {ex.submit(worker, w): w for w in todo}
            done = 0
            for f in as_completed(futs):
                w, ipa, zh = f.result()
                cache[w] = {'ipa': ipa, 'zh': zh}
                done += 1
                if done % 50 == 0:
                    json.dump(cache, open(OUT,'w',encoding='utf-8'), ensure_ascii=False)
                    print('progress', done, '/', len(todo))
    json.dump(cache, open(OUT,'w',encoding='utf-8'), ensure_ascii=False)
    print('done total', len(cache))
    # 打印样例
    for w in words[:8]:
        c = cache.get(w, {})
        print(w, '|', c.get('ipa',''), '|', c.get('zh',''))

if __name__ == '__main__':
    main()
