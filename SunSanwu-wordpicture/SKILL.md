---
name: SunSanwu-wordpicture
description: 一图一词的英语词卡课件流水线（孙三五）。取词 → 用口袋书/整词解说/高阶英汉词典取音标、词性、全部义项与短语 → 按"五种基本句型 + 介词短语"写一句与画面完全一致、无超纲词的例句 → 出图（默认 S35-01 3D 黏土；可切换 FE-060 小林墨线，或一词语两画风对照）→ 拼成单页 HTML 课件（四主题色、点图放大；可极简只留词条与例句）。自带词库（SQLite，五张表）与安装自检脚本，可分发给多人安装。当用户说"词图卡""单词配图课件""一图一词""看图记词""按 wordpicture 做这个单元""给这些单词画画""给指定单词配图配句""用 S35-01 和 FE-060 两种风格生图"时使用；也用于给已有词表批量出词卡、给超纲词配图。★ 批量模式：用户说"根据风格：FE-060 和课标词汇（从序号 1-100）生图，开始执行任务"这类话时，**先交词条例句文本给用户确认，确认后才生图**，最后交 HTML＋图片包＋Excel 三件套（`FE060课标词汇1到100.html/.zip/.xlsx`），见 `references/batchmode.md`。
agent_created: true
---

# SunSanwu-wordpicture —— 一图一词课件流水线

一个词 = 一张场景图（默认 3D 黏土，可换墨线）+ 一句说全画面的例句。图里不写字，字全在页面上。
用户要"两种画风"时，一个词 = **两张图**（S35-01 ＋ FE-060，同一场景换画法），工序见 `references/dualstyle.md`。

```
词表 3098 ─┐
整词解说 ──┼─lookup_word.py─▶ 词条素材 + 整词解说 ──读解说长画面──▶ 列画面清单
高阶词典 ──┘   （超纲词自动落到高阶词典）      ──▶ 造句 ──▶ words.json
                                                   ├──▶ 出图 prompt ──▶ 审图 ──▶ 裁水印
                                                   └──▶ build_page.py ──▶ 单页 HTML 课件
```

## 〇、五条首要原则（最高优先级，压过下文一切细则）

1. **图要能直观反映单词的基本意思。** 一眼看过去就该知道是"丢"还是"捡"、"抛接"还是"举着"。看不出、或者要看解释才懂的图，作废重画。
2. **图的例句必须和图的内容完全一致。** 图上有的东西句子里都要有，图上没有的一律不许写。图改了，句子跟着改。
3. **例句必须是简单句**——五种基本句型之一（主谓／主谓宾／主谓宾宾／主谓宾补／主系表），可以加介词短语、不定式、分词等后置成分，**不能有超纲词**。八个词的空壳句不合格，二十个词的复合句同样不合格。
4. **单词配图必须参考整词解说**（词库 `note` 表，源表第 9 列「整 词 解 说」）。先读解说里的招牌例子，再定画面。确实无法据此成图时，可以自由发挥，但要在 `note` 里注明"按释义自由发挥"。
5. **超出课标 3100 的词，词义从高阶词典取**（词库 `dic` 表），**必须包含所有词性和所有义项**，不能只挑一条顺手的。

> 这五条与下节五条执行铁律同时成立。冲突时，以本节为准。

## 〇之二、五条执行铁律

1. **图上不许出现单词**（除非用户明确要求压字）。不是"字小一点"，是零出现：没有字母、没有数字、没有招牌、没有标签，单词本身也不许模型写。词义由人物、动作、道具、旁观者承担。
2. **词条信息只活在页面层**。音标、词性、释义、派生、短语、例句都在 HTML 里；缩到 150px 当图标，图里也没有需要读的小字。
3. **页面上不塞方法论**。用户 2026-11-27 定稿：**不配短语标签、不写画面来源/说明、不留页脚方法论**。要极简版就 `build_page.py --plain`，双画风一律走 `build_duo.py`（默认就是极简口径）。
4. **两种风格是并列的画风，不是"画面纪律 + 质感"**。S35-01 是 3D 黏土，FE-060 是小林墨线，各自独立成立；要做双画风就每词两张，同一 SCENE 换风格段（见 `references/dualstyle.md`）。
5. **批量模式先交文本，后生图**。用户说"根据风格 X 和词表（从序号 a-b）生图，开始执行任务"时，**"开始执行任务"不等于"开始生图"**：先出词条＋释义＋例句＋汉译的待确认清单，停在那里等用户说"可以"；用户提出修改，改完**重新交清单、再等确认**。全程见 `references/batchmode.md`。

## 一、安装与分发（给别人装）

**适用场景**：用户说"帮我装这个技能""我这边没这个技能""让我的同事也能用"，而你手上没有这个目录。按下面顺序执行，**不要跳步，也不要先答"装不了"**。

完整体检流程见 `INSTALL.md`，这里只给最短路径。

**第 0 步：先检查装没装**

```bash
ls ~/.workbuddy/skills/SunSanwu-wordpicture/SKILL.md
```

有 → 跳到第 3 步。没有 → 继续。

**第 1 步：装压缩包**

```bash
unzip SunSanwu-wordpicture.zip -d ~/.workbuddy/skills/
```

解压后必须是 `skills/SunSanwu-wordpicture/SKILL.md`，多套一层就把里层上移。

**第 2 步：压缩包装不上时的退路**

1. 先排除低级原因：目录多套一层、`SKILL.md.txt`、没重启。
2. 装 handraw 骨架：`帮我安装这个 Skill：https://github.com/yang0/handraw-style`，或手动放到 `~/.workbuddy/skills/handraw-style/`。
3. 再把本包解压到 `~/.workbuddy/skills/SunSanwu-wordpicture/`。两者是叠加不是替换：handraw 给手绘风格骨架，本技能自带取词、造句、建页、自检与词库（vocab.db，五张表）。
4. 连技能系统都用不了，就把目录整个拷走，直接跑 `python3 任意路径/scripts/lookup_word.py ability`——脚本全用自身相对路径，放哪都能跑。

**第 3 步：装完自检（必做）**

```bash
cd ~/.workbuddy/skills/SunSanwu-wordpicture && python3 scripts/doctor.py
```

全部项目 `PASS`、末行 `✓ 可用` 才算装好（`openpyxl`/`python-docx` 缺了只算 WARN）。它会查 Python 版本、依赖（Pillow、openpyxl；python-docx 只在读旧源表或建库时要）、词库 `vocab.db` 与五张表条数、十三个脚本、并实取一个词。

**分发新版本**：改完跑 `python3 scripts/pack.py`，产物是上级目录的 `SunSanwu-wordpicture.zip`（约 34MB，排除 `__pycache__`、`data/words.json`）。

## 二、目录

```
SKILL.md
INSTALL.md                安装、验证、常见问题、打包分发
scripts/doctor.py         环境自检：依赖 / 词库 / 脚本 / 实取词
scripts/pack.py           打包成可分发的 zip
scripts/vocabdata.py      ★ 词库读取层：按词查 vocab.db（运行期只用标准库）
scripts/build_pack.py     从五份源表重建 vocab.db（换源／重建时才跑）
scripts/lookup_word.py    取词主入口：口袋书 + 整词解说；超纲词自动转高阶词典
scripts/lookup_full.py    高阶英汉词典：全部词性、全部义项、短语、派生、辨异
scripts/check_sent.py     例句自检：目标词/词数/后置成分/加粗词/超纲词
scripts/build_page.py     words.json + 图 → 单页 HTML（图默认内嵌；--plain 极简）
scripts/build_duo.py      同词双画风版：一个词两张图并排 → 单页 HTML（默认极简）
scripts/letter.py         裁水印；--crop-only 只裁不压字（默认），不加才压单词
scripts/fit_square.py     抹水印灰字 / 白点归一 / 裁到画心 / 补白成方 → 1024×1024
scripts/check.py          出图自检：默认无字模式，--word 查压字七项
scripts/pick_words.py     ★ 批量第 1 步：按词表+序号区间抽词 → batch.json + 待确认清单（不出图）
scripts/export_excel.py   两列 Excel（词条 / 例句含汉译）；--cols 4 出确认版
scripts/make_deliver.py   ★ 批量收尾：一次出 HTML（内嵌压缩图）+ 图片 zip + xlsx 三件套
references/sentence.md    ★ 造句六条 + 好坏对照 + 句型模板（最重要）
references/dualstyle.md   ★ 双画风（S35-01 × FE-060）工序：模板、保色、图幅统一、坑表
references/batchmode.md   ★ 批量模式：风格×词表区间、两段门禁、三件套命名、坑表
references/sources.md     词库五张表的字段 + 整词解说如何变成画面
references/prompt.md      出图 prompt：A 无字版（黏土）/ 一之二 FE-060 墨线版 / B 顶字版 / 修正句库
assets/sources/vocab.db   ★ 词库（SQLite 单文件，五张表：w3100／ext／pocket／note／dic）；包内不放 xlsx、docx
assets/examples/          两张成品样例
data/words_demo.json      可直接跑的数据样例（abandon / ability）
```

## 三、十步流水线

### 1. 定词

从词库 `w3100` 表取（序号 1–3098）；要 3100 之外的，用 `ext` 表（去重版 6434 条，序号 3101–9534，来源列标四级／六级／考研／专八）。
词库里没有 xlsx，按词查用 `scripts/vocabdata.py`（`list_3100()` / `list_ext()` / `set_3100()`）。
带 `*` 的是真题高频，做单元课件优先；`a.m.`、`a/an` 这类符号词条跳过；词组（`give up`）走口袋书短语字段。
**成批取词别手抄**：`pick_words.py --source 课标|增补 --range 1-100` 一次抽完并带上音标／词性／释义／整词解说。

**不在 3100 里的词不必绕开**，照第 2 步取，脚本会自动落到高阶词典，并打上 `★超纲` 标记。

### 2. 取素材

```bash
python3 scripts/lookup_word.py ability abandon description
python3 scripts/lookup_word.py ability --note                # 只打整词解说全文（写画面脚本必看）
python3 scripts/lookup_word.py ability --json out.json      # 落 JSON 备用
python3 scripts/lookup_word.py ability --full                # 附高阶词典的全词性义项
python3 scripts/lookup_word.py jubilant --no-dict            # 超纲词：自动只用高阶词典
```

拿到：音标、词性、释义（按 ①②③ 切好）、派生词、词表派生、口袋书短语（带 `[n.-phrase]` 等类型）、**整词解说**（第 9 列原文，用 `--note` 看全）。

词库五张表各管一段（前三张按词查素材，后两张只管"取哪些词"）：

| 要什么 | 看哪份 |
|---|---|
| 音标／词性／释义／派生／原配短语 | `pocket`（口袋书，3100 内） |
| **画面画什么** | **`note`（整词解说）** |
| **超纲词的全部词性与义项** | **`dic`（高阶词典）** |
| 收词范围、真题标记 | `w3100` |

### 3. 从整词解说里长画面

**先读解说，再想画面。** 解说里的招牌例子就是画面的种子：

```
$ python3 scripts/lookup_word.py ability --note
Ability is skill or talent. You might have the ability to blow bubbles, or sing in
a falsetto, or dance the waltz. Or, just maybe, you have the ability to do all
three things at once. Impressive!
                                  ↓
画面：舞台上同时抛接三颗球（"一次做三件事"＝解说原话）
```

| 词 | 解说原话 | 画面 |
|---|---|---|
| ability | you have the ability to **do all three things at once** | 双手抛接三球，台下鼓掌 |
| abandon | you'd better get in your car and **abandon your cabin** | 走廊松手、旧物落进桶（cabin → 旧泰迪熊，同构换场景） |
| description | Your description … **was so good I could taste it** | 举着冰淇淋描述，听的人闭眼舔嘴 |

三条规矩：

- **照搬场面太成人就换同构场景**（烧房子 → 丢旧玩具），但动作与物件的关系不许改。
- **解说为空（占 51%）或画不出具体动作时，可以自由发挥**：退回义项＋短语，自己设计一个能一眼看懂的场景，并在 `note` 里写"按释义自由发挥"。
- **超纲词**：整词解说多半没有，画面从高阶词典的**第一个具体义项**长出来，其余义项在页面上照录。

### 4. 列画面清单（五格）

| 谁 | 在哪儿 | 手上刚发生什么 | 东西最后到哪儿 | 谁看见了 |
|---|---|---|---|---|
| 卷发男孩 | 学校走廊、垃圾桶旁 | 松手，五指张开 | 泰迪熊半身入桶 | 两个同学走过 |

这张表决定 prompt 的 SCENE 段，也决定例句的每一个成分。**空着的格子，句子里就不许写。**

### 5. 造句（详见 `references/sentence.md`）

```bash
python3 scripts/check_sent.py data/words.json     # 写完立刻自检，FAIL 必改
```

| 词 | ✘ 空壳句 | ✔ 合格句 |
|---|---|---|
| ability | He has a special ability. | The boy has the ability to throw and catch three balls at the same time. |
| abandon | He abandoned his toy. | The boy abandoned his old teddy bear in the rubbish bin and walked away without looking back. |
| description | It is a description. | Please give me a description of the little girl in the red coat. |

### 6. 写 `words.json`

```json
{
  "w": "ability", "ipa": "/əˈbɪləti/", "pos": "n.",
  "defs": ["[U] 能力", "[C] & [U] 才能；才智；技能"],
  "der": ["disability n. 残疾；缺陷；障碍", "inability n. 无法，没能力"],
  "phrases": [{"type": "n.-phrase", "en": "ability to do sth", "zh": "做某事的能力"}],
  "sen": "The boy has the ability to throw and catch three balls at the same time.",
  "zh": "这个男孩有同时抛接三个球的能力。",
  "pat": "主谓宾 + 不定式短语",
  "hl": "ability", "zhhl": "能力",
  "note": "三颗球停在两手之间的最高点，台下四个同学在鼓掌——「会」这件事被旁人当场承认。",
  "scene_src": "Or, just maybe, you have the ability to do all three things at once.（整词解说原句）",
  "img": "img/ability.png"
}
```

`lookup_word.py --json` 的输出已经是前五个字段，人工只补后七个。**`scene_src` 必填**：画面依据的整词解说原句（截 40–60 字）；没有解说依据时写"按释义自由发挥：…"。不显示在页面上，只用于复核这张图凭什么这么画。`img` 相对于「`--img-root` 或 data 文件所在目录」。

### 7. 出图

按 `references/prompt.md` 的 **A 无字版**模板（默认，3D 黏土）。用户点名 FE-060／小林漫画／墨线时换 **一之二节** 的墨线模板。五段：风格 → SCENE → BACKGROUND → CAMERA/Lighting → 防长字。1024×1024、quality high。

**先查道具词再定场景**：`jar`／`ramp`／`wheelchair` 这类画面很想要、但 3100 词表没有的词，必须换掉，否则例句一定超纲。查表小脚本见 `references/dualstyle.md` 第八节。

SCENE 段逐字照第 4 步的画面清单写，**不许在出图时临时加戏**——加进去的东西，例句里写不了，图文就对不上。

必写的两句：

```
Every surface is completely blank: no label, no print, no pattern, no lettering
on clothes, bags, bins, boards, books or walls.
No text, no letters, no numbers, no writing, no watermark, no logo, no signage, no posters.
```

动作词必须写成物理状态（`his hand is ALREADY EMPTY and pulled back, palm facing down, fingers spread wide, a clear gap of one hand-width, he does NOT touch it`），不能写"他很伤心地丢掉"。

### 8. 审图 → 裁水印 → 自检

```bash
# 目视四问：一眼看出词义吗 / 画面里有字母数字吗 / 道具表面干净吗 / 被裁切吗
python3 scripts/letter.py --crop-only ability 原图.png img/ability.png
python3 scripts/check.py img/ability.png            # 无字模式
```

`check.py` 的现实：无字图往往没有标题带，脚本会 WARN「无法机检」，必须靠目视四问（衣服印字／道具标签／海报门牌／数字编号）。**检查结果有 FAIL 就重画，不要在成品上补**。

### 9. 建页

```bash
python3 scripts/build_page.py --data data/words.json \
  --img-root . --out 课标词汇3100_词图卡_单元名.html \
  --title "图上不写一个字母，<em>照样读出这个词</em>" \
  --kicker "Soft 3D Clay · One Word One Scene"
```

- 图默认 base64 内嵌（单文件可发群），`--external` 走相对路径便于调试。每词约 1.7MB。
- 完整版页面含：品牌条 + 四主题色（珊瑚／鼠尾草／湖蓝／墨蓝，localStorage 记忆）、两列等高卡片、点图放大（Esc 关）、词头/音标/词性、释义列表、派生条、短语标签、句型标签、英汉例句（目标词加粗）、画面说明灰字、页脚方法论。
- **极简版**（用户要"干净"时）：加 `--plain` → 去掉短语标签、画面说明、页脚，只留词头/音标/词性、释义、派生、例句、图。只想删页脚用 `--no-foot`。

### 10. 验收

桌面 1280 与手机 390 各截一次图，看四件事：卡片等高、短语标签换行正常、例句加粗落在对的地方、页脚无溢出。
双画风版只查三件：两图等宽等高且都填满格子、人物不糊不丑、页面没有多余文字。

---

## 三之二、双画风模式（S35-01 × FE-060）

用户说"用 S35-01 和 FE-060 给 X、Y 生图"时走这条；完整工序、模板、坑表都在 **`references/dualstyle.md`**，这里只给骨架。

**认定**：S35-01 与 FE-060 是**两种并列的画风**。
S35-01 ＝ 3D 黏土（暖光、圆润、有体积）；FE-060 ＝ 小林墨线（**手感米纸＋纸纹、毛笔浓淡断笔与飞白、实黑头发与深色衣裤、少量红黄绿平涂、人物占画面主体**）。
双画风 ＝ 一个词两张图，**同一个场景、同一套动作画两遍**，不是两种场景，也不是"黏土图叠墨线"。

**四步**

1. 出全部 S35-01 两张 → 审图 → 出全部 FE-060 两张（SCENE 段从黏土版 prompt 原样搬，只换风格段）。
2. FE-060 **补色**：缺色不是风格选择是失格。已出图就用 i2i 锁图只填平涂（`image1` + `input_fidelity: high`），不要重出。
3. 统一图幅：`letter.py --crop-only` 去 AI 水印 → `fit_square.py` 裁到画心补方（两张 `--pad` 必须同值），纸色不一就 `--white 251,250,244` 归一。
4. 建页：`build_duo.py`（默认不配短语、不写画面说明、不留页脚）。

```bash
python3 scripts/build_duo.py --data data/words_duo.json --img-root . --out 双画风词图卡.html
```

**`words_duo.json`**：在 `words.json` 基础上把 `img` 换成 `imgs`：

```json
"imgs": [
  {"label": "S35-01 · 3D 黏土", "src": "img/access_S35.png"},
  {"label": "FE-060 · 小林墨线", "src": "img/access_FE060.png"}
]
```

**人物硬线**（用户 2026-11-27 明令"不能丑、模糊不清"）：脸清楚、表情明确、红脸颊、手掌不许比脸大；禁**人整个涂黑成剪影**、禁大片灰墨脏块、禁侧脸只露一只眼或五官糊成一条线。
（注意：头发与深色衣裤**可以**实黑；"笑眼两道弧"是这套画风允许的画法 —— 2026-11-27 曾为压黑块把整张洗成"均匀细线＋平涂"的清稿，被判定"完全是两个风格，明显不如之前"，即由此而来。）

---

## 三之三、批量模式（风格 × 词表区间，先交文本后生图）

触发语：「**根据风格：FE-060 和课标词汇（从序号 1-100）生图，开始执行任务。**」
变体：`S35-01`／两种风格、`课标增补词汇`、`3101-3200`、`1-50`。
完整工序、命名、体积、坑表都在 **`references/batchmode.md`**，这里只给骨架。

**★ 硬门禁**：这类请求**一律先交文本**。"开始执行任务"只表示可以开始干活，**不表示可以跳过确认**。

```
① 拆请求：风格 / 词表 / 区间 → 复述一句给用户
② 抽词：  pick_words.py --source 增补 --range 3101-3200
③ 逐条写 sen/zh/pat/hl/zhhl → check_sent.py 必须 0 待改
④ 交清单：序号｜词条｜音标｜词性｜释义｜例句｜汉译 ＋ 一句统计 ＋ 「确认后我再生图」
⑤ ★ 停。等"可以"（用户要改 → 改 → 重跑自检 → 重新交清单 → 再等）
⑥ 生图（同一角色串复制、一次 4–6 张、逐张四问、命名 {序号}_{词条}.png）
⑦ make_deliver.py --prefix FE060课标词汇1到100 --style FE-060  → 三件套
```

```bash
python3 scripts/pick_words.py --source 增补 --range 3101-3200 \
        --out data/batch.json --review data/batch_待确认.md
python3 scripts/check_sent.py data/batch.json
python3 scripts/pick_words.py --from-json data/batch.json --review data/batch_待确认.md
python3 scripts/export_excel.py --data data/batch.json --out 待确认.xlsx --cols 4
# —— 用户确认 —— 
python3 scripts/make_deliver.py --data data/batch.json --img-dir img \
        --prefix FE060课标词汇1到100 --style FE-060
```

**两份词表**：`课标词汇3100`（序号 1–3098）／`课标增补词汇`（**只用 sheet「去重版（来源合并）」**，6434 条，序号 3101–9534）。
增补词序号从 3101 起 —— 用户说"1-100"时按**第几个**取（`--by auto` 已判），别手改 `--by seq`。

**三件套**：同前缀三个文件 —— `.html`（图 base64 内嵌）、`.zip`（`{序号}_{词条}.jpg`，按序号排）、`.xlsx`（两列：词条／例句含汉译）。
压缩包名用户点了别的就 `--zip-name` 照抄（2026-11-28 用户点名的是 `FE060课标词汇1到100课标词汇1到100`，后半段重复也照抄，别去重）。
**体积**：100 词用 `--web-size 760 --quality 90`（HTML 13–16MB）；1024 PNG 直接内嵌会到 170MB，打不开。

---

## 四、超纲词怎么办（原则 5 的落地）

**判定**：词不在词库 `w3100` 表里、或 `pocket` 查不到 → 超纲。

```bash
python3 scripts/lookup_full.py jubilant          # 全部词性 + 全部义项 + 短语 + 派生 + 辨异
python3 scripts/lookup_full.py wrench --brief    # 紧凑版，适合贴进 prompt
python3 scripts/lookup_word.py jubilant          # 主入口也会自动转过去，并标 ★超纲
```

| 要求 | 做法 |
|---|---|
| 义项要全 | `defs` 逐条列，别合并同义项；`全词性义项` 一栏在终端会按词性分组打印 |
| 词性要全 | `pos` 形如 `vt. / n.`，页面词头照录，不挑一个顺手的 |
| 例句仍要简单 | 超纲词只在"目标词"位置出现；句子其余部分仍按 3100 词写 |
| 例句不得超纲 | 除目标词本身外，其余词都应在 3100 内（`check_sent.py` 会告警） |
| 音标 | 高阶词典是旧式音标，脚本已做规范化（`′`→`ˈ`、`ǝ`→`ə`、`⨜`→`ʃ`、私有区→`ɒ`、`I`→`ɪ`）；仍不对就手改，或页面留空 |
| 派生 | 词典「派生」类目的行照录到 `der` |

高阶词典的 `辨异` 栏（如 ability / capacity / talent 的区别）不进页面，但造句选义项时值得看一眼，避免选错义项。

## 五、常见坑

| 症状 | 原因 | 解法 |
|---|---|---|
| 别人装了不显示技能 | 目录多套一层 / 文件名成 `.txt` | 路径必须是 `skills/SunSanwu-wordpicture/SKILL.md` |
| 装完跑脚本报缺模块 | 依赖没装 | `python3 -m pip install openpyxl python-docx Pillow` |
| 图上有字母、桶上编号、球衣印字 | 负向词一段不够 | 逐件点名 `completely blank, no label, no pattern`，衣服 `no print, no letter, no logo` |
| 手搭在物体上，读成"轻轻放" | 写了动作词没写物理状态 | `hand is ALREADY EMPTY and pulled back, a clear gap of one hand-width, does NOT touch it` |
| 图跟词对不上、看着像近义词 | 跳过整词解说直接想画面 | 先 `--note` 读解说，画面落在招牌例子上 |
| 解说为空，画面卡住 | 51% 的词条无解说 | 允许自由发挥，但 `note` 必须写"按释义自由发挥" |
| 超纲词只写了一个义项 | 只取了第一条 | `--full` 看全，`defs` 逐条列全词性全义项 |
| 超纲词音标古怪 | 高阶词典是旧式转写 | 已自动规范化；仍怪就手改 |
| 例句 5 个词就完事 | 只写了"有/是" | 挂后置成分，落原配短语，`check_sent.py` 会拦 |
| 例句里有超纲词 | 只顾写画面 | 换成 3100 内的说法；专有名词与数字除外 |
| `ability of doing` | 把 capacity 的搭配串了 | `ability to do sth`；`capacity for doing` |
| 词表里查不到 `have`、`three` | 该 3098 表漏收部分基础词 | 脚本已用 BASIC 白名单兜底，误报一律 WARN 人工确认 |
| 中文例句没加粗 | `zhhl` 填的词不在中文里 | `zhhl` 必须与译文用字完全一致 |
| 英文加粗落空 | `hl` 填了原形而句子是屈折形 | `hl` 填句中实际形态（`abandoned`） |
| 页面图片打不开 | `img` 路径基准不对 | 加 `--img-root 项目根`，或把路径写成相对 data 文件 |
| 单文件过大 | 每词约 1.7MB | 超过 30 词改用 `--external` + 同目录 img |
| `--dict` 指到 `~/Downloads` 报 File not found | 沙箱不直读该目录 | 先把文件 `cp` 进工作区或技能 `assets/sources/` 再指过去 |
| 只要了两种风格，却只交了一种 | 把 S35-01 当"场景纪律"套到 FE-060 上 | 两种是并列画风：每词两张，同 SCENE 换风格段（三之二节） |
| 墨线图纯黑白、没有色块 | 为压黑块把颜色一起删了 | 色块写进正向段；已出图走 i2i 只上色（`prompt.md` 一之三） |
| 墨线图人物丑、只画一只眼 | 只堆负向词 | 正向锚 `big round head, face turned toward the viewer, clear features, wide happy smile` |
| **墨线图变成"描边清稿"**：纸太白、线太匀、人太小、没有飞白 | 写了 `PURE WHITE paper`／`thin outline`／`NO solid black`／`plenty of white margin` | 换手感纸版：`cream textured paper, fine fibre grain`＋`STRONGLY varying thickness, dry broken edges`＋`solid black hair and dark trousers`＋`filling most of the frame`（`prompt.md` 一之二） |
| 墨线纸发黄发旧 | 模型给的纸色偏米 | `fit_square.py --paper R,G,B --paper-target 247,242,232` 温和提亮，保留纸纹 |
| 门内配角是一团黑剪影 | 默认画深色衣服 | `drawn ENTIRELY with outline strokes, WHITE blouse/apron, never filled black` |
| 硬币堆 / 树叶糊成黑块 | 密集小物件被涂实 | `each coin drawn SEPARATELY as a thin clean circle outline` |
| 双图并排一大一小 / 底色一暖一冷 | 墨线留白多、纸白不同批次 | `fit_square.py` 裁画心＋补方＋`--white` 归一，两图 `--pad` 同值 |
| 双图两列不等宽、图被拉扁 | `.grid` 的 `1fr 1fr` + `height:auto` | `repeat(2,minmax(0,1fr))` + `aspect-ratio:1/1` + `object-fit:cover`（`build_duo.py` 已内置） |
| 页面上冒出短语标签 / 画面说明 / 页脚方法论 | 用了完整版页面 | `build_page.py --plain` 或 `build_duo.py`（默认极简） |
| 画面中部有浅灰水印字，`letter.py` 裁不掉 | 水印不在底部 | `fit_square.py --blank X0,Y0,X1,Y1` 定点抹白 |
| 例句超纲（`ramp`／`jar`／`wheelchair`） | 先想画面后查词表，道具把句子绑死 | 先查道具词再定场景（`dualstyle.md` 第八节），不在 3100 就换道具 |
| **批量被跳过文本确认直接出图** | 把「开始执行任务」当放行 | 三之三节硬门禁：交清单就停，等「可以」；改完**重新交清单**再等 |
| 增补表取了 1-100 取到空 | 增补序号从 3101 起 | `--by auto`（脚本自动判按序号还是按第几个），别手改 `--by seq` |
| 增补词重复出图 | 用了原表（6720 条含 286 个重复） | 只用 sheet「去重版（来源合并）」，6434 条 |
| 增补词句子里又塞一个生词 | 把目标词当普通词写句子 | `check_sent.py` 的 `[vocab]` 逐词报词表外词；除目标词外一律换成 3100 内说法 |
| 词典条目缺词性（如 `accelerate`） | 高阶词典该行没写词性 | `pos` 按英文释义人工补（`(cause to) increase the speed` → `v.`） |
| 100 词 HTML 打不开 | 1024 PNG 全量 base64，单个 170MB | `make_deliver.py --web-size 760 --quality 90`（13–16MB） |
| 图片包 140MB 发不出去 | zip 里塞 1024 PNG | 默认 JPEG q92（约 25MB）；确要 PNG 才 `--zip-format png` |
| 页面出现空卡片 | 有词条缺句／缺图仍建页 | `make_deliver.py` 默认校验后报错停下；`--allow-missing` 只在用户同意时用 |
| 词与图错位 | 用了模型给的临时文件名 | 出图后立刻改成 `img/{序号}_{词条}.png`，与 json 的 `img` 对齐 |

## 六、扩展

**顶字版**（用户明确要求图上带单词时）：用 prompt.md 的 B 模板留出顶部 26%，再 `letter.py word 原图 出.png`（Avenir Next Heavy 158px `#17264d`，按 x-height 居中），最后 `check.py 出.png --word`。

**整单元批处理**：`for w in $(cat words.txt); do lookup_word.py $w; done` → 人工补句子（这一步不能自动化，空壳句正是问题所在）→ 批量出图 → `check.py` 只挑 FAIL 重画 → `build_page.py` 一次成页。

**多人协作分工**：一人跑 `pack.py` 发 zip；每人装完跑 `doctor.py`；每人领若干词，产出 `words_姓名.json` + 图，最后合并（合并时 `replace('\ufeff','')` 去 BOM，图名统一 `{word}.png`）。

**Word 版**：把 `words.json` 按「每页 2 词、左图右文」排 A4，用 `html-to-docx` 技能转，字体统一宋体/思源，行高按显示宽度估算。

**与 S35-01 / FE-060 的关系**：视觉风格、prompt 骨架、letter.py / check.py 与手绘风格库（`handraw-style`，FE-060 在其中）同源。S35-01 只讲画面；本技能覆盖取词、造句、出图、建页、分发全流程。双画风的成套工序在 `references/dualstyle.md`。改脚本时与 S35-01 那边同步。

**双画风批量做一单元**：词表 → 每词两张图（先全部黏土、再全部墨线）→ `fit_square.py` 统一图幅 → 一份 `words_duo.json` → `build_duo.py` 一次成页。配图命名统一 `{word}_S35.png` / `{word}_FE060.png`，合并时不用改名。

**风格 × 词表区间的整批交付**（100 词级别）：见 `references/batchmode.md`。一句话流程 ——
`pick_words.py` 抽词 → 人工写句 → `check_sent.py` → **交文本等确认** → 批量出图 → `make_deliver.py` 出三件套。
`make_deliver.py` 内部就调 `build_page`／`build_duo` + `export_excel`，不要再手搓一遍。
