# 阶段 4：Word 版重建规范（python-docx）

目标：把任务单/答案 HTML 转 Word，图形组织器**不变形且可编辑**。正确路径是按版式语义用 Word 原生元素重建，禁止截图贴图。执行脚本：`scripts/build_word_docs.py`（内含全部 helpers，改内容改该脚本；新试题复制脚本改内容区）。

## HTML 元素 → Word 元素映射表

| HTML 元素 | Word 实现 | 关键实现点 |
|---|---|---|
| 绿色预填框 / 灰填写框 / 琥珀桥接框 | 1×1 表格，单元格底纹 + 边框 | `w:shd`（fill）+ `w:tcBorders`（val: single/dashed） |
| 「↓ so」连接箭头 | 居中小字段落 | space_after=1 |
| 情绪条 | 1 行 4 列表格 | 已知项浅绿底实心，空缺项白底描边 |
| C 单横向链 | 1 行 8 列表格（框/箭头交替） | 列宽精确分配至 18cm，单元格垂直留白靠 space_before/after |
| 决策分支 | 琥珀底表格内多行选项 | ◆ DECISION 标签行 |
| 语料支持框 | 浅绿底 `#FBFDF8` + 绿虚线边框表格 | 每组词库一段，冒号头加粗绿色 |
| 写作横线 | 表格单元格里 n 个带下边框的空段落 | `w:pBdr/w:bottom`，space_after=16pt |
| 句型 chips | 加粗绿色引导词 + 竖线分隔行内文本 | — |
| 标题栏 / 页脚 | 段落 + pBdr 底边框 | 页脚两端对齐用 ljust + 右对齐页码 |

## 核心代码要点（详见脚本 helpers 区）

- **中文字体**：`r.font.name` 只设 ASCII；必须手动 `rFonts.set(qn("w:eastAsia"), "微软雅黑")`，否则中文回落宋体。
- **A4 版面**：`section.page_width/height = Cm(21)/Cm(29.7)`，四边距 1.5cm。
- **表格定宽**：`table.autofit = False` + `columns[i].width` + 每个 `cell.width` 三处都设。
- **单元格边距**：`w:tcMar`（dxa 单位）——不设会贴边难看。
- **分段落 spacing**：所有正文 space_after 2–4pt、line_spacing 1.35–1.5，防止 Word 默认段距把单页撑爆。

## 页数预算（A4 竖版 18cm 内容宽）

- 任务单 docx：A 页 = Task 栏 + Step1–5 + P1 链（6 框 5 连）+ 情绪条 + P2 链（4 框）+ 语料框 + 6 条写作线；B 页 = 链 + 决策表 + 4 条写作线；C 页 = 两条横链 + 自检 + 语料框 + 6 条写作线。各占 1 页。
- 答案 docx：每版 = 9 条逐空答案 + 范文框（两段）+ 难度定位，各占 1 页，`doc.add_page_break()` 分隔。
- 若超页：先砍写作线（6→4）、语料框字号 9.5→9、chain 单元格上下 padding 40→30。

## 校验

生成后用 python-docx 重新打开：打印 tables 数、段落段数、页宽；抽查第一个链条框文字是否完整。打开 LibreOffice/Word 目检一次底纹与虚线是否生效（虚线在 Word 里显示为 dashed，WPS 兼容）。

## 踩坑记录

- python-docx 不在托管 python 3.13.12 里，装在 `~/.workbuddy/binaries/python/envs/default`——用该解释器运行脚本。
- `doc.styles['Normal'].element.rPr` 可能为 None，设置默认字体前先 get_or_add。
- 表格默认无边框（不套用 Table Grid），边框必须逐单元格显式设置。
