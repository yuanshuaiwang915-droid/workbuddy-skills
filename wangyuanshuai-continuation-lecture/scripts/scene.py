#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""六幕场景 SVG 部件库 —— 讲评页第 ④ 节的插画引擎。

模型不手写 SVG，而是写一份「场景描述 JSON」，由本模块渲染成与范式页面
完全一致的手绘风插画（640×280、黑描边 4px、圆头圆角）。

用法（命令行）：
    python scripts/scene.py scenes.json -o out.svg          # 批量渲染成 SVG 片段
    python scripts/scene.py scenes.json --check             # 只校验不出图

在 Python 里：
    from scene import render_scene, validate_scene
    svg = render_scene({"bg": "#fdecec", "items": [...]})

设计约束（不要改）：
  * 画布 640×280；地面条 y=215（stand 场景）或 y=220（bed 场景）
  * 全局 stroke="#2b2b2b" stroke-width="4" round —— 由 <svg> 根属性统一给出，
    部件内部一律不写 stroke 属性，只写 fill（开放路径写 fill="none"）
  * 肤色 #f6c9a8；裤子 #34495e（深 #2c3e50）；地面 #e8d9c5
  * 背景色按幕取 SCENE_BG，不自造
"""
import json
import sys

W, H = 280, 640  # 占位，下面重设为正确值
W, H = 640, 280

INK = "#2b2b2b"
SKIN = "#f6c9a8"
PANTS = "#34495e"
PANTS_DARK = "#2c3e50"
GROUND = "#e8d9c5"

# 六幕背景色（与 CSS --c1..--c6 对应，按幕序取用）
SCENE_BG = {
    1: "#fdecec",  # 红  --c1
    2: "#f1eafb",  # 紫  --c2
    3: "#e8f3fc",  # 蓝  --c3
    4: "#fdf0dd",  # 橙  --c4
    5: "#e9f8ee",  # 绿  --c5
    6: "#fceaf3",  # 粉  --c6
}

# 衣服主色板（人物衣服只从这张表取，保证全篇配色统一）
SHIRTS = ["#8e44ad", "#e74c3c", "#2980b9", "#e67e22", "#27ae60", "#e84393",
          "#34495e", "#f5b7d0"]


# ---------------------------------------------------------------- 基础工具

def _n(v):
    """数字转紧凑字符串：27.0 -> '27'，27.5 -> '27.5'"""
    if isinstance(v, float) and v.is_integer():
        return str(int(v))
    return str(v)


def _rect(x, y, w, h, fill, rx=0, extra=""):
    return '<rect fill="%s" height="%s" width="%s" x="%s" y="%s"%s/>' % (
        fill, _n(h), _n(w), _n(x), _n(y),
        (' rx="%s"' % _n(rx)) if rx else "",) + extra


def _circle(cx, cy, r, fill):
    return '<circle cx="%s" cy="%s" fill="%s" r="%s"/>' % (
        _n(cx), _n(cy), fill, _n(r))


def _path(d, fill="none"):
    return '<path d="%s" fill="%s"/>' % (d, fill)


# ---------------------------------------------------------------- 人物

def person(x, y, shirt="#8e44ad", r=26, pose="stand", pants=PANTS,
           hair=None, face=None):
    """人物。x,y 为头部圆心。

    pose:
      stand  全身站立，带两条腿（脚落在地面条上）
      bed    坐在床上，上半身（无腿），用于病床场景
      half   半身像，比 bed 高，用于近景
    hair: 可选发型路径片段（原始 SVG，默认无）
    face: 可选表情片段（原始 SVG）
    """
    if pose not in ("stand", "bed", "half"):
        raise ValueError("person pose 必须是 stand / bed / half，实际 %r" % pose)

    out = ["<g>"]
    if hair:
        out.append(hair)
    out.append(_circle(x, y, r, SKIN))

    if pose == "stand":
        sy = y + r + 6
        body_h = 90
        out.append(_path("M%s %s q%s %s %s 0 l13 %s h-%s z" % (
            _n(x - r), _n(sy), _n(r), _n(-round(r * 0.67)), _n(2 * r),
            _n(body_h), _n(2 * r + 26)), shirt))
        lw = round(r * 0.45)
        out.append(_rect(x - lw, 215, lw, 45, pants))
        out.append(_rect(x + round(r * 0.22), 215, lw, 45, pants))
    elif pose == "bed":
        sy = y + 25
        out.append(_path("M%s %s q%s -16 %s 0 l6 55 h-%s z" % (
            _n(x - r), _n(sy), _n(r), _n(2 * r), _n(2 * r + 12)), shirt))
    else:  # half
        sy = y + 26
        out.append(_path("M%s %s q%s -16 %s 0 l%s 94 h-%s z" % (
            _n(x - r), _n(sy), _n(r), _n(2 * r), _n(r * 0.5), _n(3 * r)), shirt))

    if face:
        out.append(face)
    out.append("</g>")
    return "".join(out)


# ---------------------------------------------------------------- 道具

def ground(y=215, h=None):
    """地面条。y=215 给 stand 场景，y=220 给 bed 场景。"""
    h = h if h is not None else (H - y)
    return _rect(0, y, W, h, GROUND)


def window(x, y, w=150, h=100, glass="#cfe6ff", frame="#fff"):
    return (_rect(x, y, w, h, frame, rx=8) +
            _rect(x + 15, y + 15, w - 30, h - 65, glass, rx=6))


def bed(x, y, w=330, h=100, pillow="#ffe9b0", sheet="#fff"):
    """病床：白色床体 + 枕头。人物用 pose=bed 坐进去。"""
    return (_rect(x, y, w, h, sheet, rx=10) +
            _rect(x + 20, y - 15, w * 0.33, 35, pillow, rx=8))


def table(x, y, w=120, h=12, top="#d6eaf8", leg="#2b2b2b"):
    return (_rect(x, y, w, h, top, rx=4) +
            _path("M%s %s v%s M%s %s v%s" % (
                _n(x + 12), _n(y + h), _n(215 - y - h),
                _n(x + w - 12), _n(y + h), _n(215 - y - h))))


def chair(x, y, w=60, h=55, fill="#d6eaf8"):
    """床边椅子 / 床头柜。"""
    return _rect(x, y, w, h, fill, rx=5)


def book(x, y, w=86, h=58, fill="#fff", rot=-8, spine=True):
    """摊开的书。rot 为角度（度）。"""
    s = _rect(x, y, w, h, fill, rx=4,
              extra=' transform="rotate(%s %s %s)"' % (
                  _n(rot), _n(x + w / 2), _n(y + h / 2)))
    if spine:
        s += _path("M%s %s v%s" % (_n(x + w / 2), _n(y), _n(h)))
    return s


def closed_book(x, y, w=46, h=70, fill="#f9e0a0"):
    return _rect(x, y, w, h, fill, rx=4)


def cup(x, y, w=26, h=30, fill="#fff", steam=False):
    """杯子 / 牛奶杯。steam=True 时加一缕热气。"""
    s = _rect(x, y, w, h, fill, rx=3)
    if steam:
        s += _path("M%s %s q6 -10 12 0" % (_n(x + w / 2 - 6), _n(y - 6)))
    return s


def phone(x, y, w=30, h=46, fill="#fff"):
    """手机 / 听筒。"""
    return (_rect(x, y, w, h, fill, rx=6) +
            _path("M%s %s q%s -12 %s 0" % (
                _n(x + 6), _n(y - 8), _n(w / 2 - 6), _n(w - 12))))


def door(x, y, w=110, h=190, fill="#fff", knob=True):
    s = _rect(x, y, w, h, fill, rx=6)
    if knob:
        s += _circle(x + w - 20, y + h * 0.55, 6, INK)
    return s


def sun(cx=320, cy=90, r=70, fill="#fff3c4", rays=6):
    """发光圆（顿悟 / 升华场景）。"""
    s = [_circle(cx, cy, r, fill)]
    import math
    for i in range(rays):
        a = 2 * math.pi * i / rays
        x1, y1 = cx + (r + 14) * math.cos(a), cy + (r + 14) * math.sin(a)
        x2, y2 = cx + (r + 30) * math.cos(a), cy + (r + 30) * math.sin(a)
        s.append(_path("M%s %s L%s %s" % (
            _n(round(x1)), _n(round(y1)), _n(round(x2)), _n(round(y2)))))
    return "".join(s)


def heart(cx, cy, s=1.0, fill="#ff8fa3"):
    """爱心。s 为缩放。"""
    d = ("M0 -10 q14 -22 28 0 q14 -22 28 0 q0 24 -28 40 q-28 -16 -28 -40z")
    return ('<path d="%s" fill="%s" transform="translate(%s %s) scale(%s)"/>'
            % (d, fill, _n(cx - 28 * s), _n(cy), _n(s)))


def plant(x, y, pot="#e8d9c5", leaf="#27ae60"):
    """盆栽。x,y 为盆底中心。"""
    return (_rect(x - 22, y - 30, 44, 30, pot, rx=4) +
            _path("M%s %s q-16 -26 0 -46 q16 20 0 46z" % (_n(x), _n(y - 30)), leaf))


def bag(x, y, w=52, h=44, fill="#e67e22"):
    """书包 / 袋子。"""
    return (_rect(x, y, w, h, fill, rx=6) +
            _path("M%s %s q%s -16 %s 0" % (
                _n(x + 10), _n(y), _n(w / 2 - 10), _n(w - 20))))


def paper(x, y, w=70, h=54, fill="#fff", rot=0):
    """信纸 / 卡片 / 成绩单。"""
    extra = (' transform="rotate(%s %s %s)"' % (
        _n(rot), _n(x + w / 2), _n(y + h / 2))) if rot else ""
    return _rect(x, y, w, h, fill, rx=3, extra=extra)


def cross(cx, cy, s=9):
    """加号 / 碰撞点。"""
    return _path("M%s %s l0 %s m-%s -%s l%s 0" % (
        _n(cx), _n(cy - s), _n(2 * s), _n(s), _n(s), _n(2 * s)))


def arrow(d, dash=False):
    """任意连线 / 虚线箭头。d 为 path 指令。"""
    extra = ' stroke-dasharray="8 8"' if dash else ""
    return '<path d="%s" fill="none"%s/>' % (d, extra)


def raw(svg):
    """逃生舱：直接插入原始 SVG 片段。"""
    return svg


# ---------------------------------------------------------------- 渲染

ITEM_FUNCS = {
    "ground": ground, "person": person, "window": window, "bed": bed,
    "table": table, "chair": chair, "book": book, "closed_book": closed_book,
    "cup": cup, "phone": phone, "door": door, "sun": sun, "heart": heart,
    "plant": plant, "bag": bag, "paper": paper, "cross": cross,
    "arrow": arrow, "raw": raw,
}

# 允许的键（防拼写错误静默丢件）
ALLOWED_KEYS = {
    "ground": {"y", "h"},
    "person": {"x", "y", "shirt", "r", "pose", "pants", "hair", "face"},
    "window": {"x", "y", "w", "h", "glass", "frame"},
    "bed": {"x", "y", "w", "h", "pillow", "sheet"},
    "table": {"x", "y", "w", "h", "top", "leg"},
    "chair": {"x", "y", "w", "h", "fill"},
    "book": {"x", "y", "w", "h", "fill", "rot", "spine"},
    "closed_book": {"x", "y", "w", "h", "fill"},
    "cup": {"x", "y", "w", "h", "fill", "steam"},
    "phone": {"x", "y", "w", "h", "fill"},
    "door": {"x", "y", "w", "h", "fill", "knob"},
    "sun": {"cx", "cy", "r", "fill", "rays"},
    "heart": {"cx", "cy", "s", "fill"},
    "plant": {"x", "y", "pot", "leaf"},
    "bag": {"x", "y", "w", "h", "fill"},
    "paper": {"x", "y", "w", "h", "fill", "rot"},
    "cross": {"cx", "cy", "s"},
    "arrow": {"d", "dash"},
    "raw": {"svg"},
}


def validate_scene(sc, where=""):
    """校验场景描述，返回问题列表（空列表＝通过）。"""
    errs = []
    pre = where or "scene"
    if not isinstance(sc, dict):
        return ["%s 不是对象" % pre]
    items = sc.get("items")
    if not isinstance(items, list) or not items:
        return ["%s 缺 items（至少 1 个部件）" % pre]

    bg = sc.get("bg")
    if bg is not None and bg not in SCENE_BG.values():
        errs.append("%s 背景色 %s 不在 SCENE_BG 里（应按幕取色）" % (pre, bg))

    if sc.get("act") is not None:
        a = sc["act"]
        if a not in SCENE_BG:
            errs.append("%s act=%r 应为 1–6" % (pre, a))
        elif bg and SCENE_BG[a] != bg:
            errs.append("%s act=%s 的标准背景是 %s，却写了 %s"
                        % (pre, a, SCENE_BG[a], bg))

    has_ground = False
    for i, it in enumerate(items):
        tag = "%s.items[%d]" % (pre, i)
        if not isinstance(it, dict):
            errs.append("%s 不是对象" % tag)
            continue
        t = it.get("t")
        if t not in ITEM_FUNCS:
            errs.append("%s 部件类型 %r 未知（可用：%s）"
                        % (tag, t, " / ".join(sorted(ITEM_FUNCS))))
            continue
        extra = set(it) - {"t"} - ALLOWED_KEYS[t]
        if extra:
            errs.append("%s (%s) 有未知参数：%s"
                        % (tag, t, ", ".join(sorted(extra))))
        if t == "ground":
            has_ground = True
        if t == "person":
            p = it.get("pose", "stand")
            if p not in ("stand", "bed", "half"):
                errs.append("%s person pose=%r 非法" % (tag, p))
            sh = it.get("shirt", "#8e44ad")
            if sh not in SHIRTS:
                errs.append("%s 衣服色 %s 不在 SHIRTS 色板里" % (tag, sh))
        if t == "arrow" and not it.get("d"):
            errs.append("%s arrow 缺 d" % tag)
        if t == "raw" and not it.get("svg"):
            errs.append("%s raw 缺 svg" % tag)
    if not has_ground:
        errs.append("%s 没有 ground（地面条），人物会悬空" % pre)
    return errs


def render_scene(sc):
    """渲染一份场景描述为 <svg>…</svg> 字符串。"""
    errs = validate_scene(sc)
    if errs:
        raise ValueError("场景描述不合规：\n  " + "\n  ".join(errs))

    bg = sc.get("bg") or SCENE_BG.get(sc.get("act", 1), "#fdecec")
    body = [_rect(0, 0, W, H, bg)]
    for it in sc["items"]:
        t = it["t"]
        kw = {k: v for k, v in it.items() if k != "t"}
        body.append(ITEM_FUNCS[t](**kw))

    return ('<svg stroke="%s" stroke-linecap="round" stroke-linejoin="round" '
            'stroke-width="4" viewBox="0 0 %d %d" '
            'xmlns="http://www.w3.org/2000/svg">%s</svg>'
            % (INK, W, H, "".join(body)))


# ---------------------------------------------------------------- 命令行

def main():
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("src", help="场景描述 JSON，{场景名: 场景描述} 或 [场景描述…]")
    ap.add_argument("-o", "--out", help="输出 SVG 片段文件（缺省打到 stdout）")
    ap.add_argument("--check", action="store_true", help="只校验不出图")
    a = ap.parse_args()

    with open(a.src, encoding="utf-8") as f:
        data = json.load(f)

    if isinstance(data, list):
        scenes = data
        names = ["scene%d" % i for i in range(len(scenes))]
    else:
        # 以 _ 开头的键是注释说明，不当场景
        names = [k for k in data if not k.startswith("_")]
        scenes = [data[k] for k in names]

    allerrs = []
    for nm, sc in zip(names, scenes):
        allerrs += validate_scene(sc, nm)
    if allerrs:
        sys.exit("场景描述不合规：\n  " + "\n  ".join(allerrs))
    print("校验通过：%d 个场景" % len(scenes))
    if a.check:
        return

    chunks = []
    for nm, sc in zip(names, scenes):
        chunks.append("<!-- %s -->\n%s" % (nm, render_scene(sc)))
    text = "\n".join(chunks)
    if a.out:
        with open(a.out, "w", encoding="utf-8") as f:
            f.write(text)
        print("写入", a.out)
    else:
        print(text)


if __name__ == "__main__":
    main()
