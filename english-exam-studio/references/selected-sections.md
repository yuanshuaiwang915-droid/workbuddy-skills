# 从完整Skill只制作一个板块

完整 english-exam-studio 包可以用于整卷、一个板块或明确指定的篇目。包内其余功能只是可用工具，不是必须完成的内容；不要删除 scripts/assets/references 来“精简安装”。用户决定本次内容范围，题型范围和 full/quick 教学深度是两个维度。

## 选择规则

- 用户上传整卷但说“只做阅读理解和七选五”：只生成这两个类型。调用 build_section.py --mode reading-seven，从原有数据和独立原件台账分别筛选，并同时筛选答案；不得先做其他板块。
- 明确说“只做阅读理解，不含七选五”：--mode reading。这不改变默认五个交付专项，阅读与七选五仍合并打包；仅尊重本次明确范围。
- 只上传阅读材料：直接按收到的真实篇数编写数据和独立来源台账。没有七选五就不编造七选五，不要求补听力、完形、语法和作文。不要求固定四篇阅读或一篇七选五。
- 只上传部分篇目或指定其中篇目时，在原件读取阶段建立对应范围的台账，并记明所选范围；不要沿用整卷 expected_question_ids 或靠删掉质量检查避开漏题错误。
- 整卷默认保留用户提供的全部题型；只选板块则保留该板块全部现成功能与教学质量，不使用 quick 档来代替选择范围。

## 执行

已经有整卷结构化资料和独立台账时，用以下内部命令；路径由智能体填写，教师无需操作：

python scripts/build_section.py WORK/exam.json OUT/阅读课件 --source-ledger WORK/source-ledger.json --answer-key WORK/answers.json --work WORK/阅读构建 --mode reading-seven

明确只阅读理解时将 reading-seven 改为 reading。其他范围为 listening/cloze/grammar/writing；专项Skill只允许自身类型或其子集。

输入本来只有选定部分且台账已对应时，可直接 scripts/build.py。构建按实际题型命名；非听力任务不会读取旁边的音频清单、携带 full_audio，也不检查 ffprobe。原卷和本范围答案仍须核对，不能因为选择子集就跳过来源或答案检查。

使用新输出文件夹，保留已有整卷。检查成品只含所选题型、篇数与题号正确；点词、解析、导图、长难句和课堂记录保留。
