# 例句：一句说完画面里发生的事

例句不是"给单词配个句子"，而是**给这张图配一句解说**。图里的动作、对象、去向、见证者，一句里都要有着落。

## 一、六条硬规矩

1. **骨架只用五种基本句型之一**：主谓 / 主谓宾 / 主谓宾宾 / 主谓宾补 / 主系表。不写并列句、不写复合句；**并列谓语可以用**（`…and walked away`）。
2. **骨架后必须挂至少一个后置成分**：介词短语 / 不定式短语 / 分词短语 / `by doing`。这一条专治"他有能力""这是一个描述"这种空壳句。
3. **必须落一个原配短语**。查序：`pocket`（口袋书 `【短语】`）→ `note` 表整词解说里出现的搭配 → 本文件第六节的「补常用搭配」办法。落不上，就说明这句话还没写到位。
4. **图里有的都要有，图里没有的不许有**。球是三颗就写 three balls；熊在桶里就写 `in the rubbish bin`；旁观者在鼓掌就写 `while his classmates clap`。反过来，图上没有花园，就不要写 `in the garden`。
5. **8–18 词，超纲 0**。超纲基准＝词库 `w3100` 表；**目标词本身、专有名词、数字**不计入超纲。超过 18 词说明塞了两个场景，拆掉一个。超纲词当目标词时，句子其余部分仍要落在 3100 内。
6. **词必须出现，且只出现一到两次**。原形或必要屈折（`abandon → abandoned`）都可以；同一句写两遍 `ability` 是凑字。

## 二、三步走

**第一步：列画面清单（五格）**

| 谁 | 在哪儿 | 手上刚发生什么 | 东西最后到哪儿 | 谁看见了 |
|---|---|---|---|---|
| 卷发男孩 | 学校走廊、垃圾桶旁 | 松手，五指张开 | 泰迪熊半身入桶 | 两个同学走过 |

**第二步：定骨架，挂后置成分**

`男孩 + 遗弃 + 熊`（主谓宾）→ 挂地点 `in the rubbish bin` → 挂方式 `without looking back` → 补并列谓语 `and walked away`。

**第三步：拿短语冲一遍**

`lookup_word.py abandon` 输出里有 `abandon a project / ship`、`abandon oneself to`。前者说明 abandon 的宾语就是"被丢下不管的东西"，本句宾语位置成立；后者是"陷入（情绪）"，这张图用不上，不要硬塞。

## 三、好坏对照

| 词 | ✘ 不合格（空壳句） | ✔ 合格（骨架 + 后置成分 + 画面） | 落的哪条短语 |
|---|---|---|---|
| ability | He has a special ability. | **The boy has the ability to throw and catch three balls at the same time.** | `ability to do sth`（口袋书 n.-phrase） |
| abandon | He abandoned his toy. | **The boy abandoned his old teddy bear in the rubbish bin and walked away without looking back.** | `abandon sth`（口袋书 abandon a project / ship 的宾语位） |
| description | It is a description. | **Please give me a description of the little girl in the red coat.** | `give sb a description of sth`（常用搭配；口袋书只收 beyond description） |
| able | He is able. | **The boy is able to reach the book on the top shelf.** | `be able to do sth` |
| abnormal | It is abnormal. | **It is abnormal to see snow falling in the hot summer sun.** | `It is abnormal to do sth` |
| aboard | They are aboard. | **The whole family is aboard the ship with their luggage.** | `be aboard sth` |
| absence | He is absent. | **His absence from class made the teacher call his parents.** | `absence from sth` |
| patient | He is patient. | **The teacher is patient with the boy who keeps asking questions.** | `be patient with sb` |

规律很一致：**✘ 的句子都停在"有/是"，✔ 的句子都多挂了一截"对谁、做什么、到什么程度"。**

超纲词当目标词时，同一套写法：

| 词 | ✘ | ✔ |
|---|---|---|
| jubilant（超纲） | He is jubilant. | The jubilant boy jumped up and down with his classmates. |
| wrench（超纲） | He wrenched it. | The boy wrenched the cap off the bottle with both hands. |

## 四、ability 的坑：`to do` 还是 `of doing`

词库 `note` 表里 ability 那一条的原话：

> Capacity is similar in meaning to ability, but note that people have a **capacity for doing** something, and an **ability to do** something.

所以：

- `have the ability to do sth` ✔（口袋书也是这条）
- `have the ability of doing sth` ✘ —— 那是 capacity 的搭配，别串

口语里说"加个 of doing something"，落到纸上要写 `to do`。真要保留 `doing`，就换成 `a capacity for doing`。

## 五、例句的义项必须与画面同源

画面是从整词解说的**某个义项**长出来的，例句就得落在同一个义项上。

`abandon` 有两条路：①遗弃、丢下（`abandon your cabin`）②放纵、尽情（`dance with abandon`）。画的是丢旧玩具，句子就必须是 ①；写成 `He danced with abandon.` 与图完全脱钩。

写句前先看解说的第一句定义（往往就是画面用的那个义项），再落笔。

## 六、口袋书只给一个短语的词怎么办

`description` 只收了 `beyond description`（难以形容），造不出画面。这时补**常用搭配**，并把它写进 `words.json` 的 `phrases`，页面上就会显示：

```
give sb a description of sth      给某人描述某物
fit / match the description of    与……的描述相符
beyond description                难以形容
```

补搭配的三条标准：① 高中阶段高频；② 能造出一个具体场景；③ 不与口袋书条目冲突。补过的搭配在 `phrases` 里排在后面，前两条优先用口袋书的。

## 七、按词类挑句型（模板库）

| 词类 | 骨架 | 常挂的后置成分 | 例 |
|---|---|---|---|
| 动作动词 | SVO | `into / onto + 地点`、`by doing`、`with + 工具`、`without doing` | `He dropped the bear into the bin without looking back.` |
| 抽象名词 | SVO / 主系表 | `to do`、`of + n`、`in doing` | `She showed great courage in facing the crowd.` |
| 情绪形容词 | 主系表 | `to do`、`about + n`、`with + sb` | `He was nervous about speaking on the stage.` |
| 性质形容词 | 主系表 | `for sb to do`、`of sb to do` | `It is kind of you to help the new student.` |
| 副词 | SVO + adv | 副词放句末，不前置 | `The boy walked away slowly.` |

## 八、写完五问（逐条打勾）

1. 遮住词头，只读句子，能还原这张图吗？
2. 句子里的每个名词、每个动作，图上都找得到吗？
3. 骨架后面挂上后置成分了吗（没有 `to do / of / in / by / without` 这类结构就是没挂）？
4. 落的是原配短语吗（口袋书或词典里核过）？
5. 8–18 词、超纲 0、目标词出现 1–2 次？

五问全过，才进 `words.json`。

## 九、中文译文

- 与英文**逐块对应**，不加不减，不意译成文艺腔。
- 目标词对应的中文要能被加粗：`words.json` 里 `zhhl` 填那两个字（如 `遗弃`、`能力`），页面会自动加粗第一处。
- 英文 `hl` 填句中实际形态（`abandoned` 而不是 `abandon`），否则加粗会落空。
