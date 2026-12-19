# -*- coding: utf-8 -*-
"""S35-01 标字器：裁水印 →（可选）找标题带边界 → 窄过渡 → 压单词

★ 铁律：画面内不得出现单词。压字是**可选工序**，只有用户明确要求时才跑。
   默认用法是 --crop-only，只裁掉右下角水印，一个字都不加。

用法
    python3 letter.py --crop-only abandon 原图.png 输出.png      # 默认：只裁水印
    python3 letter.py abandon 原图.png 输出.png                  # 用户明确要求时：压字
    python3 letter.py ability 原图.png 输出.png --fs 158 --color 17264d
    python3 letter.py able 原图.png 输出.png --auto --crop 0.92 --band 22

参数
    --crop-only  只裁水印不压字（默认推荐，对应"图上不出现单词"的铁律）
    --fs      字号（默认 158，同系列保持字高一致；改它会破坏一套图的统一）
    --auto    按标题带高度自动取字号（单张追求饱满时用，多词系列别用）
    --color   字色，十六进制，默认 17264d（深藏青）
    --crop    底部裁切比例，默认 0.92（去右下角 AI 水印）
    --band    接缝过渡带像素，默认 22（96 会把幕布雾成灰，别贪）
    --pos     字在标题带内的垂直位置，0~1，默认 0.52
"""
import argparse, os, sys
from PIL import Image, ImageDraw, ImageFont

FONT_CANDIDATES = [
    ('/System/Library/Fonts/Avenir Next.ttc', 8),      # Heavy
    ('/System/Library/Fonts/HelveticaNeue.ttc', 2),
    ('/System/Library/Fonts/Supplemental/Arial Bold.ttf', 0),
]


def load_font(size):
    for path, idx in FONT_CANDIDATES:
        if os.path.exists(path):
            try:
                return ImageFont.truetype(path, size, index=idx)
            except Exception:
                continue
    raise SystemExit('找不到可用字体')


def find_seam(im, thresh=26):
    """顶部纯色标题带的下边界：逐行与首行均值比对"""
    W, H = im.size
    top = im.crop((0, 0, W, 10)).resize((1, 1), Image.LANCZOS).getpixel((0, 0))
    for y in range(12, int(H * 0.5)):
        c = im.crop((0, y, W, y + 2)).resize((1, 1), Image.LANCZOS).getpixel((0, 0))
        if sum(abs(a - b) for a, b in zip(c, top)) > thresh:
            return y, top
    return int(H * 0.25), top


def feather(im, seam, col, band=22):
    """只软化接缝，不做大面积羽化"""
    W = im.size[0]
    for i in range(band):
        y = seam + i
        if y >= im.size[1]:
            break
        a = 0.85 * (1 - i / band) ** 1.1
        row = im.crop((0, y, W, y + 1))
        im.paste(Image.blend(row, Image.new('RGB', (W, 1), col), a), (0, y))
    return im


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('word')
    ap.add_argument('src')
    ap.add_argument('out')
    ap.add_argument('--fs', type=int, default=158)
    ap.add_argument('--auto', action='store_true')
    ap.add_argument('--color', default='17264d')
    ap.add_argument('--crop', type=float, default=0.92)
    ap.add_argument('--band', type=int, default=22)
    ap.add_argument('--pos', type=float, default=0.52)
    ap.add_argument('--width', type=int, default=1024)
    ap.add_argument('--crop-only', action='store_true',
                    help='只裁水印不压字（默认推荐：图上不出现单词）')
    ap.add_argument('--trim-band', action='store_true',
                    help='配合 --crop-only：把顶部预留给标题的空白带一起裁掉（复用顶字版原图时用）')
    a = ap.parse_args()

    im = Image.open(a.src).convert('RGB')
    if a.crop < 1:
        im = im.crop((0, 0, im.size[0], int(im.size[1] * a.crop)))
    im = im.resize((a.width, int(a.width * im.size[1] / im.size[0])), Image.LANCZOS)

    if a.crop_only:
        trim = 0
        if a.trim_band:
            seam, _ = find_seam(im)
            if seam > 40:
                im = im.crop((0, seam, im.size[0], im.size[1]))
                trim = seam
        im.save(a.out, 'PNG')
        print(f'{a.word}: {im.size[0]}x{im.size[1]}  仅裁水印、图上无字'
              + (f'，另裁顶部空带 {trim}px' if trim else '') + f'  -> {a.out}')
        return

    seam, top_col = find_seam(im)
    im = feather(im, seam, top_col, a.band)

    fs = int(seam * 0.55) if a.auto else a.fs
    fs = max(80, min(fs, 240))
    f = load_font(fs)
    d = ImageDraw.Draw(im)

    bb = d.textbbox((0, 0), a.word, font=f)
    tw = bb[2] - bb[0]
    xh = d.textbbox((0, 0), 'x', font=f)
    # 按 x-height 居中：有 y/g/p 下伸部时整行才不会顶偏
    x = (im.size[0] - tw) / 2 - bb[0]
    y = seam * a.pos - (xh[3] - xh[1]) / 2 - xh[1]
    d.text((x, y), a.word, font=f, fill='#' + a.color)

    im.save(a.out, 'PNG')
    pct = tw / im.size[0]
    print(f'{a.word}: {im.size[0]}x{im.size[1]}  seam={seam}({seam/im.size[1]:.0%})  '
          f'fs={fs}  字宽={int(tw)}({pct:.0%})  词占带宽={pct/(1):.0%}  -> {a.out}')
    if pct > 0.86:
        print('  ⚠ 字太宽，可能压到两侧，考虑 --fs 调小')


if __name__ == '__main__':
    main()
