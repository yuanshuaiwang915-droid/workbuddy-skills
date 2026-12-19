# 教学增强数据填写规范（english-exam-studio 1.7.5 · 完整档）

你要为**一节**试卷内容编写教学增强数据。最终 exam.json 由程序拼装：原文段落、题干、选项、标准答案
由程序从 `work/base.json` 逐字注入，**你只写教学增强字段**。你写的任何 `quote` 都必须是原文段落的
**逐字连续子串**（连弯引号 ’ “ ”、破折号 — 都要一致）。写之前先读 `work/base.json` 里你负责的那一节。

## 0. 输出

在 `E:\workbuddys\试卷讲评\金华卓越联盟高二12月月考\work\enrich\<SID>.json` 写一个 JSON 对象：

```json
{
  "section": { "...节级字段..." },
  "translations": { "A-p1": "中文译文", "A-p2": "中文译文" },
  "questions": { "21": { "...逐题字段..." }, "22": { } }
}
```

- `translations`：本节**每一个正文段落**都要有中文译文（标题段也要）。
- `questions` 的键是题号字符串；题目骨架不要复制。
- 空位在原文里是 `{{41}}` 这种双花括号形式，引用时照抄，不要写成 `____41____`。

## 1. 节级字段 section

### 1.1 teaching_overview（必填）
```json
{"genre":"体裁 · 细分体裁","topic":"话题",
 "methods":"写作手法与结构，以及各层如何推进（2—4 句，必须针对本篇具体内容，不得套模板）",
 "flow":[{"label":"节点短语","paragraph_id":"A-p3"}]}
```
`flow` 3—6 个节点，概括全文推进；`paragraph_id` 必须是本节真实段落 id。

### 1.2 reading_strategy（必填，字符串）
本篇读文策略：先看什么、按什么顺序定位、哪类题回哪一段。按本篇体裁给具体路径，不写通用套话。

### 1.3 reading_overview（必填）
`{"gist":"全文大意（3—5 句，讲清内容与结论）","logic":"行文逻辑（2—3 句，怎么展开的）"}`

### 1.4 paragraph_analysis（必填，数组）
`[{"paragraph_id":"A-p1","title":"该段作用短语","summary":"该段大意","link":"与上下段的衔接关系"}]`
**每个正文段落一个节点**，段落 id 不得重复使用，各节点 summary 不得雷同。

### 1.5 structure（必填，非空数组）
`[{"title":"部分标题","paragraph_ids":["A-p2","A-p3"],"analysis":"这部分的具体内容与推进作用（不少于 30 字；各条不能只换标题套同一句解释）"}]`

### 1.6 teaching_marks（必填，可为空数组，建议 4—8 条）
`[{"paragraph_id":"A-p3","quote":"free-of-charge","kind":"word|phrase|sentence","meaning":"本语境义","why":"为什么值得标注（服务哪个题/哪个难点）"}]`
- `quote` 在该段落里必须**只出现一次**；同段内各标注位置不得重叠（不要同时标 `make ends meet` 和 `make`）。

### 1.7 sentences + close_reading_sentences + sentence_selection（必填）
`sentence_selection`：
```json
{"reviewed":true,"reason":"本轮逐句筛过、确认选句理由的说明","policy":"选句标准：同时满足答题关联与真实结构障碍，不按长度凑数"}
```
`sentences` 与 `close_reading_sentences` 必须是**完全相同的数组**（各写一份，内容一致）。每句：
```json
{"quote":"原文中逐字的完整句子","paragraph_id":"A-p7","difficulty":"结构难点",
 "teaching_prompt":"课堂追问（一问）","backbone":"去掉修饰后的主干",
 "chunks":"按成分切分说明","logic":"该句在篇章中的作用",
 "answer_connection":"与哪个题号、什么答题判断相连","translation":"中文翻译",
 "question_ids":["21"],
 "expansions":[{"quote":"句中的片段（必须是被拆解原句的子串）","target":"被拆解对象","role":"成分角色","explanation":"意义与作用"}],
 "imitation":{"prompt":"仿写提示","chinese":"一句完整的中文题目（不得用泛化句）","frame":"英文句式支架","example":"参考英文","check":"自查标准"}}
```
- 每句 `expansions` 至少 2 条；`question_ids` 必须是本节真实题号。
- 每节 1—3 句即可。`imitation` 可省略。

### 1.8 quick_words（必填，非空数组，8—15 条）
`[{"word":"实际词形（必须逐字出现在该段）","lemma":"原形","meaning":"中文释义","note":"一句提示","paragraph_id":"C-p5"}]`
`occurrences` 由程序统计，不必写。

### 1.9 vocabulary（必填，非空数组，3—6 条）
```json
[{"word":"逐字出现在该段的词或短语","meaning":"词性 + 中文释义","paragraph_id":"C-p5",
  "quote":"该段逐字原句","context":"本语境义说明","collocations":"常见搭配",
  "distinguish":"易混辨析","question_ids":["28"],"teaching_prompt":"课堂追问","transfer":"迁移例句"}]
```

### 1.10 writing_bank（必填，非空数组，3—5 条）
```json
[{"paragraph_id":"E-p5","quote":"原文逐字子串（可含 {{53}}）","category":"动作与情绪",
  "why":"表达效果","frame":"可复用句式","scene":"适用写作情境",
  "example":"教学改写（注明为改写）","check":"学生自查标准"}]
```

### 1.11 仅七选五（S）节：shared_options_zh（必填）
`{"A":"……","B":"……","C":"……","D":"……","E":"……","F":"……","G":"……"}` 七个共享选项的中文。

## 2. 逐题字段 questions

**别漏 `analysis`（2026-09-23 实测：一排 4 个子代理全被它拦下）。** `merge_exam.py` 只把子代理
写的字段并进成品，**不会**替你生成 `analysis`；而 `build.validate` 要求每题都有非空解析文本，
缺了直接报 `L6/6: Missing explanation`。所以下面那组结构化字段之外，每题还要写一段 60—150 字的
`analysis`（中文：答案是什么、依据落在哪句、干扰项为什么错），它显示在「答案与解析」面板里。

每题必给：
```json
{
 "question_type":"具体题型（如 细节理解 · 时间信息／推理判断 · 例证意图／完形 · 动词辨析／语法填空 · 定语从句）",
 "type_note":"题型判断依据",
 "solve_steps":["步骤1","步骤2","步骤3"],
 "pitfall":"本题易错提醒",
 "evidence":[{"paragraph_id":"C-p1","quote":"原文逐字子串"}],
 "distractors":{"A":"…","B":"…","C":"…","D":"…"},
 "strategy":"方法迁移：这类题以后怎么做",
 "stem_zh":"题干中文",
 "options_zh":{"A":"…","B":"…","C":"…","D":"…"},
 "teaching":{
   "type":"题型短语",
   "summary":"一句核心判断 + 简述（要含答案）",
   "abilities":["能力标签1","能力标签2"],
   "keywords":["题干里的定位词"],
   "keyword_evidence":[0],
   "comparison":[{"paragraph_id":"C-p1","quote":"原文逐字子串","expression":"选项表达",
                  "meaning":"对应关系（同义替换／概括／因果／范围限制）"}]
 }
}
```
- `solve_steps` 至少 3 步，紧扣题干与原文。
- `distractors` 必须覆盖**除正确答案外的每一个选项**。
- `teaching.keywords` 必须**逐字出现在题干**中，彼此不重叠；`keyword_evidence` 与 keywords 等长，值指向 `evidence` 的下标。
- `teaching.comparison` 每条 `quote` 必须是真实原文子串。
- **阅读 A/B/C/D 题**：`keywords` 非空、`comparison` 非空。
- **七选五 S 题**：额外必填顶层 `"stem"`（中文空位位置说明，如“段中填空：首段“一开始会觉得无从下手”与下文的“找机会／了解任务”之间”）、`teaching.label`（中文关系提示，如“段中填空 · 指代与递进”）、顶层 `logic_links`，以及 `teaching.seven_logic`（见 2.1）。
- **完形 E 题**：`teaching` 内必须有 `glosses` 与 `option_reasons`，两者的键都必须**正好是 A/B/C/D**；`glosses` 是选项中文简释，`option_reasons` 写各选项在本空适用或不适用原因（不要四项抄同一段话）。
- **语法 G 题**：额外必填顶层 `knowledge`（title/rule/explanation/example 四项齐全）与 `single_drills`（见 2.2）。

### 2.1 七选五 seven_logic（每题必填，放在 `teaching` 内）
```json
"seven_logic":{
 "position":"空位位置（段首／段中／段尾 + 总起／承接／总结）",
 "boundary":"空前空后各是什么内容",
 "relation":"衔接关系（指代／复现／递进／转折／概括）",
 "check":"把选项放回去后怎么复核",
 "before":[{"paragraph_id":"S-p1","quote":"空前原文逐字子串","note":"这句怎么制约答案"}],
 "after":[{"paragraph_id":"S-p2","quote":"空后原文逐字子串","note":"这句怎么制约答案"}],
 "option_checks":{"A":"对当前空的判定","B":"…","C":"…","D":"…","E":"…","F":"…","G":"…"},
 "signals":[{"paragraph_id":"S-p1","text":"标志词（逐字出现在该段）",
             "category":"contrast|cause|addition|example|restate|time|summary|concession|condition|stance|cohesion",
             "note":"它在本题的实际作用","scope":"作用范围"}]
}
```
- `before`/`after` 至少一侧有内容；`option_checks` 必须覆盖 A—G 全部 7 项；`signals` 可为空数组。

### 2.2 single_drills（语法 G 题，固定 2 条）
```json
[{"sentence":"He ___ (commit) himself to the cause ever since 2010.","answer":"has committed",
  "point":"考点","explanation":"判定依据"}]
```
空位用连续下划线 `___`；两句要覆盖“有提示词”“无提示词”两类考法；属教师编写的同考点迁移练习，不得冒充原题。
另可另给 `logic_links` 之外的字段；语法题不需要 logic_links。

## 3. 引用纪律（最容易被校验拦下）
- 所有 `quote` 必须与原文**逐字**一致；直接从 `work/base.json` 复制，不要凭记忆手打。
- `paragraph_id` 必须属于本节。
- `teaching_marks` 的 quote 在该段必须唯一出现。
- `teaching.keywords` 必须逐字出现在题干中。

## 4. 自检（必做）
在 `E:\workbuddys\试卷讲评\金华卓越联盟高二12月月考` 目录下运行：

```
"C:\Users\hyjhs\.workbuddy\binaries\python\envs\default\Scripts\python.exe" check_section.py <SID>
```

必须看到 `RESULT: ALL_PASS`（三重校验：结构、功能内容、教学增强）。有 FAIL 就按报错改数据后重跑，
直到 ALL_PASS。**注意：不要修改 `merge_exam.py`、`check_section.py`、`work/base.json` 或其他节的数据。**


---

# 附录：听力节（kind=listening）的填写差异（2026-09-23 实做）

一节听力材料 = 一个 Text（第一节一段短对话，第二节一段对话/独白），派发任务时一节点一个子代理。

## 节级字段（听力不需要的别硬填）
- **要填**：`teaching_overview`（genre 如「听力 · 第一节短对话（一题一问）」、topic、methods 写本篇的设题手法与干扰项造法、flow 每个话轮一个节点）、
  `reading_strategy`（**听文策略**：听前抓什么、听时盯哪个话轮、哪类题回哪一句核）、
  `listening_focus`（给老师看的一句精听目标，**不得写出答案**）、`teaching_marks`（2—8 条）、
  `sentences`（1—3 条，进「词句 → 句子精讲」页签；不需要写 `sentence_selection`/`close_reading_sentences`）、
  `quick_words`（3—12 条，按材料长度）、`vocabulary`（2—5 条）、`blank_texts`（1—4 条）。
- **不用填**：`reading_overview`、`paragraph_analysis`、`structure`、`writing_bank`、`shared_options_zh`、
  `seven_logic` —— 听力的模板渲染里没有这些位置（`deepHTML` 只服务非听力节），填了也不显示。

## blank_texts（听力版的关键表达挖空）
```json
[{paragraph_id:L6-p2,quote:要挖掉的连续片段（必须逐字、在该段唯一出现）,
  question_ids:[6],purpose:本空对应的答案依据或同义转述训练}]
```
只给 `quote`，**不要手写 start/end**——程序会按原文算字符偏移。只挖答案依据、否定结构、
搭配整体、同义转述线索；别挖无关的人名地名，别把一个搭配拆开挖。

## 逐题字段
与阅读题同构（question_type / type_note / solve_steps≥3 / pitfall / evidence / distractors / strategy /
stem_zh / options_zh / teaching），但：
- `evidence` 的 `quote` 是**原文话轮里的逐字子串**（听力原文即各题【原文】区），
  页面按它渲染「定位依据」，程序还会按它算出「▶ 重听关键句」的时间。
- `distractors` 逐项写清「这一项在录音里是怎么被造出来的」（原词复现／时间错位／数字近音／
  把修饰语挪到另一个名词上……），这是听力讲评最有价值的部分。
- `teaching.comparison` 写「选项表达 ↔ 原文依据 ↔ 对应关系（同义概括／因果／数字换算／范围限制）」。
- **答案在原文里支撑间接的题（态度推断类）**：如实写成「据……的措辞推断」，不要编造原文没有的句子；
  实在撑不住的，在 `pitfall` 里提醒当存疑题处理，并在 qa-report 里单独列出。
