# 出图 prompt 全集（SunSanwu-wordpicture · 视觉风格 S35-01 / FE-060）

> 本文件是技能 `SunSanwu-wordpicture` 的出图部分。两种画风：**S35-01（3D 黏土，默认）** 与 **FE-060（小林墨线）**，见第一节与一之二节；一词语两图的工序见 `references/dualstyle.md`。
> 取词、造句、建页分别见 `references/sources.md`、`references/sentence.md`、`SKILL.md`。
>
> 超纲词（3100 之外）用同一套 A 模板，只是 SCENE 取**高阶英汉词典的第一个具体义项**，其余义项留在页面上、不进图。
>
> **SCENE 段不许凭空想**：先 `python3 scripts/lookup_word.py 词 --note` 读整词解说，把里面的招牌例子改写成学生身边的同构场景（`abandon your cabin` → 丢旧泰迪熊），再填进 SCENE。改写法与判据见 `references/sources.md` 第三节。

## 〇、先记住这一条

**画面里不许出现单词。** 不是"少出现"，是零出现：没有字母、没有数字、没有招牌、没有标签、没有板书，连这个词本身也不许模型写。

- 词义由人物 + 动作 + 道具 + 旁观者承担
- 单词属于**排版层**，只存在于网页 / Word 的词条卡里
- 需要"图上顶一个大单词"的成品，是用户**明确要求**之后，用 `scripts/letter.py` 后期叠加的，不是模型画的

所以下面的模板分两套：**A 无字版（默认）**、**B 顶字版（用户要求时）**。

---

## 一、A 模板 —— 无字版（默认，直接复制改花括号）

```
Soft 3D clay illustration, cute stylized 3D cartoon character, matte handmade
plasticine texture with subtle fine grain, rounded chunky proportions, warm cream
and coral palette, soft global illumination, gentle ambient occlusion,
shallow depth of field, square composition.

SCENE: {地点}。{人物外形一句话}。{正在发生的动作，写成物理状态}。{关键道具的状态}。

BACKGROUND: {背景物 A} + {背景物 B}，and {一个模糊的旁观者及其反应}。

CAMERA: {eye level / slightly low angle / slightly high angle}, 35mm look,
subject filling the middle of the frame.

Lighting: soft diffused daylight from the left, soft contact shadow on the floor,
no harsh shadows.

Every surface is completely blank: no label, no print, no pattern, no stripe,
no lettering on clothes, bags, bins, boards, books or walls.
No text, no letters, no numbers, no writing, no watermark, no logo, no signage,
no posters, no notice board.
```

要点：
- **不写顶部留白**。无字版硬留 26% 空墙，人物会被压到下半部，画面空得像没画完。
- 外形一句话必须写死（发型 / 上衣 / 裤子 / 背包），否则一套图的角色不是同一个人。
- 最后两段是"防长字"专用，不要省。`no text...` 那段模型容易忽略，前面那句"every surface is completely blank"更容易生效。

---

## 一之二、FE-060 模板 —— 手绘水墨版（第二画风）

用户点名 `FE-060`（或"小林漫画""墨线""handraw"）时用这一套。**它与 S35-01 并列，不是"给黏土图加黑边"**；两种风格成套出现时看 `references/dualstyle.md`。

> **定性（2026-11-27 两轮返工）**：用户要的是**手绘水墨漫画**，不是**描边清稿**。
> 我一度为了压黑块/灰墨写了 `PURE WHITE paper`＋`thin outline strokes`＋`NO solid black`＋`plenty of white margin`，结果成了"均匀细线＋平涂"的填色书稿：纸太白、线太匀、人太小、没有飞白，被判"完全是两个风格，明显不如之前"。
> **要留**：黑（头发、深色衣裤）、纸纹、浓淡飞白、人物占满画面。**要压**：文字数字招牌、整片灰墨涂抹。

```
Hand-drawn brush-ink cartoon on cream textured paper, in the manner of a warm old
newspaper comic strip: confident black brush-pen strokes of STRONGLY varying thickness,
some strokes dry and broken at the edges, some lines drawn twice and slightly
overshooting, sketchy lively hand quality; solid black ink in the hair and in the dark
trousers; a few pale flat colour washes only (soft warm yellow on one prop, soft red on
the cheeks, pale sage green on leaves or one garment); the paper keeps a fine fibre
grain and a warm cream tone, everything not drawn stays bare paper.

SCENE: {画面清单五格 → 写成物理状态；人物要有具体姿势，坐着俯身 / 站着前倾}

BACKGROUND: {一两样极简道具：门框、矮架、一盆绿植}

CAMERA: eye level, {人物与关键道具} filling most of the frame, close enough that his face
is large and clearly readable.

Lighting: flat even daylight, warm cream paper; no cast shadows, no grey shading,
no cross-hatching, no gradient, no dark vignette.

Keep the paper clean and bright: no grey smudge, no muddy patches, no ink flooding the
background. A person must never be filled in as a solid black silhouette; only hair and
dark clothing may be solid black.

Every surface is completely blank: props have NO number, NO engraving; clothes are plain,
NO print, NO logo; the wall is empty, no posters, no notice board.
No text, no letters, no numbers, no digits, no writing, no watermark, no logo, no signage, no posters.
```

五条不能省（每条对应一次返工）：
- **纸纹要写**：`cream textured paper` ＋ `fine fibre grain` ＋ `warm cream tone`。写 `PURE WHITE blank paper` 会得到矢量感的干净底。
- **浓淡要写**：`STRONGLY varying thickness` ＋ `dry and broken at the edges` ＋ `drawn twice and slightly overshooting` —— 手绘感全靠这三句。
- **黑要留**：`solid black ink in the hair and in the dark trousers`，只禁"人整个涂黑"（`never filled in as a solid black silhouette`）。
- **人要占画面**：`filling most of the frame` ＋ `his face is large and clearly readable`。写 `plenty of white margin` 会把人物缩成小图，跟满幅黏土图配不上。
- **色写正向**：`only three small flat colour washes (warm yellow / soft red / pale sage green)`。缺色是失格，不是风格选择。

见 `dualstyle.md` 第四节同款模板与"补色"（4.2）。

## 一之三、保色：image-to-image 只加平涂（墨线图补色的唯一稳路）

已经出好的线稿缺色，**不要重出图**（重出必变形）。锁原图，只填色：

```
Keep this exact ink line drawing unchanged: same lines, same pose, same composition,
do not redraw anything, do not add or remove objects. Only ADD flat marker-style colour patches
inside the existing closed outlines, in the Kobayashi manga manner:
1) {部位 A} — flat sage green;
2) {部位 B} — flat muted blue-green;
3) keep the {现有色块，如黄色钥匙/红脸颊} exactly as they are.
Everything else stays pure white paper with black lines. No gradients, no shading, no hatching,
no colour bleeding outside the outlines, no new objects, no text, no letters, no numbers, no watermark.
```

调用参数：`image1: 现有 png` ＋ `input_fidelity: "high"`。可以连做两轮（先绿蓝、后黄），线稿不会掉。
配色分配（保持"少量"）：红＝双颊；黄＝一件小道具（钥匙／硬币／球）；绿＝叶子、短裤、围裙中的一两处。

---

## 二、B 模板 —— 顶字版（仅用户明确要求）

在 A 模板的 `SCENE` 之前插入这段，其余相同：

```
FRAMING: the entire top 26 percent of the frame is plain empty flat warm cream
wall, completely empty, reserved for a title. The character's hair starts at 30
percent from the top. No ceiling, no lamp, no window top, no door frame, no head,
no hair, no shoulder, no plant leaves may enter the top quarter.
```

然后：

```bash
python3 scripts/letter.py abandon 原图.png out/abandon.png    # Avenir Next Heavy 158px #17264d
python3 scripts/check.py out/abandon.png --word
```

**单词千万不要写进 prompt。** 写 `the word "abandon" appears at the top`，得到的是拼错、字距难看、还带阴影的假字。

---

## 三、三条场景变体

### A. 走廊 · 适合「丢弃 / 遗忘 / 迟到 / 遇见」
> a bright school hallway. sage-green lockers along the wall, a small arched
> window with soft daylight, and two blurred classmates walking far behind,
> out of focus, not looking at him. The lockers have no numbers and no name tags.

### B. 礼堂舞台 · 适合「才能 / 紧张 / 骄傲 / 表演」
> a school talent-show stage. a deep coral-red pleated curtain behind him,
> a black microphone on a stand at his right, warm stage lights, and in the
> soft-focus background three classmates sitting in the front row, clapping.
> The curtain is plain, no banner, no lettering.

### C. 教室 / 家门口 · 适合「专注 / 犹豫 / 等待 / 归来」
> a classroom with cream walls and a cork board, afternoon light coming in
> from a tall window, one blurred classmate packing a bag in the background.
> The cork board is empty, no papers pinned on it.

---

## 四、动作句式库（动词词直接用）

**丢弃 / 放弃** —— 手已空、有间隙、物体在落
> His hand is ALREADY EMPTY and pulled back, palm facing down, fingers spread
> wide. A clear gap of one hand-width of empty air between his palm and the
> object. He does NOT touch it. Three short curved motion lines flick from his
> open fingers. The object is mid-fall, tilted 30 degrees, half inside the bin's
> mouth, clearly not resting on the rim.

**够到 / 完成** —— 指尖接触、身体伸展到极限
> He is standing on the very tips of his toes, one arm stretched to its full
> length, fingertips just closing on the top shelf edge, the whole body tilted
> slightly off balance.

**举高 / 展示** —— 双臂过头、物体在最高点分离
> Both arms raised HIGH above his head, hands open, three balls floating in a
> clean arc between the hands, each ball separate in the air with its own soft
> shadow.

**等待 / 犹豫** —— 停在门槛、脚尖朝向与身体相反
> He has stopped with one foot on the threshold and one still behind, shoulders
> turned back toward the room while his face looks out into the corridor.

---

## 五、失败修正句库

| 症状 | 加这句 |
|---|---|
| 衣服 / 桶 / 黑板长出字母或假 logo | `plain solid colour, NO print, NO letter, NO logo. Every surface completely blank.` |
| 墙上冒出海报、通知、门牌 | `the wall is empty: no posters, no notice board, no signs, no name tags` |
| 模型把单词写进画面 | 整段负向词加重：`no text of any kind, no lettering on any object, no captions, no titles` |
| 手搭在物体上，像"轻轻放" | `his hand is ALREADY EMPTY and pulled back, a clear gap of one hand-width, he does NOT touch it` |
| 物体坐在桶沿 / 台阶上，不像在落 | `it is mid-fall, tilted 30 degrees, half inside the mouth, NOT resting on the rim` |
| 场景太满，找不到主体 | 删背景，只留两样：`BACKGROUND, shallow focus and simple: {A}, one blurred classmate far behind. Nothing else.` |
| 人物像吉祥物圆球 | `3D cartoon CHILD with curly hair, shirt, jeans, five-finger hands, visible ears and eyebrows` |
| 表情统一微笑，情绪不对 | 写死眉眼嘴三处：`eyebrows slightly raised, eyes half closed, small closed mouth` |
| 画面偏灰、不像黏土 | `matte plasticine, visible fingerprint dents and fine grain, NOT glossy, NOT resin` |
| 顶带与场景之间一条硬线（仅顶字版） | 后期处理，不要写进 prompt：`letter.py` 的 22px 过渡 |
| 无字版画面空得像没画完 | 删掉整段 FRAMING 留白，让人物占满画面 |
| 顶字版词太长压不下 | `letter.py --fs 130`，或换短语作词条 |

**墨线（FE-060）专用修正**

| 症状 | 加这句 |
|---|---|
| 整张纯黑白，没有色块 | `only three small flat colour washes: warm yellow on one prop, soft red on the cheeks, pale sage green on leaves`（已出图则走一之三 i2i 补色） |
| **变成"描边清稿"**：纸太白、线太匀、人太小 | 反向改：`cream textured paper, fine fibre grain` ＋ `STRONGLY varying thickness, dry broken edges, lines drawn twice` ＋ `solid black ink in the hair and dark trousers` ＋ `filling most of the frame`；删掉 `PURE WHITE / thin outline / plenty of white margin` |
| 背景被涂大片灰墨、脏块 | `no grey smudge, no muddy patches, no ink flooding the background`（注意：纸纹颗粒不算脏，别为了干净把纸洗成纯白） |
| 门内的人 / 配角是一团黑剪影 | `a person must never be filled in as a solid black silhouette; only hair and dark clothing may be solid black` |
| 人物侧脸、只画一只眼、脸画歪 | `big round head, face turned toward the viewer, clear friendly features, wide happy smile`（笑眼两道弧可以，糊成一条线不行） |
| 硬币堆 / 树叶 / 密集小物糊成黑块 | `each coin drawn SEPARATELY as a thin clean circle outline, coins stacked loosely, never a solid black patch` |
| 人物缩成小图、四周大白 | 删 `plenty of white margin all around`，改 `{人物与道具} filling most of the frame, close enough that his face is large and clearly readable` |
| 纸发黄发旧（米色过头） | 后期处理，别写进 prompt：`fit_square.py --paper R,G,B --paper-target 247,242,232`，按实测底色温和提亮，保留纸纹 |


---

## 六、负向词（整段附在末尾）

```
no text, no letters, no numbers, no writing, no watermark, no logo, no signage,
no posters, no notice board, no captions, no titles, no brand mark,
no glossy plastic, no shiny resin, no plastic 3D render look,
no dark background, no busy scene, no extra limbs, no distorted hands
```

---

## 七、参数

| 项 | 值 |
|---|---|
| 尺寸 | 1024 × 1024 |
| 质量 | high（黏土纹理与手指细节靠它，medium 会糊） |
| 单词字体 | Avenir Next Heavy（`/System/Library/Fonts/Avenir Next.ttc`, index=8） |
| 字号 | 158px（固定；词宽随之 35–85%） |
| 字色 | `#17264d` |
| 垂直位置 | 标题带高度的 52%（按 x-height 居中） |
| 水印裁切 | 底部 8%，得 1024×942 |
| 接缝过渡 | 22px（仅顶字版） |
