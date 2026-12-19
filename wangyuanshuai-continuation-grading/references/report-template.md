# 批改输出模板（十一板块）

**用途**：阶段 6 出报告时照这个骨架填。机器可读部分写 **YAML 评分卡**（`.grading.yaml`），
人读部分写 **md／HTML 十一板块**。两者必须一致——`check_report.py` 就是查这件事的。

---

## A. 机器可读：YAML 评分卡

评分卡与正文同目录同主名（`续写批改 <篇名>.grading.yaml`）。
**下列数值与句子只是格式示例**，实际值必须来自本篇实算（`wc.py`）与学生原文照录，不许照抄。

**YAML 书写纪律（v1.2 新增，违反则 check_report.py 直接 ParserError，一项自检都跑不到）：**

1. 单引号字符串内的撇号**双写**（`'Don''t worry!'`），**禁用反斜杠转义**（`'Don\'t'` 非法）；
2. 含冒号、引号、破折号、省略号的长句一律整体加引号；
3. **先填 `dimensions` 分项，再合总分**：`scoring.run_X` 的 A/B/C ＝对应分项之和，subtotal＝组内各项之和——禁止先拍总分倒挤分项。

```yaml
meta:
  student_id: "03"
  source_type: read_continuation
  rubric_version: "v1.3"
  word_count: 148            # 由 scripts/wc.py 实算，不得目测
  openings_words: 21         # 已扣除的段首句词数
  input_complete: true       # false 时须在下文写明缺哪一项

scoring:
  run_1: { A: 6.5, B: 3.5, C: 6.0, base: 16.0, D: 0, penalty: 0, total: 16.0 }
  run_2: { A: 6.0, B: 4.0, C: 6.0, base: 16.0, D: 0, penalty: 0, total: 16.0 }
  diff: 0.0
  final_total: 16            # 两轮取均后四舍五入；diff > 4 时此处必须写 null
  band: 第四档
  confidence: medium         # base 落 10–19 强制 medium|low
  cross_band_trigger: []     # 跨过 21/16/11/6 任一界时，逐条写条款编号

dimensions:
  A_content:
    items:
      - id: A1
        score: 1.5
        max: 2
        evidence: ['Yet the girl in the photo was calling him Dad.']    # 学生原句照录
        source_evidence: ['Then I heard my daughter call my name.']      # 原文对应句
        reason: '段首句题眼 daughter 在正文被使用并展开，但两人如何相认这一步被跳过。'
        next_step: '在 P2 补一句「女儿扑上来抱住他」的动作，把题眼从提到变成兑现。'
      - id: A2
        score: 1.5
        max: 2
        evidence: ['Tom lifted the heavy box with one hand.']
        source_evidence: ['Tom had hurt his shoulder weeks before.']
        reason: '原文写他肩膀受伤，续写里单手举重物，能力设定冲突。'
        next_step: '把「单手举」改成「用另一只手撑着，慢慢挪」——既保住情节又不违设定。'
      - id: A3
        score: 1.5
        max: 2
        evidence: ['结尾只提到照片，没提 picked up the scarf']
        source_evidence: ['She left her scarf on the bench.']
        reason: '原文 2 处伏笔只回收 1 处，被搁置的物件（围巾）未回响。'
        next_step: '补一句把围巾递回去的动作，凑够 2 处回收（可触发 A3 加分）。'
      - id: A4
        score: 1.5
        max: 2
        evidence: ['愣住 → 松开手 → 说出第一句话']
        reason: '转变有 3 级台阶，「触发—尝试—受阻—转折—解决」中受阻一环被省略。'
        next_step: '在台阶 2 与 3 之间加一个失败动作（话说一半被咳回去）。'
      - id: A5
        score: 0.5
        max: 1
        evidence: ['This experience told me that love never dies.']
        reason: '结尾落在口号式总结，未构成情感位移（与 D2 取高者扣一次）。'
        next_step: '把这一句换成行为改变（他第一次主动给女儿打了电话）。'
    subtotal: 6.5
    next_step: '下一次动笔前先列一张「原文设定清单」（人称／时态／能力／时空），写完逐条比一遍。'
  B_structure:
    items:
      - id: B1
        score: 1.0
        max: 2
        evidence: ['He reached the cabin at last.']
        reason: 'P1 已写完「到达」，P2 又写同一个动作，接缝重复而非台阶。'
        next_step: 'P1 停在「快要到」，把「推门那一刻」整段留给 P2。'
      - id: B2
        score: 1.0
        max: 1.5
        evidence: ['Suddenly … Fortunately … Finally …']
        reason: '衔接以连接词为主，指代与词汇复现几乎不用。'
        next_step: '每段留一处代词或同指名词回指上段的主角，替换掉一个 Suddenly。'
      - id: B3
        score: 1.0
        max: 1.5
        evidence: ['河边 → 家门口 → 屋里']
        reason: '可拆 3 个 Scene，但中间一次转换没有时间或空间的交代。'
        next_step: '在 Scene 切换处加一句时空标记（The next morning found them…）。'
      - id: B4
        score: 0.5
        max: 1
        evidence: ['结尾只写景，开头提到的旧围巾没回现']
        reason: '首尾无实质照应，物件线索被搁置。'
        next_step: '把开头提到的旧围巾在最后一句回现（不必解释，出现即可）。'
    scene_table:
      - { scene: 1, place_time: "雨夜·河边", events: "发现 girl 的围巾", link: "时间推进" }
      - { scene: 2, place_time: "次日·家门口", events: "两人摊开旧照片", link: "对话触发" }
    subtotal: 3.5
    next_step: 'P1 停在「快要到」，P2 只写「推门那一刻」，不要重复 P1 已经写完的到达动作。'
  C_language:
    items:
      - id: C1
        score: 1.0
        max: 2
        evidence: ['He made a big progress.']
        reason: '2 处中式搭配（make a big progress / open the light），属 V1。'
        next_step: '把这两处改成 make great progress / turn on the light，写进自己的搭配本。'
      - id: C2
        score: 1.0
        max: 2
        evidence: ['She was very happy and very grateful.']
        reason: '情绪仍是 tell；good/very/nice 通篇 7 次，属 V3／V4。'
        next_step: '从中挑一句改成可感细节（A slow smile spread across her face）。'
      - id: C3
        score: 1.5
        max: 2.5
        evidence: ['Walking into the room, the light was still on.']
        reason: '时态 2 处（G1）、悬垂分词 1 处（G4），均已归属 error_inventory。'
        next_step: '先统一到一般过去时；悬垂分词的改法是把主句主语换成 he。'
      - id: C4
        score: 1.5
        max: 2.5
        evidence: ['On hearing that, he stood up.', 'So moved was she that she could not speak.']
        reason: '命中 P1、P11 两类，均服务于当时情境，未堆砌。'
        next_step: '再加一类 P16 强调句用在结尾，即可达到 ≥4 类的加分线。'
      - id: C5
        score: 1.0
        max: 1
        evidence: ['原文：He said nothing.（短句白描）／续写：同风格']
        reason: '短句白描与原文一致，可见回读模仿痕迹。'
        next_step: '保持，别在结尾改成长难从句。'
    error_inventory:
      - { type: 时态, count: 2, samples: ["He opens the door and saw her."] }
      - { type: 悬垂分词, count: 1, samples: ["Walking into the room, the light was on."] }
    sentence_patterns_hit: [P1, P3, P7]     # 见 references/sentence-patterns.md
    subtotal: 6.0
    next_step: '先把 2 处时态统一到一般过去时，再把 very 换成一处可感细节。'
  D_literacy:
    level: 合格
    adjustment: 0
    triggers: ["D1 成立：每一步行动都能由前文推得"]
    culture_applicable: false      # false 时 D3 豁免，不得判缺失

plot_dossier:                    # 情节审查前置：原文情节档案（plot-review.md §2，缺此块等于凭印象审文）
  key_points: ['雨夜河边发现围巾', '两人摊开旧照片', '女孩喊他 Dad']
  characters:
    - { name: Tom, type: 主角型圆形人物, traits: [内疚, 想念女儿], evidence: 'He kept the old photo…' }
  goal_hierarchy: '初始目标：弄清女孩身份 → 最终目标：父女相认'
  core_conflict: '渴望（确认女孩是否女儿）＋障碍（多年离散、不敢相认）；人物内心情感冲突'
  foreshadowing:
    - { cue: 'She left her scarf on the bench.', expected_echo: '结尾归还/再现有围巾' }
    - { cue: 'the old photo', expected_echo: '照片成为相认凭证' }
  theme_statement: '亲情不因时间与隔阂消失'
  openings_analysis: ['句一：事物范畴 girl/photo 定主线', '句二：动作范畴 calling him Dad 定相认场面']

veto_check:                      # 否决项快检（plot-review.md §3）；hit: true 必须写 note；边界情形 hit: false 但 note 注明（§3.1）
  - { id: V1, hit: false, note: '' }
  - { id: V2, hit: false, note: '' }
  - { id: V3, hit: false, note: '边界情形：主冲突已解、断粮副线悬空，按 warn 记入 A3' }
  - { id: V4, hit: false, note: '' }
  - { id: V5, hit: false, note: '' }
  - { id: V6, hit: false, note: '' }

plot_review:
  - { item: 题眼兑现, status: ok,   evidence: "…" }
  - { item: 伏笔回收, status: warn, evidence: "原文 2 处伏笔，只回应 1 处（旧围巾未回收）" }
  - { item: 转变台阶数, status: ok, level: 3 }
  - { item: 两段接缝, status: ok,   note: "P1 停在门口，P2 写推门，构成台阶" }
  - { item: 人称与视角一致性, status: ok, note: "第三人称全程一致" }
  - { item: 主题升华落点, status: warn, note: '落在 This told me that… 式总结（A5 与 D2 取高者扣一次）' }

model_essay_check:               # 升格范文自查（plot-review.md §9，v1.3 新增；报告板块 8 有升格范文时必填）
  follows_student_plot: true     # 顺着学生情节，未另起故事
  foreshadow_recovered: true     # 档案⑤伏笔清单逐条打钩，全部回收（优先逆转式/一箭多雕式）
  motivation_grounded: true      # 关键人物的关键行为有动机交代
  imagery_closed: true           # 结尾意象与开头闭环
  note: ''                       # 任一钩 false 时必须写清哪条没过

needs_human_review: []   # 两轮差 >4｜疑雷同｜base 10–19｜价值导向｜OCR 存疑｜词数贴 H1 红线（130–139，手写誊录误差可能跨线）
```

> `diff > 4` 时 **禁止**写 `final_total`，改记为：`final_total: null`、`needs_human_review: ["两轮差值 >4"]`，
> 并把两轮的分歧点原文摘录给教师。

---

## B. 人读版：十一板块（顺序固定）

| # | 板块 | 必须包含什么 | 常见不合格写法 |
|---|---|---|---|
| 1 | **总览卡** | 总分／档位／置信度 ＋ **一句话总评**（不夸不踩，指出方向） | "整体较好，继续努力" |
| 2 | **四维得分表** | A／B／C 各项得分 ＋ 一句"好在哪、改哪" ＋ 每维一条 `next_step`；D 的调节值与触发条款单列 | 只有总分没有分项 |
| 3 | **情节审查** | 先给原文情节档案（七栏要点）与否决项快检 V1—V6 结果，再给六项 ok／warn／fail 三态 ＋ 证据摘录（学生原句）；判据见 plot-review.md | 只给状态不录证据；或跳过档案直接下结论 |
| 4 | **写作亮点** | 从**学生原文**挑句，说明好在哪、能迁移到什么场景 | "用词丰富，句式多样" |
| 5 | **待改进总括** | 按维度归类，每条挂`type`（见 error-taxonomy）与错误编号 | 罗列十条互不相干的零散意见 |
| 6 | **逐句修改建议** | 原句 → 改句 → 类型（语法/用词/文体/衔接） → 理由 | 只写"此句有误" |
| 7 | **三档表达升级** | 基础版（只改错、保原词）／进阶版（换中式表达、补一处亮点）／地道版（上倒装／虚拟／分词），**三列并列**，各自标词数 | 只给一版"满分范文" |
| 8 | **个性化升格范文** | **顺着学生的情节改**，并列出"保留了你的什么"（≥3 条）；**交付前过四钩自查**（顺情节／伏笔全回收／动机有据／意象闭环，见 plot-review.md §9）并写入评分卡 `model_essay_check` | 另写一个新故事；范文漏回收伏笔、漏写动机（暴风雪实战教训） |
| 9 | **针对性练习** | 能力点必须**来自本篇诊断**，附自检清单 | 通用"多背单词" |
| 10 | **提升计划** | 动作＋频次＋数量＋周期＋够得着的目标分 | "努力提高" |
| 11 | **需人工复核项** | 显式列出并说明为什么 | 空着 |

---

## C. 四条填写口径

1. **证据必须照录学生原句**（含其错拼），并在其后补一句"改法"——不许把改后的句子冒充学生写的。
2. **`next_step` 不许空**，且必须是**下一次动笔就能做**的动作（"把 P1 停在哪句话之前先想好"这类）。
3. **亮点 ≥3 条**（除非确无可取，那时直说"本篇暂无可作示范的句子"，然后让他看第 7 板块的基础版）。
4. **分数必须与评分内核对齐**：板块 2 的分项加起来等于 `base`，`base + D − penalty` 等于 `total`。

---

## D. 自检（`scripts/check_report.py` 会查）

```bash
PY=python
$PY "C:/Users/Lenovo/.workbuddy/skills/SunSanwu-continuation-grading/scripts/check_report.py" 评分卡.yaml [报告.md]
```

查七件事：① 四项 `max` 配额合计 == A9／B6／C10；② 每条的 `evidence`／`reason`／`next_step` 非空；
③ `base == A+B+C`、`total == clamp(base+D−penalty, 0, 25)`、**`run_X` 总分＝分项之和**；④ `diff` 与 `final_total` 算法正确且
`diff > 4` 必须进 `needs_human_review`；⑤ base ∈ [10,19] 时 `confidence ∈ {medium, low}`；
⑥ 跨档时 `cross_band_trigger` 非空；⑦ 给了 md 时，十一板块标题齐全、缺一个就报。
另有两条 WARN 级（不 FAIL）：⑧ v1.1+ 评分卡缺 `plot_dossier`／`veto_check` 前置块时提醒；⑨ 否决项 hit: true 而 note 为空时提醒。
v1.3 再加第⑩条 WARN 级：给了 md 且报告含升格范文板块，而评分卡缺 `model_essay_check` 或有钩为 false 且 note 为空时提醒（升格范文先过自查再交付）。
全绿打印 `PASS`，否则逐条列出 `FAIL` 行。
