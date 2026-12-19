# 双画风词图卡（S35-01 × FE-060）

> 用户说「用 S35-01 和 FE-060 两种风格给 X、Y 生图」时看这一份。
> 一个词 = **两张图**（同一场景、同一套动作，只换画法）＋ **一条**例句 ＋ 一页对照 HTML。
> 单画风（只出一种风格）仍走 `SKILL.md` 的十步流水线，本文件不适用。

## 一、先认清这是两种**画风**，不是两套"画面纪律"

| 代号 | 是什么 | 视觉特征 |
|---|---|---|
| **S35-01** | 3D 黏土插画 | 哑光橡皮泥质感、圆润厚实、暖奶油＋珊瑚配色、柔和全局光、浅景深 |
| **FE-060** | 小林漫画（Kobayashi）墨线 | 手感米色纸（带纤维纹）、黑毛笔浓淡断笔＋飞白、**实黑头发与深色衣裤**、少量红黄绿平涂、人物占画面主体 |

**踩过的坑（2026-11-27）**：把 S35-01 当成"场景纪律"去套 FE-060，只交了一种画风，被当场退回。
S35-01 与 FE-060 是并列的两种画法；双画风 = 每词两张，**同一个场景画两遍**，不是两种场景。

## 二、页面口径：只留四样

用户定稿（2026-11-27）：词卡上**不配短语、不写画面来源/说明、不留页脚方法论**。

页面只剩：

```
双图（左黏土 / 右墨线，标签浮在图上） → 词头·音标·词性 → 释义 → 派生 → 例句（英＋中）
```

建页用 `scripts/build_duo.py`（默认就是极简口径，不加 `--foot` 就没有页脚）：

```bash
python3 scripts/build_duo.py --data data/words_duo.json --img-root . --out 双画风词图卡.html
```

没有双图素材时，可先把 `assets/examples/` 的两张图各填一格跑一遍，只为验版式；正式做再换真图。

## 三、出图顺序（四张图按风格分批，别按词分批）

1. **先一口气出完全部 S35-01 两张** —— 黏土风格对人物外形最敏感，连着出容易保持同一个小孩。
2. **再审图、再修**（见第五节人物质量）。
3. **再出 FE-060 两张**，SCENE 段从上一批的 prompt **原样搬过来**，只换风格段。
4. **补色**（FE-060 必做，见第四节）。
5. 统一图幅（`fit_square.py`）→ `build_duo.py` 建页。

## 四、FE-060 模板（手绘水墨版 · 含保色）

> **两次返工换来的定性（2026-11-27，最重要的一条）**：
> 用户要的是**手绘水墨漫画**，不是**描边清稿**。
> 第一版 prompt（"paper ground + brush pen + strongly varying thickness + broken strokes + black line art dominant + 少量平涂"）出来的图他认可，称之为"原生风格"；
> 后来为了压黑块和灰墨，我加了 `NO solid black areas / NO black silhouettes / NO grey wash / NO hatching`，还写了 `thin outline strokes`、`WHITE apron`、`plenty of white margin` —— 结果变成一张**均匀细线＋平涂的填色书稿**：纸太白、线太匀、人太小、没有浓淡飞白，被他判为"完全是两个风格，明显不如之前"。
> **结论：黑要留（头发、深色衣裤），纸要有纹理，线要有浓淡与飞白，人物要占画面主体。**
> 要压的只有两类东西：①文字/数字/招牌；②整片灰墨涂抹与糊成一团的脏块。

### 4.1 首图 prompt

```
Hand-drawn brush-ink cartoon on cream textured paper, in the manner of a warm old
newspaper comic strip: confident black brush-pen strokes of STRONGLY varying thickness,
some strokes dry and broken at the edges, some lines drawn twice and slightly
overshooting, sketchy lively hand quality; solid black ink in the hair and in the dark
trousers; a few pale flat colour washes only (soft warm yellow on one prop, soft red on
the cheeks, pale sage green on leaves or one garment); the paper keeps a fine fibre
grain and a warm cream tone, everything not drawn stays bare paper.

SCENE: {画面清单五格 → 写成物理状态，人物要有具体姿势：坐着俯身 / 站着前倾}

BACKGROUND: {一两样极简道具：门框、矮架、一盆绿植}，不要大面积空白墙。

CAMERA: eye level, {人物和关键道具} filling most of the frame, close enough that
his face is large and clearly readable.

Lighting: flat even daylight, warm cream paper; no cast shadows, no grey shading,
no cross-hatching, no gradient, no dark vignette.

Keep the paper clean and bright: no grey smudge, no muddy patches, no ink flooding the
background. A person must never be filled in as a solid black silhouette; only hair and
dark clothing may be solid black.

Every surface is completely blank: the props have NO face, NO number, NO engraving;
clothes are plain, NO print, NO logo; the wall is empty, no posters, no notice board.
No text, no letters, no numbers, no digits, no writing, no watermark, no logo, no signage, no posters.
```

要点（每一条都对应一次返工）：

- **纸要有纹理、要暖**：`cream textured paper` ＋ `fine fibre grain` ＋ `warm cream tone`。写 `PURE WHITE blank paper` 会得到一张干净到像矢量的底，和黏土图并排立刻露馅。
- **线要有浓淡**：`STRONGLY varying thickness`、`dry and broken at the edges`、`drawn twice and slightly overshooting`。这三句是"手绘感"的全部来源。
- **黑要留**：`solid black ink in the hair and in the dark trousers`，同时只禁"人整个涂黑"（`never filled in as a solid black silhouette`）。把黑全禁掉，画面就没了分量。
- **人要大**：`filling most of the frame` ＋ `his face is large and clearly readable`。写 `plenty of white margin all around` 会把人物缩成小图，与左侧满幅黏土图不配。
- **色写正向**：`only three small flat colour washes (warm yellow / soft red / pale sage green)`。缺色是失格，不是风格选择。
- **眼**：这一套里"笑眼＝两道弧"是可以的（原生版就是笑眼），只要**五官清楚、表情明确**；真正要禁的是侧脸只露一只眼、脸画歪、眼睛糊成一团。

### 4.2 缺色时补色：拿现成线稿走 image-to-image（**不要重出图**）

新版模板已把颜色写进正向段，通常一次就有色；**只有确实缺色时才走这一步**。重出图必然变形、丢人物，正确做法是锁图只上色：

```
Keep this exact ink line drawing unchanged: same lines, same pose, same composition,
do not redraw anything, do not add or remove objects. Only ADD flat marker-style colour patches
inside the existing closed outlines, in the Kobayashi manga manner:
1) {部位 A} — flat sage green;
2) {部位 B} — flat muted blue-green;
3) keep the {现有色块} exactly as they are.
Everything else stays pure white paper with black lines. No gradients, no shading, no hatching,
no colour bleeding outside the outlines, no new objects, no text, no letters, no numbers, no watermark.
```

调用时务必带 `image1: 现有 png` ＋ `input_fidelity: "high"`。连做两轮（先补绿蓝、再补黄）也不掉线稿。

**一套图的配色分配**（保持"少量"）：

| 色 | 落在哪 |
|---|---|
| 红 | 双颊（唯一必须保留的） |
| 黄 | 一件小道具：钥匙／硬币／球／杯子 |
| 绿 | 叶子、短裤、围裙（任选一到两处） |

## 五、人物质量硬线（用户 2026-11-27 明令）

「人物画不能丑、模糊不清」。审图时逐条过，任一条不过就重画：

1. **脸**：正脸或四分之三侧脸，**双眼都必须画出来**（只出现一只眼 = 侧脸废稿）。
2. **表情**：露齿笑或明确情绪，配红脸颊；不要眯眼、不要糊嘴。
3. **比例**：头大身小可以，但手掌不许比脸大、不许出现六指/并指。
4. **禁止**：黑色实心剪影、整块黑衣服、大片灰墨、线条结块、涂抹脏区。
5. **配角**：门内的人、旁观的妹妹也要"线条勾＋白衣服"，不能给个黑剪影了事。

## 六、统一图幅（两图并排不齐最扎眼）

```bash
# 1) 黏土图：裁右下角 AI 水印（1024×942）
python3 scripts/letter.py --crop-only access raw/S35.png img/access_S35.png

# 2a) 墨线图留白大（旧版画心只占七成）→ 裁到画心再补白成方
python3 scripts/fit_square.py raw/FE060.png --out img/access_FE060.png --pad 0.03
# 2b) 手绘图已满幅（画心贴边）→ 不要 --pad，否则四周多出一圈白边；直接居中裁方
#     python3 - <<'EOF'
import os, sys
sys.path.insert(0, os.path.expanduser('~/.workbuddy/skills/SunSanwu-wordpicture/scripts'))
import vocabdata as vd            # 词库 vocab.db：set_3100() / notes() / dict_words()
vocab = vd.set_3100()             # 3100 内的小写词集合（已去星号）
for w in ['jar', 'ramp', 'wheelchair', 'pile', 'coin', 'key', 'library']:
    print(w, w in vocab)
EOF
```

2026-11-27 实测：`jar`／`ramp`／`wheelchair` **不在** 3100；`pile`／`coin`／`key`／`library` 在。
于是 accumulate 弃玻璃罐、改"硬币直接堆桌面成小山"；access 弃轮椅坡道、改"钥匙开图书馆侧门"。

> 场景硬需要而词表没有的道具（本书用的 `jar`），一律换掉，不要"保留 + 告警"。

## 九、坑表（都是真踩过的）

| 症状 | 原因 | 解法 |
|---|---|---|
| 只交了一种画风 | 把 S35-01 当"场景纪律"叠到 FE-060 上 | 每词两张，同一 SCENE 换风格段 |
| 墨线图纯黑白，没有色块 | 为压黑块把颜色也删了 | 色块写进正向 prompt；已出图则用 i2i 只上色 |
| **墨线图变成"描边清稿"**：纸太白、线太匀、人太小、没有飞白 | prompt 里写了 `PURE WHITE paper`／`thin outline strokes`／`NO solid black`／`plenty of white margin` | 换回第四节手感纸版：`cream textured paper`＋`fine fibre grain`＋`STRONGLY varying thickness`＋`dry broken edges`＋`solid black hair and dark trousers`＋`filling most of the frame` |
| 墨线与黏土并排像两个产品、不成套 | 墨线被洗成矢量清稿，质感轴上离黏土太远 | 墨线要有纸纹、浓淡、实黑块，密度才追得上黏土；两张都给"人＋道具占满画面" |
| 墨线图人物丑 / 只一只眼 | 只写负向词 | 正向锚 `big round head, BOTH eyes visible, three-quarter face, wide open smile` |
| 门内人物是一团黑剪影 | 默认画成深色衣服 | `drawn ENTIRELY with thin outline strokes, WHITE blouse and WHITE apron, never filled black` |
| 硬币堆 / 树叶糊成黑块 | 密集小物件被涂实 | `each coin drawn SEPARATELY as a thin clean circle outline, never a solid black patch` |
| 画面中部有浅灰字 | 模型水印不在底部 | `fit_square.py --blank X0,Y0,X1,Y1` 定点抹白 |
| 两图并排一大一小 | 墨线留白多、画心只占七成 | `fit_square.py --pad 0.03` 裁到画心补方 |
| 两图底色不一（一暖一冷） | 不同批次的纸白不同 | `fit_square.py --white R,G,B` 做白点归一 |
| 两列不等宽 / 图被拉扁 | `1fr 1fr` + `height:auto` | 见第七节栅格铁律 |
| 例句超纲（ramp / jar） | 先想画面再查词表 | 见第八节，先查道具词再定场景 |
| 页面上出现短语标签、画面说明、方法论页脚 | 用了 `build_page.py` 且没给 `--foot` | 双画风一律用 `build_duo.py`（默认极简）；单画风想删页脚就显式 `--foot ''` 前先写 `--no-foot` |
