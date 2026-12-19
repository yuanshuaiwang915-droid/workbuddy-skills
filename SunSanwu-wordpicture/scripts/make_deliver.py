# -*- coding: utf-8 -*-
"""批量模式收尾：**一次出三件套**（HTML 内嵌图 / 图片压缩包 / 两列 Excel）。

⚠ 这一步是「用户确认文本无误」之后才允许跑的。不要拿未确认的文本直接跑。

用法
  python3 make_deliver.py --data data/batch.json --img-dir img \\
      --prefix FE060课标词汇1到100 --style FE-060

产物（都在 --out-dir，默认 data 的上一级）
  <prefix>.html    单文件，图已 base64 内嵌，可直接发群
  <prefix>.zip     图片包，成员名 3101_abundant.png（按序号排）
  <prefix>.xlsx    两列：词条 / 例句（英文＋汉译换行）

关键参数
  --web-size 760 --quality 90   HTML 里的图压到这个边长（100 张约 12–16MB；太小会糊）
  --zip-size 1024 --zip-format jpg|png  压缩包里放多大、什么格式（png 体积约 5 倍）
  --zip-name  用户点名了压缩包名就原样照抄（含重复串也别改）
  --allow-missing  有词条缺句/缺图也照出（默认直接报错停下，不给半成品）
"""
import argparse
import io
import json
import re
import os
import sys
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)


def resolve(p, img_dir=''):
    if not p:
        return ''
    if os.path.isabs(p) and os.path.exists(p):
        return p
    for base in (img_dir, '.'):
        q = os.path.join(base, p) if base else p
        if os.path.exists(q):
            return q
    return ''


def entry_imgs(w):
    """→ [(风格标签, 路径)]；单画风走 img，双画风走 imgs"""
    if w.get('imgs'):
        return [(x.get('label', ''), x.get('src', '')) for x in w['imgs']]
    return [('', w.get('img', ''))]


def shrink(src, dst, size, quality):
    from PIL import Image
    im = Image.open(src).convert('RGB')
    im = im.resize((size, size), Image.LANCZOS)
    os.makedirs(os.path.dirname(os.path.abspath(dst)) or '.', exist_ok=True)
    im.save(dst, 'JPEG', quality=quality, optimize=True, progressive=True)
    return os.path.getsize(dst)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--data', required=True)
    ap.add_argument('--img-dir', default='')
    ap.add_argument('--prefix', required=True, help='三件套共用名，如 FE060课标词汇1到100')
    ap.add_argument('--out-dir', default='')
    ap.add_argument('--style', default='', help='单画风标号，仅用于页面副标题，如 FE-060')
    ap.add_argument('--title', default='')
    ap.add_argument('--kicker', default='')
    ap.add_argument('--sub', default='')
    ap.add_argument('--web-size', type=int, default=760)
    ap.add_argument('--quality', type=int, default=90)
    ap.add_argument('--zip-size', type=int, default=1024)
    ap.add_argument('--zip-format', choices=['jpg', 'png'], default='jpg')
    ap.add_argument('--zip-name', default='', help='压缩包名（不含 .zip）；默认 <prefix>')
    ap.add_argument('--no-zip', action='store_true')
    ap.add_argument('--no-xlsx', action='store_true')
    ap.add_argument('--allow-missing', action='store_true')
    a = ap.parse_args()

    items = [w for w in json.load(open(a.data, encoding='utf-8')) if not w.get('error')]
    d = os.path.dirname(os.path.abspath(a.data))
    # data/ 在子目录里时，三件套放到它的上一级（项目根），不要埋在 data 里
    out_dir = a.out_dir or (os.path.dirname(d) if os.path.basename(d) == 'data' else d)
    os.makedirs(out_dir, exist_ok=True)

    # ---- 1. 先校验：缺句缺图就停，不交半成品
    bad = []
    for w in items:
        miss = []
        if not (w.get('sen') or '').strip():
            miss.append('例句')
        if not (w.get('zh') or '').strip():
            miss.append('汉译')
        if not resolve(entry_imgs(w)[0][1], a.img_dir):
            miss.append('图片')
        if miss:
            bad.append(f"{w['w']}（缺 {'、'.join(miss)}）")
    if bad and not a.allow_missing:
        print('✘ 有 %d 条不完整，停下：\n  ' % len(bad) + '\n  '.join(bad[:15]))
        raise SystemExit('补完再跑；确实要强行出，加 --allow-missing')
    if bad:
        print('! 带病出图 %d 条：%s' % (len(bad), '、'.join(b.split('（')[0] for b in bad[:8])))

    # ---- 2. HTML 用的压缩图
    web_dir = os.path.join(out_dir, 'build', 'web')
    os.makedirs(web_dir, exist_ok=True)
    for i, w in enumerate(items, 1):
        new = []
        for k, (tag, src) in enumerate(entry_imgs(w), 1):
            p = resolve(src, a.img_dir)
            if not p:
                new.append({'label': tag, 'src': ''})
                continue
            dst = os.path.join(web_dir, f"w{i:03d}_{k}.jpg")
            shrink(p, dst, a.web_size, a.quality)
            new.append({'label': tag, 'src': dst, 'orig': p})
        if w.get('imgs'):
            w['imgs'] = [{'label': x['label'], 'src': x['src']} for x in new]
        else:
            w['img'] = new[0]['src']

    tmp = os.path.join(out_dir, 'build', '_inline.json')
    with open(tmp, 'w', encoding='utf-8') as f:
        json.dump(items, f, ensure_ascii=False)

    html = os.path.join(out_dir, a.prefix + '.html')
    style = a.style or '词图卡'
    title = a.title or f'{style} · 一图一词'
    kicker = a.kicker or f'{style} · One Word One Scene'
    sub = a.sub or '图上不写一个字母，词义全靠人物、动作、道具和旁观者承担。'
    if any(w.get('imgs') for w in items):
        from build_duo import build as build_duo
        build_duo(tmp, html, title, sub, kicker, inline=True, img_root=out_dir)
    else:
        from build_page import build as build_page
        build_page(tmp, html, inline=True, title=title, sub=sub, kicker=kicker,
                   img_root=out_dir, plain=True)
    print(f'✔ {html}  {os.path.getsize(html) / 1048576:.1f} MB  {len(items)} 词')

    # ---- 3. 图片压缩包（原尺寸，成员名按序号排）
    if not a.no_zip:
        zpath = os.path.join(out_dir, (a.zip_name or a.prefix) + '.zip')
        ext = 'jpg' if a.zip_format == 'jpg' else 'png'
        n_img = 0
        with zipfile.ZipFile(zpath, 'w', zipfile.ZIP_DEFLATED, compresslevel=6) as z:
            for i, w in enumerate(items, 1):
                seq = w.get('seq') or i
                srcs = [resolve(x.get('src', ''), a.img_dir) for x in w.get('imgs') or []]
                if not srcs:
                    srcs = [resolve(w.get('img', ''), a.img_dir)]
                for k, p in enumerate(srcs):
                    if not p:
                        continue
                    from PIL import Image
                    im = Image.open(p).convert('RGB')
                    if max(im.size) != a.zip_size:
                        im = im.resize((a.zip_size, a.zip_size), Image.LANCZOS)
                    buf = io.BytesIO()
                    if ext == 'jpg':
                        im.save(buf, 'JPEG', quality=92, optimize=True, progressive=True)
                    else:
                        im.save(buf, 'PNG', optimize=True)
                    if len(srcs) == 1:
                        suffix = ''
                    else:
                        tag = (w['imgs'][k].get('label') or '').split('·')[0]
                        code = re.sub(r'[^A-Za-z0-9-]', '', tag) or str(k + 1)
                        suffix = '_' + code
                    z.writestr(f"{seq}_{w['w']}{suffix}.{ext}", buf.getvalue())
                    n_img += 1
        print(f'✔ {zpath}  {os.path.getsize(zpath) / 1048576:.1f} MB  {n_img} 张')

    # ---- 4. 两列 Excel
    if not a.no_xlsx:
        import subprocess
        xpath = os.path.join(out_dir, a.prefix + '.xlsx')
        subprocess.run([sys.executable, os.path.join(HERE, 'export_excel.py'),
                        '--data', tmp, '--out', xpath], check=True)

    os.remove(tmp)
    names = [a.prefix + '.html']
    if not a.no_zip:
        names.append((a.zip_name or a.prefix) + '.zip')
    if not a.no_xlsx:
        names.append(a.prefix + '.xlsx')
    print('\n★ 三件套齐了：' + ' / '.join(names))
    return 0


if __name__ == '__main__':
    sys.exit(main())
