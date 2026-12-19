# -*- coding: utf-8 -*-
"""把出图整理成"满幅正方形"：抹水印灰字 → 白点归一 → 裁到画心 → 补白成方 → 1024×1024。

为什么需要：同一页并排两种画风时，图幅不齐最扎眼 ——
  · 黏土图（S35-01）画面撑满，只有右下角 AI 水印，用 letter.py --crop-only 裁掉即可；
  · 墨线图（FE-060）画面四周留白极大，画心只占七成，直接并排会显得小一号，必须裁到画心再补方；
  · 偶尔出图会在画面中部印一行浅灰水印字（"pure white" 之类），不在底部，letter.py 裁不到，
    用 --blank 指定矩形把它抹白。

用法
  python3 fit_square.py raw/a.png                       # 就地覆盖
  python3 fit_square.py raw/a.png --out img/a.png --pad 0.03
  python3 fit_square.py raw/a.png --blank 620,760,980,880          # 抹白该矩形内的浅灰字
  python3 fit_square.py raw/a.png --white 251,250,244              # 纸张偏暖：白点归一
  python3 fit_square.py raw/a.png --mode center --crop 0.92        # 满幅手绘图：居中裁方
  python3 fit_square.py raw/a.png --paper 247,235,212              # 手绘图提亮纸色（保留暖调）
  python3 fit_square.py raw/*.png --out-dir img                    # 批量

两种成方方式
  --mode bbox（默认）：按内容包围盒裁画心再补白。适合"画心只占七成"的留白型墨线图。
  --mode center     ：画面已满幅（画心贴边）时用，居中裁成正方形；不要再给 --pad，
                      否则四周会多出一圈白边，和满幅黏土图并排就露馅。

参数
  --pad     画心外留白比例，默认 0.03（小林风格留白多，可给 0.05–0.08，但两图要一致）
  --threshold  判"有内容"的暗度阈值，默认 242（越大越容易把浅灰纸纹也当内容）
  --blank   X0,Y0,X1,Y1，可重复；只抹该区间内"近中性浅灰"的像素，不动线条
  --white   R,G,B，按此白点做线性归一（lo 固定 7,6,5），让两张图纸质一致
  --paper   R,G,B，实测纸张色，按比值放大到 --paper-target（默认 252,248,240）；
            比 --white 温和，保留纸的暖调，专治"米色纸发黄发旧"
  --crop    先裁掉底部若干比例（默认 1.0 不裁；0.92 去右下 AI 水印）
  --size    输出边长，默认 1024
"""
import argparse
import os
import sys

try:
    from PIL import Image
except ImportError:
    sys.exit('缺 Pillow：python3 -m pip install Pillow')


def blank_grey(im, rect, lo=185, hi=250, neutral=14):
    """把矩形内的近中性浅灰像素抹成纯白（专治中部浅灰水印字）"""
    a = im.load()
    x0, y0, x1, y1 = rect
    n = 0
    for y in range(max(0, y0), min(im.height, y1)):
        for x in range(max(0, x0), min(im.width, x1)):
            r, g, b = a[x, y]
            if max(r, g, b) - min(r, g, b) <= neutral and lo <= (r + g + b) / 3 <= hi:
                a[x, y] = (255, 255, 255)
                n += 1
    return n


def normalize_white(im, hi):
    px = im.load()
    lo = (7, 6, 5)
    k = [255.0 / max(1.0, hi[i] - lo[i]) for i in range(3)]
    for y in range(im.height):
        for x in range(im.width):
            p = px[x, y]
            px[x, y] = tuple(min(255, max(0, int((p[i] - lo[i]) * k[i]))) for i in range(3))
    return im


def paper_gain(im, paper, target=(252, 248, 240)):
    """手绘图提亮纸色：按实测纸色与目标纸色的比值整体放大，保留暖调（比 --white 温和）"""
    import numpy as np
    a = np.asarray(im).astype(np.float32)
    gain = np.array([target[i] / max(1.0, paper[i]) for i in range(3)], dtype=np.float32)
    a = np.clip(a * gain, 0, 255)
    return Image.fromarray(a.astype(np.uint8))


def fit_center(im, dst, src='', size=1024, crop=1.0):
    """画面已满幅：先按比例裁掉底部，再居中裁成正方向"""
    if crop < 1.0:
        im = im.crop((0, 0, im.width, int(im.height * crop)))
    w, h = im.size
    s = min(w, h)
    im = im.crop(((w - s) // 2, (h - s) // 2, (w - s) // 2 + s, (h - s) // 2 + s))
    im.resize((size, size), Image.LANCZOS).save(dst)
    print(f'{src} -> {dst}  居中裁方 {s}×{s} -> {size}  (crop {crop})')
    return dst


def fit_square(src, dst, pad=0.03, threshold=242, size=1024, blanks=(), white=None, paper=None,
               mode='bbox', crop=1.0, paper_target=(252, 248, 240)):
    im = Image.open(src).convert('RGB')
    for rect in blanks:
        blank_grey(im, rect)
    if paper:
        im = paper_gain(im, paper, paper_target)
    if white:
        im = normalize_white(im, white)
    if mode == 'center':
        return fit_center(im, dst, src, size, crop)
    g = im.convert('L')
    mask = g.point(lambda v: 255 if v < threshold else 0)
    box = mask.getbbox()
    if not box:
        sys.exit(f'{src}: 整张都近白，没有画心')
    x0, y0, x1, y1 = box
    w, h = x1 - x0, y1 - y0
    side = int(max(w, h) * (1 + pad * 2))
    cx, cy = (x0 + x1) // 2, (y0 + y1) // 2
    bx0, by0 = cx - side // 2, cy - side // 2
    canvas = Image.new('RGB', (side, side), (255, 255, 255))
    crop = im.crop((max(0, bx0), max(0, by0), min(im.width, bx0 + side), min(im.height, by0 + side)))
    canvas.paste(crop, ((side - crop.width) // 2, (side - crop.height) // 2))
    canvas.resize((size, size), Image.LANCZOS).save(dst)
    print(f'{src} -> {dst}  画心 {w}×{h} -> {side} -> {size}  (pad {pad})')
    return dst


def parse_rect(s):
    v = [int(x) for x in s.replace(' ', '').split(',')]
    if len(v) != 4:
        sys.exit(f'--blank 要 4 个数：X0,Y0,X1,Y1，收到 {s}')
    return tuple(v)


def parse_rgb(s):
    v = [int(x) for x in s.replace(' ', '').split(',')]
    if len(v) != 3:
        sys.exit(f'--white 要 3 个数：R,G,B，收到 {s}')
    return tuple(v)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('files', nargs='+')
    ap.add_argument('--out', help='单文件输出路径（只处理一张时用）')
    ap.add_argument('--out-dir', help='批量输出目录')
    ap.add_argument('--pad', type=float, default=0.03)
    ap.add_argument('--threshold', type=int, default=242)
    ap.add_argument('--size', type=int, default=1024)
    ap.add_argument('--blank', action='append', default=[], help='X0,Y0,X1,Y1，可重复')
    ap.add_argument('--white', help='R,G,B 白点归一')
    ap.add_argument('--paper', help='R,G,B 实测纸色，温和提亮到 --paper-target')
    ap.add_argument('--paper-target', default='252,248,240')
    ap.add_argument('--mode', choices=['bbox', 'center'], default='bbox')
    ap.add_argument('--crop', type=float, default=1.0, help='先裁掉底部比例，0.92 去 AI 水印')
    a = ap.parse_args()

    blanks = [parse_rect(s) for s in a.blank]
    white = parse_rgb(a.white) if a.white else None
    paper = parse_rgb(a.paper) if a.paper else None
    ptgt = parse_rgb(a.paper_target)

    if a.out and len(a.files) > 1:
        sys.exit('--out 只能配一张图；多张用 --out-dir')
    if a.out_dir:
        os.makedirs(a.out_dir, exist_ok=True)
    for f in a.files:
        if a.out:
            dst = a.out
        elif a.out_dir:
            dst = os.path.join(a.out_dir, os.path.basename(f))
        else:
            dst = f
        fit_square(f, dst, a.pad, a.threshold, a.size, blanks, white, paper, a.mode, a.crop, ptgt)


if __name__ == '__main__':
    main()
