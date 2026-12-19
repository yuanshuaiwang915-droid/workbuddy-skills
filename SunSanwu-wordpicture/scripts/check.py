# -*- coding: utf-8 -*-
"""S35-01 出图自检（两种模式）

铁律：画面内不得出现任何文字。所以**默认是无字模式**——查画幅、标题带是否干净、
带上有没有疑似模型写的字。只有用户明确要求"把单词压到图上"时，才加 --word
走压字版的七项（居中/越界/字高/字宽/字色）。

用法
    python3 check.py 成品.png                  # 无字模式（默认，模型直出图）
    python3 check.py 成品.png --word           # 压字模式（脚本标过字之后）
    python3 check.py 成品.png --json
    python3 check.py 成品.png --wm             # 额外查右下角水印（背景深色时会误报）

退出码 0 = 全过（允许 WARN），1 = 有 FAIL
"""
import argparse, json, sys
import numpy as np
from PIL import Image

INK = (23, 38, 77)          # 压字模式的墨色 #17264d
DARK = 110                  # 判"深色墨点"的亮度线


def seam_of(im):
    """标题带下边界：只取左右两端 10% 列，避开中央大字"""
    a = np.asarray(im.convert('RGB')).astype(np.int16)
    H, W, _ = a.shape
    edge = np.concatenate([a[:, :int(W * 0.10)], a[:, int(W * 0.90):]], axis=1)
    rowcol = edge.reshape(H, -1, 3).mean(axis=1)          # 每行均色
    base = rowcol[:8].mean(axis=0)                        # 顶部基准色
    diff = np.abs(rowcol - base).sum(axis=1)
    for y in range(14, int(H * 0.55)):
        if diff[y] > 20:
            return y, tuple(int(v) for v in base)
    return int(H * 0.25), tuple(int(v) for v in base)


def lum_of(arr3):
    return 0.299 * arr3[:, :, 0] + 0.587 * arr3[:, :, 1] + 0.114 * arr3[:, :, 2]


def check(path, word_mode=False, wm=False):
    im = Image.open(path).convert('RGB')
    W, H = im.size
    a = np.asarray(im).astype(np.int16)
    R = {'file': path, 'size': [W, H], 'mode': 'word' if word_mode else 'clean', 'items': []}

    def add(level, key, msg):
        R['items'].append({'level': level, 'key': key, 'msg': msg})

    # 1 画幅
    ratio = W / H
    if 1.0 <= ratio <= 1.15:
        add('PASS', 'aspect', f'画幅 {W}x{H}（{ratio:.2f}:1），裁水印后的标准比例')
    elif abs(ratio - 1) <= 0.02:
        add('PASS', 'aspect', f'画幅 {W}x{H}（1:1）')
    else:
        add('WARN', 'aspect', f'画幅 {W}x{H}（{ratio:.2f}:1），偏离词卡栅格')

    seam, col = seam_of(im)
    band = seam / H
    R['seam'] = seam
    R['band_color'] = list(col)[:3]

    # 2 标题带（无字模式下只作参考：不留白也能用，只是以后压字没地方）
    if 0.18 <= band <= 0.42:
        add('PASS', 'band', f'标题带占高 {band:.0%}，够放一行大字')
    elif band < 0.18:
        add('WARN', 'band', f'顶部留白只有 {band:.0%}；不压字没问题，若要压字必重画（写死 top 26% empty）')
    else:
        add('WARN', 'band', f'标题带占高 {band:.0%}，偏空')

    # 3 带上是否干净 —— 无字模式的命门
    region = a[:seam, int(W * 0.04):int(W * 0.96), :]
    lum = lum_of(region.astype(float))
    dark = int((lum < DARK).sum())
    ratio_dark = dark / lum.size
    flat = float(lum.std())

    if not word_mode:
        # 真有一条"浅色平带"才谈"带上有没有字"：亮像素占多数、且亮像素本身够平
        light = lum >= DARK
        lr = float(light.mean())
        lstd = float(lum[light].std()) if lr > 0.02 else 99.0
        has_band = band >= 0.18 and lr >= 0.75 and lstd <= 14
        if has_band:
            if dark > 40:
                add('FAIL', 'noletter',
                    f'标题带内出现 {dark} 个深色像素（占 {ratio_dark:.2%}），疑似模型写了字/放了深色物件——裁掉或重画')
            else:
                add('PASS', 'noletter', f'标题带干净（深色像素 {dark} 个），画面内无字')
            add('PASS', 'flat', f'顶部为近纯色带（亮场标准差 {lstd:.0f}）')
        else:
            add('WARN', 'noletter',
                f'顶部不是浅色平带（留白 {band:.0%}、亮像素 {lr:.0%}），画面文字无法机检——必须目视四问：'
                '衣服有无印字／道具（桶、书、牌）有无标签／墙上有无海报门牌／有无数字编号')
            add('WARN', 'flat', f'顶部是场景本身，压字需另选位置')
        if wm:
            _wm(a, H, W, add)
        R['verdict'] = 'FAIL' if any(i['level'] == 'FAIL' for i in R['items']) else 'PASS'
        return R

    # ---- 以下为压字模式 ----
    mask = lum < DARK
    ys, xs = np.where(mask)
    if ys.size < 50:
        add('FAIL', 'word', '标题带内找不到深色文字，可能没压字或字被场景吞了')
        R['verdict'] = 'FAIL'
        return R
    x0, x1 = int(xs.min()) + int(W * 0.04), int(xs.max()) + int(W * 0.04)
    y0, y1 = int(ys.min()), int(ys.max())

    # 4 居中
    off = abs((x0 + x1) / 2 - W / 2) / W
    add('PASS' if off < 0.035 else 'FAIL', 'center',
        f'文字水平居中，偏移 {off:.1%}' if off < 0.035 else f'文字偏了 {off:.1%}')

    # 5 是否全在带内
    add('PASS' if y1 <= seam - 2 else 'FAIL', 'inside',
        f'文字底边 {y1} ≤ 带上界 {seam}' if y1 <= seam - 2 else f'文字底边 {y1} 越过带上界 {seam}')

    # 6 字高
    fh = (y1 - y0 + 1) / seam
    add('PASS' if 0.30 <= fh <= 0.80 else 'WARN', 'size',
        f'字高占带高 {fh:.0%}' + ('' if 0.30 <= fh <= 0.80 else '，偏' + ('小' if fh < 0.30 else '大')))

    # 7 字宽
    fw = (x1 - x0 + 1) / W
    add('PASS' if 0.35 <= fw <= 0.85 else 'WARN', 'width',
        f'字宽占画宽 {fw:.0%}' + ('' if 0.35 <= fw <= 0.85 else '，' + ('偏窄' if fw < 0.35 else '偏宽')))

    # 8 字色
    med = np.median(region[mask], axis=0).astype(float)
    d = int(np.abs(med - np.array(INK)).sum())
    add('PASS' if d < 100 else 'WARN', 'ink',
        f'字色 #{int(med[0]):02x}{int(med[1]):02x}{int(med[2]):02x}'
        + ('，与藏青 #17264d 一致' if d < 100 else '，偏离藏青'))

    if wm:
        _wm(a, H, W, add)

    R['verdict'] = 'FAIL' if any(i['level'] == 'FAIL' for i in R['items']) else 'PASS'
    return R


def _wm(a, H, W, add):
    box = a[int(H * 0.93):, int(H * 0.86):, :].astype(float)
    bl = lum_of(box)
    bright = float((bl > 205).mean())
    add('PASS' if bright < 0.02 else 'WARN', 'watermark',
        f'右下角高亮像素 {bright:.1%}' + ('，未见水印' if bright < 0.02 else '，浅底图可能有水印'))


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('img')
    ap.add_argument('--word', action='store_true', help='压字模式：检查已合成的单词位置/字高/字色')
    ap.add_argument('--json', action='store_true')
    ap.add_argument('--wm', action='store_true')
    a = ap.parse_args()
    r = check(a.img, a.word, a.wm)
    if a.json:
        print(json.dumps(r, ensure_ascii=False, indent=2))
    else:
        print(f"\n{r['file']}  {r['size'][0]}x{r['size'][1]}  "
              f"模式={r['mode']}  =>  {r['verdict']}")
        for i in r['items']:
            mark = {'PASS': '✔', 'WARN': '!', 'FAIL': '✘'}[i['level']]
            print(f"  {mark} [{i['level']}] {i['key']}: {i['msg']}")
    sys.exit(0 if r['verdict'] == 'PASS' else 1)
