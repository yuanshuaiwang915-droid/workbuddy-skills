# 验收记录（qa-report）· 金华市卓越联盟12月阶段性联考 高二英语讲评课件

- 制作日期：2026-09-21
- 模板：english-exam-studio 1.7.5-vocab.4（`assets/lesson.html`，SHA256 校验为 exact）
- 制作范围：**阅读理解 A—D（21—35）、七选五（36—40）、完形填空（41—55）、语法填空（56—65），共 45 题 / 7 章**。
  第 1—20 题（听力）与第 66—67 题（应用文、读后续写）按用户选择**不在本次范围**，不是缺项。
- 产物：`金华卓越联盟高二12月联考—英语所选板块.html`（9,109,167 字节，单文件离线）+ `index.html` 兼容副本
- 档案：`exam.json`、`lesson-entry.json`、`answer-audit.json`、`build-report.json`、`dictionary-coverage.json`、
  `dictionary-source.json`、`ECDICT-LICENSE.txt`、`使用说明.txt`

---

## 一、原件与台账（source-ledger.json）

| 角色 | 文件 | SHA256（前 16 位） |
|---|---|---|
| paper（原卷） | work/sources/原卷版.docx | 见 source-ledger.json |
| answers（答案原件） | work/sources/解析版.docx | 见 source-ledger.json |

- 台账由 `work/base.json` 生成，而 base.json 由解析版 docx 的块序列**机械提取**，不经成品回填；逐段对照原卷，
  保留真实段落边界，未合段、未把解析文字混入原文，未改写题干与选项。
- 台账章节顺序与课件一致：A、B、C、D、S、E、G；题号严格递增 21→65。

### 发现并修正的原件提取问题
1. **第 22 题选项串位（已修）**：自动切分时把选项 D 里的 `IPSC week 2026.` 在 `…IPSC|week` 处误切，
   导致 C 项被覆盖成 `week 2026.`、D 项被截成 `…during the IPS`。已改为「仅在字母+句点处切分」，
   复核后 C、D 恢复为 `Make payment no later than 24 November 2025.` / `Submit the registration form during the IPSC week 2026.`，
   受影响的 A 节讲解表述同步改回正常选项含义。
2. 全卷 45 题的 60 个选项经启发式体检（小写开头＝完形单词选项属正常、过短、疑似截断），无其余异常。

## 二、答案链

- 标准答案全部取自**解析版 docx 的【答案】区**，逐题机器提取，非人工录入：21—55 为选项字母，56—65 为语法填空词形。
- **交叉校验**：技能自带 `scripts/answers.py` 独立提取同一声明原件，21—55 共 35 题**逐题一致，零冲突**；
  该脚本只识别 A—H 字母，跳过 56—65 词形答案，由本项目提取补足并与原件逐条对照。
- `quality_gate` 的 `answer_key_missing / answer_key_mismatch` 均为 0；`answer_audit.blocking` 为 **0**。

## 三、三重校验（构建期）

| 校验 | 结果 |
|---|---|
| `build.validate` 结构校验 | `structural_checks_passed` |
| `validate_features` 功能内容校验（full 档） | `passed`（7 节 quick_words / vocabulary / sentences / structure / writing_bank 齐全，逐段译文齐备） |
| `teaching_gate` 教学增强校验 | `passed` — 词句标注 53 处、逐题对照表 111 条、长难句 14 句、七选五双向衔接卡 5 张 |
| 篇章精读导图校验 | `passed` — 7 节全覆盖，52 个逐段节点，无重复锚点、无雷同大意 |
| `quality_gate` 来源保真 | `automated_checks_passed`，**0 error / 0 warning** |
| 模板一致性 | `exact`（对 assets/lesson.html 精确匹配，未改模板） |

## 四、答案审计待核项（answer_audit.review，13 项，逐项已结合原件判断）

### A. `evidence_option_low_overlap`（8 项，均为「概括／指代型」正确答案，非错误）
启发式要求正确选项与证据句有共同实词；下列题的答案靠**概括或逻辑关系**得出，字面本就不重叠：

| 题 | 答案 | 复核结论 |
|---|---|---|
| 23 | A The benefits of the event | 末段 WHAT TO EXPECT 四条全是好处，答案是这四条的概括 |
| 24 | A Give some warnings | 原文 `told me something important` + “Never get in a red-and-gold cab…” 属告诫，选项用 warnings 概括 |
| 28 | A To present the super power of AI | 前两段列举名家愿景，正是呈现 AI 的强大能力；与原件答案一致 |
| 30 | B By giving some examples | 四、五段举 Pressey / Skinner / MOOCs 三例，字面是专名 |
| 33 | B Turning waste into treasure | 原文 `left over that they can’t use` + `this is exactly what Mati Carbon needs` 表达变废为宝 |
| 34 | A It’s highly effective | 用 25% / 70% 增产数据支撑「效果显著」 |
| 36 | B They won’t view a setback as a failure | 依据空前句与空后 `Instead` 的反指关系，字面词落在相邻句 |
| 40 | A If you are striving to achieve a goal | 空处为条件状语从句，靠句法位置与后文主句判定 |

> 结论：8 项均为启发式的字面重合假设不适用，**答案与证据本身无误**，无需修改。

### B. `ledger_stem_drift`（5 项，36—40）
原卷七选五**没有独立题干**（只有空位与 A—G 选项），因此独立台账中不含 stem；课件按模板要求为每空补写
中文位置说明（如「段中填空 · 转折反指（Instead）与语义递进」）作为题干。两者比对必然不同，属**预期差异**，非数据错误。

## 五、离线词典覆盖

- 页内词库 31,936 条；本卷词形 969 个，已覆盖 **953**，未覆盖 16 个。
- 未覆盖的 16 个**全部为专名或复合构词**：`openai`、`moocs`、`xprize`、`ipsc`、`karpathy`、`andreessen`、
  `coursera`、`dweck`、`meizhen`、`ai-fueled`、`web-based`、`red-and-gold`、`sister-in-law-to-be`、`year-old`、
  `million-strong`、`day-april`。**无普通词缺释义**，符合「不宣称所有词都可查」的口径。

## 六、浏览器课堂回归（Chromium 实机，1600×900 + 1920 / 1366 / 390）

**46 项检查全部通过（PASS 46 / FAIL 0）**，截图 33 张存 `browser/shots/`，明细见 `browser/regression.json`。
覆盖的关键行为：

- 初始状态：7 章齐全、初始仅显示第 1 章、无弹窗；四个板块按钮与「选择篇目」「直接跳到题目」切换正常。
- 逐题讲评：点选项写入选择态（`aria-pressed`）；「答案与解析」揭示参考答案、解题三步与**同义替换与信息对照表**；
  题干关键词点击后原文出现 24 处定位高亮；「重做本题」只清本题，其他题卡不受影响。
- 完形：点选后显示**四项词义／辨析表**（该表 15 题全覆盖）；选项划除按钮 60 个可用。
- 七选五：5 张题卡 + 5 处空位 + 共享选项中文对照 42 处；每题中文位置关系提示齐全；
  10 组 `logic_links` 说明已进入 DOM（默认随「显示线索」开关收起，属模板设计的显性提示默认关闭）。
- 语法填空：`答案直填` 默认开启（10 空直接显示答案）；关闭后空位回到 `____` 且**不泄漏答案**；
  点空位打开「答案 · 考点精讲（含 2 道同考点单句）」。
- 速对答案：弹窗 1568×864 **铺满且内部零滚动**，含 `A－/A＋` 手动缩放、「全部／按板块」、「遮住答案」可切换。
- 词汇积累：三类计数齐全（**阅读高频词 18 · 熟词生义 8 · 词组 10，共 36 条**）；教师版／学生版／检测版、
  复制／导出／打印齐备；另有「显示全部候选」可回看候选 39 条。
- 划选标句：真实拖拽后 `#v10Selection` 浮层出现（350×132），含查词/朗读、记一笔、**高亮／下划线／波浪线**与四色选择。
- 查词：点词出现紧凑释义卡片，带音标、3500/核心688 词表归属与「朗读☆积累详查」入口。
- 批注：五档模式齐全（浏览／红笔／箭头／矩形／圆圈）+ 撤销（Ctrl+Z）+ 清空本节（Alt+Backspace）+ 「随课堂记录保存」。
- 主题与自适应：6 套主题可切换并**刷新后保持**；1920 / 1366 / 390 三种宽度**均无横向溢出**。
- 课堂记录：可导出（`课堂记录-金华市卓越联盟12月联考 · 高二英语.json`，version 5，含 `openAnswers` 与选择记录）；
  **刷新后选择态与已展开答案恢复**；localStorage 键为 `exam-classroom-v5-<卷名>`。
- 打印样式存在（24 条 print 规则）；控制台**无 JS 运行错误**。

## 七、未完成 / 未验证项（如实记录）

1. **听力（1—20）与应用文、读后续写（66—67）**：按用户选择未纳入本次范围，课件不包含这些章节，也不含听力音频。
2. **未做真实课堂试讲**：以上为自动化与人工核对结果，不能替代教师在班级投影环境下的实际试讲。
3. **词典在线扩展未实测**：本课件核心查词为页内离线词库（断网可用）；模板的在线词典双源（Wiktionary / Free Dictionary API）
   未在联网环境实测，离线环境下不影响核心使用。
4. **语音朗读**：走浏览器自带语音，是否具备英语声库取决于具体电脑与浏览器，未逐机验证。
5. 七选五 `logic_links` 的显性「显示线索」开关为模板默认关闭，教师需在课堂上手动打开；本轮只验证了数据进 DOM。

## 八、原件瑕疵（讲评时可口头说明，课件未改动原卷）

1. 第 22 题 C、D 两个选项的日期**互相错位**：`24 November 2025` 是预报名表截止日，缴费截止期是 `the end of the IPSC week 2026`；
   课件按原文呈现，并在易错点与干扰项分析中讲清这一陷阱。
2. 阅读 B 篇原文 `My mother and me needed to get to the wedding` 中，主语按语法应为 `My mother and I`。
3. 原件第 23、25、31、35 题解析尾部混入了下一篇的正文或解析（提取串文）；课件只取该题自身的解析部分。
4. 完形第 41 题原文 `{{41}}that` 缺空格、第 43/46 题句末多余空格，属原件排版；课件按原文呈现。
