# 六幕场景 SVG · 第 ④ 节插画怎么出

> **不要手写 SVG。** 手写必然风格跑偏、比例失调、漏地面。
> 写一份**场景描述 JSON**，交给 `scripts/scene.py` 渲染，出来的图与范式页面同一套笔触。

## 一句话流程

```bash
# 1 写 scenes.json（六个场景，一个 act 一个）
# 2 校验 + 出图
python scripts/scene.py scenes.json --check
python scripts/scene.py scenes.json -o /tmp/scenes.svg
# 3 把 SVG 片段贴进第 ④ 节每幕的 <div class="scene"> 里
```

Python 里直接调：

```python
from scene import render_scene, validate_scene
errs = validate_scene(sc, "act1")   # 空列表 = 通过
svg  = render_scene(sc)
```

## 画布与笔触（不可改）

| 项 | 值 |
|---|---|
| 画布 | `viewBox="0 0 640 280"` |
| 描边 | `#2b2b2b`，`stroke-width="4"`，圆头圆角（由 `<svg>` 根属性统一给） |
| 肤色 | `#f6c9a8` |
| 裤子 | `#34495e`（深色 `#2c3e50`） |
| 地面 | `#e8d9c5`，stand 场景 `y=215`，bed 场景 `y=220` |

**部件内部一律不写 stroke 属性**，只写 `fill`；开放路径写 `fill="none"`。

## 背景色按幕取（不许自造）

| 幕 | 背景 | 对应 CSS |
|---|---|---|
| ① | `#fdecec` | `--c1` 红 |
| ② | `#f1eafb` | `--c2` 紫 |
| ③ | `#e8f3fc` | `--c3` 蓝 |
| ④ | `#fdf0dd` | `--c4` 橙 |
| ⑤ | `#e9f8ee` | `--c5` 绿 |
| ⑥ | `#fceaf3` | `--c6` 粉 |

写 `"act": 3` 就自动取 `#e8f3fc`；同时写了 `bg` 而与 act 不符，`validate_scene` 会报错。

## 人物

```json
{"t": "person", "x": 300, "y": 95, "r": 27, "shirt": "#8e44ad", "pose": "stand"}
```

- `x` `y` 是**头部圆心**，不是脚底。
- `pose` 三选一：

| pose | 用途 | 说明 |
|---|---|---|
| `stand` | 全身站立 | 带两条腿，脚落在 `y=215` 地面条上 |
| `bed` | 坐在床上 | 只有上半身，无腿，配合 `bed` 部件 |
| `half` | 半身像 | 比 bed 高，用于近景 / 多人同框 |

- `shirt` **只能从色板取**：`#8e44ad` `#e74c3c` `#2980b9` `#e67e22` `#27ae60` `#e84393` `#34495e` `#f5b7d0`
  （写别的色会被校验拦下）
- `r` 头半径：主角 26–29，配角 22–24，小孩 20–22。
- `hair` / `face`：可选，插**原始 SVG 片段**（发型、表情）。

**人物摆位经验**：两人对话时 x 间距 120–160；三人同框 x 取 230 / 320 / 410。
头心 y 一般 88–100。

## 道具部件

| `t` | 关键参数 | 画什么 |
|---|---|---|
| `ground` | `y`(215/220) | 地面条，**每个场景必带** |
| `window` | `x y w h glass` | 窗户 |
| `bed` | `x y w h pillow` | 病床（白床体＋枕头），配合 `pose:"bed"` |
| `table` | `x y w h top` | 桌子 / 床头柜面 |
| `chair` | `x y w h fill` | 椅子 / 床头柜 |
| `book` | `x y w h rot` | 摊开的书（默认斜 8°） |
| `closed_book` | `x y w h fill` | 合着的书 |
| `cup` | `x y w h steam` | 杯子，`steam:true` 加热气 |
| `phone` | `x y w h` | 手机 / 听筒 |
| `door` | `x y w h knob` | 门 |
| `sun` | `cx cy r rays` | 发光圆（顿悟 / 升华场景） |
| `heart` | `cx cy s` | 爱心 |
| `plant` | `x y` | 盆栽 |
| `bag` | `x y w h fill` | 书包 / 袋子 |
| `paper` | `x y w h rot` | 信纸 / 卡片 / 成绩单 |
| `cross` | `cx cy s` | 加号 / 碰撞点 |
| `arrow` | `d dash` | 任意连线，`dash:true` 变虚线 |
| `raw` | `svg` | **逃生舱**：直接插原始 SVG |

**`raw` 只在部件库确实画不出来时用**，并且片段里不许带 `stroke` 属性（根属性已给）。
用了 `raw` 要在该幕的 `note` 里说明画的是什么。

## 一个完整例子（第 ① 幕 · 前文回扣）

```json
{
  "act": 1,
  "items": [
    {"t": "ground", "y": 215},
    {"t": "window", "x": 40, "y": 40, "w": 150, "h": 100},
    {"t": "person", "x": 300, "y": 95, "r": 27, "shirt": "#8e44ad", "pose": "stand"},
    {"t": "person", "x": 445, "y": 88, "r": 29, "shirt": "#e74c3c", "pose": "stand"},
    {"t": "phone", "x": 474, "y": 70, "w": 30, "h": 46},
    {"t": "arrow", "d": "M360 132 q40 -18 75 8", "dash": true}
  ]
}
```

## 六幕各画什么（构图建议）

| 幕 | 构图 | 常见部件 |
|---|---|---|
| ① 前文回扣 | 两人对立，冲突张力 | 两人 stand + 虚线箭头 + 手机/信 |
| ② 第一个动作 | 一人照顾一人 | bed + person(bed) + person(stand) + cup/book |
| ③ 象征物象 | 特写那个物象 | book / closed_book / cup 居中 + 两人 |
| ④ 过渡收束 | 外部视角 | door + 三人 / 护士 + bed |
| ⑤ 暗线出场 | 重逢 / 见证 | 两人 + heart 或 虚线 |
| ⑥ 升华 | 顿悟 | sun + 三人半身 / 远景 |

## 对话气泡（HTML，不是 SVG）

气泡是 HTML 元素，叠在 SVG 之上，位置四选一：

```html
<div class="bubble tr"><span class="who">Benjamin</span>“Dad, let me take care of Grandma.”</div>
```

| class | 位置 |
|---|---|
| `tl` | 左上 |
| `tr` | 右上 |
| `bl` | 左下 |
| `br` | 右下 |

- `who` 写说话人；旁白写 `Narration`。
- 气泡文字用**原文或范文原句**，加引号，不改写。
- **气泡不要压住人物头部**：人物在左就用 `tr`，在右就用 `tl`。

## 校验会拦下什么

`validate_scene` 报错即返工：

- `items` 缺失或为空
- 部件类型 `t` 不认识
- 部件带了未知参数（防拼写错静默丢件）
- 背景色不在六幕色表里，或与 `act` 不符
- `person` 的 `pose` 非法、衣服色不在色板
- `arrow` 缺 `d`、`raw` 缺 `svg`
- **没有 `ground`**（人物会悬空）

## 红线

1. **不许手写整张 SVG**，一律走部件库。
2. **不许自造背景色 / 衣服色**。
3. **每个场景必须有 ground**。
4. **人物不出画布**（x 在 60–580 之间）。
5. **每幕只画一个叙事瞬间**，不要把两件事塞进一张图。
