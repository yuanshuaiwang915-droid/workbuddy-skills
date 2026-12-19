# 四套外卷的同类题迁移

每题“同类题迁移”独立于答案解析；资料菜单可管理题库。原有内置节选保留，不占四套外卷名额。导入题库不改当前试卷。

用户可直接向使用本 Skill 的智能体提供1—4套Word/PDF原卷与答案；优先DOCX。网页“准备Word/PDF原卷”可将四组材料打成ZIP，再交给智能体整理。网页不运行AI，不把未解析文件称为已入库试题。旧.doc先另存.docx，扫描PDF需OCR并核对。

逐套建立独立原件台账，再生成精简exam.json。每套title/sections；每节id/kind/title/paragraphs/questions；每段id/text；每题id/stem/options/answer/answer_status/answer_source/analysis/evidence。保留整篇原文、所有选项和题面要求。听力无转写时明确范围，不编造原音；题库主要用于文本迁移，不复制主课件音频。

逐题填写transfer_type与transfer_tags，不能按相同题号匹配。例如共同点题用reading.common和“跨段检索、共同点归纳、同义转换”；指代题用reading.reference和“回指定位、行为因果”。类型如下：

- 阅读：reading.detail / reading.common / reading.reference / reading.word / reading.example / reading.purpose / reading.attitude / reading.main / reading.inference
- 七选五：seven.cohesion；完形：cloze.context
- 语法：grammar.tense / grammar.nonfinite / grammar.wordform / grammar.function
- 听力：listening.detail；写作：writing.application / writing.continuation

标签尽量统一措辞，但不得为了匹配强贴无关能力。旧课件未标细类时，网页会给“规则建议”，不能当成已核定的教研分类。

台账保留真实原卷及答案相对路径、角色、SHA256和答案位置；同一原件兼有答案可同时登记两个角色。缺答案标unresolved，推断标inferred。引用逐字匹配原文。

```text
python scripts/transfer_library.py --exam A/exam.json B/exam.json --ledger A/source-ledger.json B/source-ledger.json --out transfer-library.json
```

脚本核对来源与台账后输出题库及报告。老师点“导入已整理题库”选择返回JSON，也可多选本模板制作的HTML（仅读数据，不执行导入脚本）。完全重复跳过，同名新版先移除旧版；超四套或错误时整批不写入。

从当前题进入，按同细类与共同能力排序，并显示匹配原因。可按试卷、关键词筛选。候选题提供全文、选项、答案、解析和证据；重做迁移题不影响课堂题目。未确定答案应显示待核，不能强行判对错。

题库存在浏览器IndexedDB，与课堂记录分别备份。换电脑、移动HTML或清理浏览器前先导出题库；新环境再导入。准备原卷所选文件只在页面内存中，关闭前下载材料包。浏览器存储失败必须明确提示。

验收：1—4套导入、第五套拒绝、重复跳过、错误整批回滚、刷新保存、导出重导入、移除、匹配原因、作答与重做、原有节选、原件ZIP有效性、窄屏。测试材料不混入商品题库充当真题。
