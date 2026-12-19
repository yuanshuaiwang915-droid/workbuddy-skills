---
name: 读后续写IDEA
description: 把高考读后续写材料（题目原文 + 范文 + 提示句）做成单文件互动讲评课件（HTML，投影用）。按「题目原文 → 一主题探索 → 二情节推测：核心情节（路标图）→ 三分解情节 → 四细节分析（★突出扩展）→ 五主题句的表现方式 → 六全文（书信卡＋朗读）」组织，答案默认隐藏、点击才揭晓，用 IDAE（Interaction / Dialogue / Action / Emotion）逐情节拆解；支持红色手写标注（铅笔/直线/矩形）与范文配音。当用户要给读后续写做互动课件、投影课件、讲评网页、写作指导页，或要求"点一下才出答案""突出扩展部分""按 IDAE 拆情节""配朗读"时使用。
agent_created: true
---

# 读后续写 IDEA 互动讲评课件

## 用途

为高中英语教师产出**一个单文件 HTML 课件**，投到大屏上讲读后续写。
核心是"提问 → 学生答 → 点击才揭晓"，所以**除题目原文外，所有内容默认隐藏**。

## 何时使用

- 用户给出读后续写材料（docx / 文本 / 网页），要求做成互动课件、投影课件、讲评网页、写作指导页
- 用户提到"点击才显示答案""逐层揭晓""突出扩展部分""草稿句 / 成句""IDAE 拆情节"

## 产出的固定结构（不得增删卡片）

```
顶部（常驻，已瘦身）：70px 居中标题「读后续写写作指导」＋ 篇目导航 ＋ 首页 ＋ 隐藏顶栏
右侧竖排工具条（fixed 贴右边缘，✎手写 / Aa字号 / ▣背景 三个按钮竖排）：
  点击才展开下拉，下拉把下面的按钮往下推；隐藏顶栏时侧栏自动贴近顶部
封面（点击屏幕进入）
第 N 篇：
  〇、题目原文            ← 不隐藏，附提示句 1 / 提示句 2，标题右有「收起原文」按钮
  一、主题探索            ← 2 个揭晓层
  二、情节推测：核心情节   ← 2 个揭晓层（P1 / P2）。揭晓内容是**路标图**：
                            ① 提示句（题给开头）→ ② 时空推进 → ③ 主题走向（P1 取 Negative 前半、P2 取 Positive 后半）→ ④ 核心情节
                            ＋一行「怎么来的」推导口令。数据全部自动取自 th[1] / h1 / h2 / sp / core，无需另写字段
  三、分解情节：拆分核心情节 ← 6 个揭晓层；每个 P 组前挂对应提示句
  四、细节分析（★ 突出扩展部分） ← 场景数×4 个揭晓层；每条情节固定 4 层
  五、主题句的表现方式      ← 3 个揭晓层：表现 / 句式 / 备选句
  六、全文                 ← 1 个揭晓层：**一张 3D 翻转卡**（点击卡片翻面，transition .75s）
                            正面＝英文全文一段（两段提示句红字开头、成句《》高亮，不再显示“提示句”字样，好词好句按钮已取消）
                            背面＝中文逐句：句首带圈序号 ①②③…，动词红色加粗＋金色下划线，动词后括号给英文提示（来自 c 后的 v 字段）
                            卡片外按钮：▶朗读（有音频才显示）／倍速 1.0×→0.85×→0.7×
底部：显示下一层 ▶ / ◀ 收起一层 / 全部显示 / 全部收起 / 进度
手写工具（✎ 下拉）：红 #e03131，铅笔（自由曲线）/ 直线 / 矩形 + 撤销 / 清除 / 收起；
画布铺满整篇文档（annotation 随内容滚动），切篇自动清空；开启后画布接管指针，点其他按钮要先「✕ 收起」
```

**每篇揭晓层数 = 2(主题) + 2(核心·路标图) + 场景数 + 场景数×4(细节) + 3(结尾) + 1(六·全文)**。
（3 情节的常规篇 = 38 层；若范文一段给了 5 句、按句拆 5 个情节，则该篇 = 58 层。）

**字体硬规定**：body 字体栈以 `"Times New Roman"` 打头（`"Times New Roman","PingFang SC","Microsoft YaHei",sans-serif`）——英文全部 Times New Roman，中文自动回退苹方/雅黑；不得出现 Georgia。

四、细节分析每条情节只有 **4 层**（2026-10-06 起取消"分析"层）：
`Interaction（向外/向内）→ 要点（Action / Dialogue / Emotion / Thought / Echo）→ 草稿句 → 成句（★高亮）`

**Interaction 行硬格式**：`i` 字段以「向外——…」/「向内——…」开头，**不要**写 `Interaction：` 前缀（左侧标签已有，写两次重复）。渲染时"向外"自动成**红圆圈**、"向内"成**蓝圆圈**，**圆圈后的「——」会被自动去掉**（数据里保留 `——` 没关系）。

**要点行硬格式**：`a` 字段以 `Action：…` / `Emotion：…` 等开头；渲染时**冒号去掉**，标签渲染成圆圈——**Action / Emotion 红色圆圈**，Dialogue / Thought / Echo 蓝色圆圈（数据里照常写冒号即可）。

## 工作流

### 1. 抽取原文与提示句

```bash
python ~/.workbuddy/skills/读后续写IDEA/scripts/parse_source.py <材料.docx> -o og.json --dump
```

产出每篇的 `body`（英文原文段落）与 `hints`（两段段首语）。抽取后**必查三处常见瑕疵**：
断字残留连字符（`and -went`）、人名被拆开（`Carlo s`）、缺句号。篇目若缺"注意："行，脚本用"1. 续写词数"兜底。

### 2. 读方法卡再写内容

先读 `references/method.md`（IDAE 三步 + 草稿句/成句规范 + 四种句式 + 五包）。
**术语硬规定**：写 `IDAE`，不写 `IDME`；写 `Action`，不写 `Movement`。

内容三条硬指标：
- **草稿句**：≤20 词、平均 10 词、两小句封顶，初中生词汇（保底分）
- **成句**：在草稿句上升**级，升级点必须用 `《》` 括起来**（渲染为黄色高亮，投影时点「★ 突出扩展」其余变灰）
- **结尾必用四句式之一**（纠正 not...but / 递进 not just...but、more than / 极限 the first time that / 比较级 better than）；原文主题句没用到的，补一条「备选句」

### 3. 生成课件

```bash
cp ~/.workbuddy/skills/读后续写IDEA/assets/template.html <目标路径>.html
```

模板已含：封面、常驻顶栏、五色主题、隐藏顶栏（含底栏）、七张卡片渲染逻辑、逐层揭晓、突出扩展、路标图、书信式全文卡、手写标注（画布＋铅笔/直线/矩形）、window.AUD 音频播放（不注入音频则朗读按钮自动隐藏）。
只需替换 `const E=[ ... ];`，每篇对象字段：

| 字段 | 含义 |
|---|---|
| `t` | 导航名，如 `"第 1 篇｜Walter 与爷爷的金句"` |
| `th` | 数组 2 条：主题句原文（含中文）／主题与走向 |
| `og` | 数组：题目原文各段英文 |
| `h1` / `h2` | 两段段首语（提示句） |
| `p` | 数组 2 项：`{sp: 时空, core: 一句话核心情节, d: [情节1..3]}` |
| `d[i]` | `{i: 向外/向内——…（不加 Interaction 前缀）, a: 要点行, d: 草稿句, s: 成句(含《》), c: 成句中文, v: 可选[[中文动词,英文提示],…用于六·全文背面]}`（**无 z**） |
| `end` | 数组 3 条：表现方式 / 句式 / 备选句 |

示例见模板内的第 1 篇（Walter），**照它的格式填其余篇目，填完删掉示例篇**。

### 4. 自检（必跑）

```bash
NODE_PATH=/Users/sunsanwu/.workbuddy/binaries/node/workspace/node_modules \
  node ~/.workbuddy/skills/读后续写IDEA/scripts/check_courseware.js <目标路径>.html
```

校验：字段齐整（`i/a/d/s/c`，无 `z`）、层数符合公式、默认全隐藏、逐层到底、突出按钮数与圆圈数达标、路标图 2 张 8 站、书信卡 2 张、要点圆圈达标、手写五按钮齐全、音频键齐全（有 window.AUD 时）、切篇状态独立、底栏随顶栏隐藏。
**有 ❌ 必须修完再交付。**

### 4.5 配音（六、全文的 ▶ 朗读；可选）

```bash
D=/tmp/cw_audio2
node   ~/.workbuddy/skills/读后续写IDEA/scripts/extract_texts.js <课件.html> $D   # 抽范文文本 → texts.json（每篇 t1/t2）
python ~/.workbuddy/skills/读后续写IDEA/scripts/gen_audio.py $D                   # 男声(Guy)读P1 + 女声(Aria)读P2 → ffmpeg 拼一条
python ~/.workbuddy/skills/读后续写IDEA/scripts/inject_audio.py <课件.html> $D    # base64 内嵌 window.AUD
```

- 键名 `p01/p02…`（每篇一条，P1 男声 en-US-GuyNeural、P2 女声 en-US-AriaNeural，段间垫 0.8s），与全文卡的 `data-k` 对应；**不配音也能用**（朗读按钮自动不显示）
- 提示句包含在朗读文本里（t1/t2 都以提示句开头）；语速 `-5%`；换英音改 Sonia/Ryan；页内「倍速」按钮用 playbackRate 做 1.0/0.85/0.7
- 10 篇约 2000 词 ≈ 1.6 MB（20 kbps），内嵌后文件约 2.2 MB，浏览器双击直接可播
- 自测 `play()` 要加 `--autoplay-policy=no-user-gesture-required`，或用 `chromium.launch({channel:'msedge'})`

### 5. 交付

成品放到用户指定目录（**`~/Documents` 等目录的操作一律关沙箱**），复制后**回核时间戳与关键字**，再 `present_files`。
用户习惯要 HTML（+ 可打印讲义时另出 Word）。

## 投影样式底线

- 默认字号 `--fs:30px`，A−/A+ 调 22–48px，**只作用于正文，顶栏标题固定 70px**
- 题目原文字号 `max(28px, 0.62×--fs)`，不得更小
- 背景五色（白/黑/蓝/绿/粉）用 body class 切 CSS 变量；黑色主题下卡片与文字同步反转
- 键盘 → / 空格 = 显示下一层，← = 收起（翻页笔可用）；封面显示时按键只用于进入

---

## 本机适配（Lenovo / Windows，2026-10-18 实测）

原文命令是 macOS 写的，直接照抄会失败。**本机请用下面这套**：

```bash
# 目录（技能 id 含中文，不要改名，脚本里写死了这个路径）
SK="$HOME/.workbuddy/skills/读后续写IDEA"
PY="C:/Users/Lenovo/.workbuddy/binaries/python/versions/3.13.12/python.exe"
NODE="C:/Users/Lenovo/.workbuddy/binaries/node/versions/22.22.2-6/node.exe"
NP="C:/Users/Lenovo/.workbuddy/binaries/node/workspace/node_modules"
```

| 原命令里的问题 | 本机正确写法 |
|---|---|
| `python` | `"$PY"`（托管 Python 3.13.12；系统里没有可直接用的 python） |
| `node` | `"$NODE" -v` → v22.22.2 |
| `NODE_PATH=/Users/sunsanwu/.workbuddy/...` | `NODE_PATH="$NP"`（jsdom 已装进 `C:/Users/Lenovo/.workbuddy/binaries/node/workspace`） |
| `/tmp/cw_audio2` | `C:/Users/Lenovo/AppData/Local/Temp/cw_audio`（或任意可写目录，**显式传参**） |
| `~/.workbuddy/skills/generatevoice/bin/ffmpeg` | **本机没有 generatevoice 技能**。`gen_audio.py` 已改为依次尝试 `FFMPEG` 环境变量 → PATH → 原路径；本机 ffmpeg 在 PATH 上（winget 安装的 Gyan.FFmpeg 8.0.1），无需设变量 |
| `edge_tts` | **已装**（2026-10-18，edge-tts 7.3.1，装在 venv `C:/Users/Lenovo/.workbuddy/binaries/python/envs/default`）。配音脚本必须用该 venv 的 python：`C:/Users/Lenovo/.workbuddy/binaries/python/envs/default/Scripts/python.exe`；用托管裸 Python 会报 ModuleNotFoundError。装它是走的阿里云源（清华源当时解析不到该包） |

**自检命令（必跑）**：

```bash
NODE_PATH="$NP" "$NODE" "$SK/scripts/check_courseware.js" <课件.html>
```

**抽取原文**：

```bash
"$PY" "$SK/scripts/parse_source.py" <材料.docx> -o og.json --dump
```

**写文件到桌面 / Downloads** 需用户确认（沙箱会拦），优先让用户指定工作区内的目录再交付。

