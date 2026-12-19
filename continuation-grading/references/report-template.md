# 批改报告输出模板

> 对应 rubric-25.md §7。输出两份：人读版 Markdown（11 板块）+ YAML 结构化版（供班级诊断汇总）。

---

## 一、YAML 结构化版骨架

填写纪律：
- 所有 `evidence` / `source_evidence` 必须**摘录原句**，不得概括。
- `next_step` 不许空。
- 数值字段不得留 0 占位（0 分也要有理由）。

```yaml
meta:
  student_id: ""
  source_type: read_continuation      # 固定
  rubric_version: "v1.0"
  word_count: 0                        # 实际统计，段首句不计入
  input_complete: true                 # 原文+两个段首句+关键词是否齐全；缺失则拒绝评分并说明

scoring:
  run_1: { A: 0, B: 0, C: 0, base: 0, D: 0, penalty: 0, total: 0 }
  run_2: { A: 0, B: 0, C: 0, base: 0, D: 0, penalty: 0, total: 0 }
  diff: 0
  final_total: 0
  band: 第五档|第四档|第三档|第二档|第一档
  confidence: high|medium|low          # 10–19 分区间强制 medium|low
  cross_band_trigger: []               # D 或 penalty 造成跨档时逐条列条款编号

dimensions:
  A_content:                            # 9 分，A1–A5
    items:
      - id: A1
        score: 0
        max: 2
        evidence: []                    # 续写原句
        source_evidence: []             # 原文对应句
        reason: ""
        next_step: ""
      # A2 / A3 / A4 / A5 同构
    subtotal: 0
    next_step: ""
  B_structure:                          # 6 分，B1–B4
    items: []                           # B1–B4 同构
    subtotal: 0
    scene_table: []                     # 每个 Scene：地点/时间 + 发生了什么 + 与下一 Scene 的连接方式
    next_step: ""
  C_language:                           # 10 分，C1–C5
    items: []                           # C1–C5 同构
    error_inventory:                    # 按类型归类，不得只给总数，每类至少一例
      - { type: 时态, count: 0, samples: [] }
      - { type: 搭配, count: 0, samples: [] }
      - { type: 悬垂分词, count: 0, samples: [] }
    sentence_patterns_hit: []           # 命中句式编号列表，见 sentence-patterns.md
    subtotal: 0
    next_step: ""
  D_literacy:
    level: 优秀|良好|合格|不足|缺失
    adjustment: +2|+1|0|-1|-2
    triggers: []                        # 逐条列 D1–D4
    culture_applicable: true|false      # false 时 D3 豁免

plot_review:                            # 情节六项（ok|warn|fail + 证据）
  - { item: 题眼兑现, status: "", evidence: "" }
  - { item: 伏笔回收, status: "", evidence: "" }
  - { item: 转变台阶数, status: "", level: 0 }
  - { item: 两段接缝, status: "", note: "" }
  - { item: 人称与视角一致性, status: "", note: "" }
  - { item: 主题升华落点, status: "", note: "" }

paragraph_comments:
  - paragraph: P1
    function: ""                        # 这一段承担什么叙事功能
    highlights: []                      # 摘自学生原句
    issues: []
    rewrite_focus: ""
  - paragraph: P2
    function: ""
    highlights: []
    issues: []
    rewrite_focus: ""

highlights:
  - { sentence: "", why_good: "", transferable_to: "" }

sentence_corrections:
  - { original: "", corrected: "", type: 语法|用词|文体|衔接, reason: "" }

three_tier_upgrade:
  - { tier: 基础版, text: "", note: "只改错、保留原词" }
  - { tier: 进阶版, text: "", note: "换掉中式表达、补一处亮点" }
  - { tier: 地道版, text: "", note: "上倒装/虚拟/分词" }

personalized_model:
  text: ""                              # 顺着学生自己的情节改
  preserved_from_student: []

action_plan:
  - { action: "", frequency: "", target_score: 0, weeks: 0 }
  target_band: ""

targeted_practice:
  - { ability_point: "", task: "", self_check: [] }

needs_human_review: []
  # 触发：两轮差值>4；怀疑雷同/抄袭；10–19分区间；
  #       价值导向需教师把关；OCR 存疑；事实性存疑。无则写"无"
```

---

## 二、人读版 Markdown 模板（11 板块）

```markdown
# 读后续写批改报告 · {学生标识}

> 评分标准：rubric-25 v1.0（25 分五档制） ｜ 批改日期：{YYYY-MM-DD}

## 1. 总览卡

| 项目 | 结果 |
| --- | --- |
| 总分 | **{final_total} / 25** |
| 档位 | 第{X}档 |
| 置信度 | {high / medium / low} |
| 正文词数 | {word_count}（已扣除段首句 {N} 词） |

**一句话总评**：{不夸不踩，直接指出方向}

{若 confidence 为 medium/low，此处说明：主因是两轮评分差值较大 / 分数落在评分分歧最大的 10–19 分区间，建议教师重点抽查。}

## 2. 四维得分表

| 维度 | 得分 | 好在哪 | 改哪 | 下一步（必填） |
| --- | --- | --- | --- | --- |
| A 内容质量与逻辑连贯 | {x}/9 | | | |
| B 篇章结构与连贯性 | {x}/6 | | | |
| C 语言表达与语法词汇 | {x}/10 | | | |
| D 思维品质与文化意识 | {±x}（调节） | | | |

**双轮评分**：run_1 = {…} ｜ run_2 = {…} ｜ 差值 = {…} ｜ {取均 / 转人工复核，说明依据}

{若发生跨档，逐条列出：D 调节 +{x}（触发 §5.3 …）、硬伤扣分 H…（§6）导致从 X 档跨入 Y 档。}

## 3. 情节审查六项

| 审查项 | 状态 | 证据摘录 |
| --- | --- | --- |
| 题眼兑现 | ok/warn/fail | |
| 伏笔回收 | ok/warn/fail | |
| 转变台阶数 | {n} 级 | |
| 两段接缝 | 台阶/重复/断裂 | P1 末句「…」+ P2 段首句「…」 |
| 人称与视角一致性 | ok/warn/fail | |
| 主题升华落点 | ok/warn/fail | |

## 4. 写作亮点

- **原句**：「{学生原句}」→ 好在哪：{…}；可迁移到：{…}
- {仅夸真写对的；无可夸则直说"本篇暂未发现可迁移的亮点，请先看第 7 节基础版改写"。}

## 5. 待改进总括

按维度归类：
- **A 内容**：{…}
- **B 结构**：{…}
- **C 语言**：{…}
- **D 素养**：{…}

## 6. 逐句修改建议

| 原句 | 改句 | 类型 | 理由 |
| --- | --- | --- | --- |
| | | 语法/用词/文体/衔接 | |

## 7. 三档表达升级

| 基础版（只改错、保留原词） | 进阶版（换掉中式表达、补一处亮点） | 地道版（上倒装/虚拟/分词） |
| --- | --- | --- |
| | | |

## 8. 个性化升格范文

{顺着学生自己的情节改，不换故事。}

**保留了你的**：{列出保留的学生自己的情节/句子/设计}

## 9. 针对性练习

能力点必须来自本文诊断：

| 能力点 | 任务 | 自检清单 |
| --- | --- | --- |
| | | |

## 10. 提升计划

| 动作 | 频率 | 数量 | 周期 | 目标分 |
| --- | --- | --- | --- | --- |
| | | | | |

目标档位：第{X}档

## 11. 需人工复核项

- {逐条列出并说明原因；无则写"无"}
```

---

## 三、交付纪律

1. 扣分必须落到点并配改进方向，禁止"语言较差 −3"式批语。
2. 亮点只夸真写对的。
3. 解析失败宁可重跑，不给假分数。
4. 输出文件落 `<工作区>/output/`，文件名带批次前缀，绝不覆盖已有批次。
