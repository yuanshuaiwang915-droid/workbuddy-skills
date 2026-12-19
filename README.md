# workbuddy-skills

自用的 WorkBuddy / Claude Code 技能库。以高中英语教学场景为主，兼有 OCR、文献检索、课题研究和 Git 工具，共 **36 个技能**。

## 安装使用

本仓库的**每个顶层目录就是一个技能**（含 `SKILL.md` 的目录）。把这些目录放到 WorkBuddy 的技能目录即可，改完新开一个会话生效：

```bash
# 克隆
git clone https://github.com/yuanshuaiwang915-droid/workbuddy-skills.git

# 或直接把顶层子目录复制到技能目录
# Windows: C:\Users\<用户名>\.workbuddy\skills\
# macOS:   ~/.workbuddy/skills/   （Claude Code 为 ~/.claude/skills/）
```

技能的触发条件写在各自 `SKILL.md` 的 frontmatter `description` 里，用中文描述任务即可命中，不用记命令名。部分技能带 `references/`、`scripts/`、`assets/`，按 `SKILL.md` 里的说明调用。

## 技能清单

### 读后续写与作文批改（10 个）

| 目录 | 用途 |
|---|---|
| `SunSanwu-continuation-grading` | 高考读后续写批改，25 分五档 · 九项学生批改单 |
| `wangyuanshuai-continuation-grading` | 王源帅版读后续写批改（沿用 rubric-25 评分内核） |
| `wangyuanshuai-continuation-lecture` | 读后续写讲评网页生成器 |
| `SunSanwu-appliedwriting-grade` | 应用文精准批改，四层十四类 · 四栏批注 · 升格五法 |
| `wangyuanshuai-appliedwriting-grading` | 王源帅版应用文批改，15 分五档 · Word 批改单 |
| `continuation-grading` | 读后续写评分批改，四维 · 十六项指标 |
| `continuation-writing-scaffold-studio` | 读后续写分层可视化支架「产物流水线」（课件→任务单→答案→Word） |
| `continuation-legend` | 读后续写对话式故事弧 6 格图例，可投屏单文件 HTML |
| `读后续写IDEA` | 续写材料（原文+范文+解析）做成互动讲评课件 |
| `读后续写极简分析02` | 续写材料做成单文件双栏互动课件 |

### 命题、试题与讲评课件（9 个）

| 目录 | 用途 |
|---|---|
| `SunSanwu-cloze-design` | 从外刊/报纸挑记叙文，加工成 220–290 词的完形填空 |
| `questiondesign` | 《命题五步法》原创命制高考风格试题 |
| `questionskill` | 仿高考英语阅读理解命题 |
| `paperevaluation` | 高中英语模拟卷命题质量评分（100 分制） |
| `语法填空命题核查` | 语法填空命题的规范核查 |
| `english-exam-studio` | 试卷+答案+听力做成可离线使用的互动讲评 HTML |
| `exam-docx-to-courseware` | Word 解析版试卷转成绘线讲评课件 |
| `english-question-chain-design` | 指向高阶思维的英语语篇细读问题链设计 |
| `english-intensive-reader` | 英语精读笔记 |

### 词汇、教材与朗读（6 个）

| 目录 | 用途 |
|---|---|
| `单词领读网页` | 教材词汇表（docx 音标+词性+释义）做成「单词领读」网页 |
| `Azhen-Vocab-Story-Studio` | 英语生词故事工作室：动画视频 + 中英字幕 + 互动测验网页 |
| `SunSanwu-wordpicture` | 一图一词的英语词卡课件流水线 |
| `textbook-long-sentence-pipeline` | 人教版 2019 教材长难句「筛选—句法加工—梯度仿写」三阶段 |
| `fredgao-text-to-speech` | 英文文本转朗读 mp3（14 种口音、45 个音色） |
| `语篇思维导图` | 「三行式语篇结构」画成彩色思维导图 |

### 课件与视觉素材（2 个）

| 目录 | 用途 |
|---|---|
| `SunSanwu-bb-video` | Code-made videos，代码生成的讲解/宣传视频 |
| `handraw-style` | 手绘风格与排版图型提示词库（371 种画风 + 170 种图型 + 主题色），内含多个子技能 |

### OCR、检索与知识管理（6 个）

| 目录 | 用途 |
|---|---|
| `local-ocr` | 本地离线 OCR（RapidOCR），不联网不上传 |
| `fadada-special-ocr` | 扫描 PDF / 图片 / 拍照件的 OCR 识别 |
| `ima-skills` | 腾讯 ima 知识管家 |
| `multi-search-engine` | 16 个搜索引擎集成（7 国内 + 9 国际） |
| `paper-quick-reader` | 论文速读 |
| `citation-manager` | 参考文献补全与引用格式规范化 |

### 课题教研（2 个）

| 目录 | 用途 |
|---|---|
| `mat-topic-report` | 课题研究报告 / 结题报告写作 |
| `research-project-assistant` | 课题过程材料台账、活动记录与结题成效写法 |

### 开发工具（1 个）

| 目录 | 用途 |
|---|---|
| `git-workflow` | Git 日常操作、历史排查、误删回滚与强制推送安全流程；附 `references/commands.md`、`references/recovery.md` |

## 目录结构与维护

```
<技能名>/
├── SKILL.md          # 必需：YAML frontmatter + 使用说明
├── references/       # 可选：规范、速查、决策手册
├── scripts/          # 可选：可执行脚本
└── assets/           # 可选：模板、字体、样例、词库
```

新增或改动技能后同步到远端：

```bash
cd ~/.workbuddy/skills       # 本机该目录本身就是本仓库的 clone
git status --short
git add -A
git commit -m "feat: 新增/更新 <技能名>"
git push origin main
```

`.gitignore` 已排除 `.venv/`、`__pycache__/`、`node_modules/`、`__MACOSX/`、`.env*` 与各类凭证文件，避免把依赖缓存和密钥提交上来。仓库内含字体、词库、样例视频等二进制资源，最大单文件约 25MB（GitHub 单文件上限 100MB）。

> 需要回滚或恢复误删文件时，用 `git-workflow` 技能，或直接看 `git-workflow/references/recovery.md`。
