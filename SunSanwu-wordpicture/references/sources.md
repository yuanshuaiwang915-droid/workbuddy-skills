# 五份数据源怎么用

**源表已收进词库**：`assets/sources/vocab.db`（SQLite 单文件，约 26MB，逐条 zlib 压缩）。
包内不再有 `.xlsx` / `.docx`，避免词表被随手转发；源表原件由作者另行保管，换源或重建跑
`scripts/build_pack.py`。运行期统一走 `scripts/vocabdata.py`（只用标准库，不依赖 openpyxl / python-docx）。

| 词库表 | 规模 | 一条是什么 | 拿来干什么 |
|---|---|---|---|
| `pocket` | 3100 个词头 | 原《口袋书3098_短语版》：`序号. 词头 /音标/ 词性① 释义② 释义 【派生词】… 【短语】[n.-phrase] …｜[v.-phrase] …` | **词条信息（音标／词性／释义／派生）＋ 原配短语**，例句必须落它的短语 |
| `note` | 32214 个词条 | 原《整词解说》：义项行，`def`＝义项释义、`note`＝「整 词 解 说」全文 | **生图的画面脚本**——看图前先看 `note`；也用来判断这个词能不能成图 |
| `w3100` | 3098 条 | 序号 ＋ 单词 ＋ 真题派生词 ＋ 其它派生词（源表 `abandon*` 带星号，入库已去掉） | 定收词范围；派生词用于页面「派生」栏；**判断超纲**的基准 |
| `ext` | 6434 条 | 序号（3101–9534）＋ 词条 ＋ 来源（四级／六级／考研／专八；去重版合并成「六级、专八」这种） | **3100 之外的取词范围**；批量模式按序号区间抽词，**只用去重版** |
| `dic` | 54624 词 | 原《高阶英汉词典》：音标／词性／义项／短语／派生／辨异（词条与词性都向下填充） | **超纲词取全部词性与全部义项**；也用来查搭配与辨异 |

> 分工一句话：**词条信息看 pocket，画面看 note，范围看 w3100 / ext，超纲词看 dic。**
> `w3100` 是课标正表（序号 1–3098）；`ext` 是 3100 之外的补充（序号从 3101 起，6434 条去重版）。
> **增补词在本技能里同样按「超纲词」处理** —— 释义走 `dic` 全义项，但句子里除目标词外仍要用 3100 内的词。
> 冲突时词义以 `note` 为准，句式以 `pocket` 短语为准，超纲词以 `dic` 为准（并保留全部义项）。

## 一、一条命令取全

```bash
python3 scripts/lookup_word.py ability abandon description
python3 scripts/lookup_word.py ability --note              # 只打整词解说全文
python3 scripts/lookup_word.py ability --json out.json     # 落 JSON
python3 scripts/lookup_word.py ability --no-dict           # 跳过词典，省 8 秒
python3 scripts/lookup_word.py ability --full              # 附高阶词典的全词性义项
python3 scripts/lookup_full.py ability --brief             # 只查高阶词典（超纲词专用）
python3 scripts/lookup_word.py ability --dict 旧源表.xlsx    # 换回旧 xlsx 源（--docx / --excel 同理，需 openpyxl）
```

换源提醒：`~/Downloads` 这类目录沙箱不直读，先把文件复制进工作区再 `--dict` 指过去。
日常不用换源 —— 词库已在包里，直接跑命令即可。

输出（每个词一段）：

```
=== ability  /əˈbɪləti/  n.
  释义：[U] 能力 / [C] & [U] 才能；才智；技能
  派生：disability n. 残疾；缺陷；障碍 ｜ inability n. 无法，没能力
  词表：disability, inability
  短语：
    [n.-phrase] ability to do sth  做某事的能力
    [musical / natural ability] ……
  词典义：the quality of being able to perform; …
  整词解说：Ability is skill or talent. You might have the ability to blow bubbles…
```

`--note` 会把解说按原文的全角空格断段，一段一行，**写画面脚本时专门看这个**。

## 二、口袋书短语的三种标记

- `[v.-phrase]` 动词短语 —— **优先**，最容易造出动作画面（`abandon a project / ship`、`develop an ability`）
- `[n.-phrase]` 名词短语 —— 适合当宾语或主语（`ability to do sth`、`an abandoned city`）
- `[prep.-phrase]` 介词短语 —— 适合当状语或表语（`beyond description`、`to the best of one's ability`）

一条都没收的词（少见但存在），去 `references/sentence.md` 第五节的补搭配办法。

## 三、整词解说是生图的第一依据

**这是本技能的第一道工序，不是参考资料。** 看见一个词，先读它的整词解说，从里面长画面；读不出画面再想办法，不许先想画面再找理由。

**1）解说里的招牌例子，就是画面的种子。**

| 词 | 整词解说原话 | 画面据此长成 |
|---|---|---|
| ability | You might have the ability to blow bubbles, or sing in a falsetto, or dance the waltz. **Or, just maybe, you have the ability to do all three things at once.** | 舞台上一个孩子同时抛接三颗球——"一次做三件事"就是解说的原话 |
| abandon | If you're in a cabin and a forest fire approaches, you'd better get in your car and **abandon your cabin**. | 走廊里松手、旧物正落进桶（换成学生身边的等价场景） |
| description | Your description of that fudge almond swirl ice cream **was so good I could taste it**. | 一个人举着冰淇淋描述，听的人闭眼舔嘴 |

照搬解说的场面往往太"成人"（烧房子、开车），**换成学生身边同构的场景**：cabin → 旧泰迪熊，forest fire → 放学走廊。动作和物件的关系不能改。

**2）判断能不能成图。** 解说全是抽象讨论、找不到一个具体动作的词（`aspect`、`extent`、`regard`），这张卡做不了；硬做只会画成"一个人在思考"。

**3）三问校验（出图后必做）。**

- 光看这张图，能说出是这个词吗？
- 说出来的是近义词吗？（`potential` 画成一个目标 → 错）
- **解说的招牌例子在画里吗？**（这一条最容易漏，也最能定生死）

三问里有两问不过，重画，别在成品上补字解释。

**4）解说为空或画不出来时：可以自由发挥。** 16,018 / 32,432 个词条有解说，**另一半（51%）第 9 列是空的**。此时按顺序退回：义项释义 → 口袋书短语 → 词族词 → 高阶词典辨异栏；仍出不来画面，就自己设计一个能一眼看懂的场景（人物＋动作＋道具＋去处），画完在 `note` 里写"按释义自由发挥：…"。自由发挥不是随便画——**原则 1 仍然成立：一眼要看出这个词的基本意思**。

## 四、超纲词：全部词性、全部义项

**判定标准**：词不在词库 `w3100` 表里、或 `pocket` 里查不到该词条 → 超纲。

```bash
python3 scripts/lookup_full.py wrench           # 全词性、全义项、短语、派生、辨异
python3 scripts/lookup_full.py wrench --brief   # 每义项一行，适合贴进 prompt
python3 scripts/lookup_word.py wrench           # 主入口自动转过去，标 ★超纲
```

输出（`wrench` 实测）：

```
=== wrench  /rentʃ/  vt. / n.  [★超纲]
  [vt.]
    ① (猛力地)扭，拧，扳
    ② 扭伤，挫伤(身体的关节)
    ③ 使感到痛苦，使难过;使悲痛
  [n.]
    ① 一拧;一扳;猛扭，猛拉
    ② (身体关节的)扭伤
    ③ (尤指离别的)悲痛，痛苦
```

**四条硬要求：**

1. **词性照录全部**，`vt. / n.` 两个都写进 `pos`，不许只留一个。
2. **义项照录全部**，`defs` 逐条列（`vt. ① …`、`n. ① …`），不许合并、不许挑选。
3. **例句只让目标词超纲**。句子其余部分必须落在 3100 内；`check_sent.py` 会告警"可能超纲"。
4. **画面取第一个具体义项**（`wrench` 取①拧），其余义项留在页面上，不进图。一个义项画一张图的做法不在本流水线内。

**音标**：该词典是旧式转写，脚本已自动规范化（`′`→`ˈ`、`ǝ`→`ə`、`⨜`→`ʃ`、私有区 `U+E649`→`ɒ`、大写 `I`→`ɪ`、`ɡ`→`g`）。仍有怪符号就手动改，或页面上留空——宁可空着，不写错音标。原样输出用 `--raw-ipa`。

**辨异栏**（`ability / capacity / talent` 的区别这类）不进页面，但选义项时值得看：它常能说明哪个义项最常用、最容易画。

## 五、取词范围的边界

- 词表里 `a.m.`、`a/an` 这类符号词条跳过。
- 带星号 `*` 的词是真题高频，做单元课件时优先。
- 词组（`give up`、`in charge of`）不在三个源里，走口袋书的短语字段取，词头填词组本身。
