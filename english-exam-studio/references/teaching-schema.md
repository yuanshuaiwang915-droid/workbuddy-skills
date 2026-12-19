# 教学增强字段（1.4.0）

在原有 exam.json 字段之外新增；保留原文、题干、选项、答案和完整解析。选择规则见 `teaching-design.md`。以下只是数据结构示意，不是替代完整试卷的数据。

顶层 `teaching_edition` 包含 `version`（如 `1.4.0-teaching.1`）、`basis`（本次来源与改动范围）和可选日期。启用后，构建校验要求阅读、七选五、完形、语法具有以下字段。新卷完整档默认启用；旧卷未迁移时明确报告 legacy，不声称已有增强内容。

## 章节

```json
{
  "teaching_overview": {
    "genre": "说明文",
    "topic": "科技与生活",
    "flow": [{"label": "提出问题", "paragraph_id": "C-p1"}],
    "methods": "通过对比两个场景，说明技术带来的变化。"
  },
  "teaching_marks": [{
    "paragraph_id": "C-p2",
    "quote": "survey",
    "kind": "word",
    "meaning": "勘察；调查",
    "why": "此处指调查森林状况。"
  }]
}
```

`flow` 按文本推进排列，节点关联真实段落。`teaching_marks` 可为空数组；不要凑数量。`kind` 仅支持 `word / phrase / sentence`。一个段落内的选取范围应不重叠；同段重复词应改用更明确的连续短语，避免 indexOf 定位歧义。

Word把空位提取为普通数字时可补 `display_gaps`，例如 `[{"paragraph_id":"S-p1","quote":"36","qid":"36"}]`。quote必须在该段仅出现一次，qid必须属于本节；不能覆盖原有 `{{36}}`。不要在试卷正文写入答案后冒充原文。

## 题目

```json
{
  "teaching": {
    "type": "细节理解 · 共同点",
    "abilities": ["跨段检索", "共同点归纳", "同义转换"],
    "keywords": ["Book One", "Book Two", "have in common"],
    "keyword_evidence": [0, 1, 0],
    "summary": "两本书都提供有趣的实例。",
    "comparison": [{
      "expression": "fun examples",
      "paragraph_id": "A-p2",
      "quote": "interesting real-life examples",
      "meaning": "interesting 与 fun 在这里表达相近意思。"
    }]
  }
}
```

- keywords 是题干中的完整连续子串，不得改写；不重叠。同一关键词在题干多次出现时使用更明确的较长短语。
- keyword_evidence 与 keywords 等长，零起始索引，指向本题原有 evidence。省略时点击都指向第一条依据。
- comparison 每行的 quote 是 paragraph_id 对应原文的连续子串；expression 是待比较的选项文字、表达或明确标示的教学概括；meaning 解释两者关系。
- summary 默认一到两句，重要限定与争议可适当增加。完整分析仍保留在原 analysis、solve_steps 等字段。
- 七选五新增 `label`：例如“段中填空 · 指代与递进”。原有 stem 不改。
- 完形新增 `glosses` 与 `option_reasons` 两个对象，键必须与该题 options 完全一致。例如 `{"A":"温暖","B":"距离","C":"和谐","D":"信任"}`；每项理由分别描述该选项。
- 有争议时新增 `caveat`，简述参考答案和不能强行排除的原因；不得仅把争议藏在完整解析。
- 听力沿用现有已核对的转写、证据和讲评；无可靠转写时不为填新字段而杜撰。写作保留原有任务和完整教学材料。

新增字段随“导出可编辑内容”输出。课堂状态保存在 `ui.teaching`，包含词句显示开关、单题依据展开状态、七选五作答区展开状态；课堂记录导入时需保留这些字段。

## 三步拆句字段（1.6）

`sentence_selection`、`sentences`、`close_reading_sentences`及层次字段见[sentence-teaching.md](sentence-teaching.md)。两个入口使用同一精选数据，允许审阅后零句，不按固定数量截断。

## 七选五逻辑字段（1.7）

`seven_logic_version`与`teaching.seven_logic`的两侧引文、候选项说明及信号词语境字段见[seven-logic.md](seven-logic.md)。引文逐字匹配原文或指定选项，所有选项均需当前空位的具体辨析。


篇章精读的大意与导图使用独立字段，见[全文大意与逐段导图](reading-map.md)。顶部流程与structure不能替代reading_overview和paragraph_analysis；每个节点须有对应内容和逻辑作用。
