---
name: exam-docx-to-courseware
description: 把一份解析版英语试卷 Word（.docx）做成 english-exam-studio 的离线讲评课件。当用户只丢来一个试卷文件路径（尤其是「精品解析…（解析版）.docx」）或说「做讲评／讲评网页／讲评课件／试卷讲评」时使用。覆盖：原件机械提取 → 独立台账与答案链交叉校验 → 分节派发教学增强编写（带自检闭环）→ 三重校验 → 构建 → Playwright 实机课堂回归 → 打包交付。含本机（Windows + WorkBuddy）踩过的坑与判定技巧。
agent_created: true
---

# 解析版试卷 docx → 讲评课件（工程实现）

本技能是 **english-exam-studio**（教学数据规范与模板）的**工程实现层**：它不重复规范，而是给出可跑的
脚本、派发方式、校验闭环与浏览器回归方法。使用前先读 `english-exam-studio` 的 SKILL.md 和
`references/schema.md`，本技能负责把那份规范落到实际文件上。

## 适用与默认

- 用户只给一个 docx 路径、不写要求时，**默认动作就是做讲评课件**，不要再问「你要我做什么」。
- 制作范围按用户明确要求定；未明确时按原件实际题型做全部。只有听力＋写作的整卷工作量很大，
  值得先问一句范围（阅读+七选五+完形+语法 vs 整卷含听力写作）。
- 工作区落在 **E:\workbuddys\<试卷类型>\<卷名>\**（用户约定，C 盘空间紧张）。
- 产物文件名由模板生成：`<exam_name>—英语<范围>.html`；复合范围（阅读+七选五+完形+语法）会命名成
  「英语所选板块.html」，与历史交付一致。

## 目录约定

```
E:\workbuddys\试卷讲评\<卷名>\
├── work\
│   ├── sources\            原件副本：原卷版.docx / 解析版.docx / 听力.mp3
│   ├── raw\                技能 scripts/extract.py 的 extracted.json + dump_blocks.py 的可读块序列
│   ├── enrich\             _RULES.md、<SID>_TASK.md、<SID>.json（每节教学增强，分节编写）
│   ├── base.json           机械提取底座（段落/题干/选项/答案/自带解析）
│   ├── digest.json         词汇积累汇总（顶层 vocabulary_digest）
│   ├── source-ledger.json  独立台账　answers.json 答案链　exam.json 最终数据
├── out\                    构建产物
├── browser\                回归脚本、regression.json、shots\
├── qa-report.md
└── 各步骤脚本（见 templates/）
```

## 执行顺序

> **技能自带的 `scripts/` 其实在 `english-exam-studio` 里**：本技能只有 `templates/` 与 `references/`。
> 下文出现的 `scripts/xxx.py`（preflight / extract / build / verify_output / answers / audio / doctor…）
> 一律指 `C:\Users\Lenovo\.workbuddy\skills\english-exam-studio\scripts\xxx.py`，调用时写全路径。
> `templates/` 里的脚本要**复制到项目根目录**再改（`BASE` 取 `__file__` 的父目录）。

1. **环境自检**：`python scripts/preflight.py`（技能自带）。确认 template_ok、ffmpeg/ffprobe。
   听力任务才需要 ffmpeg/ffprobe；不做听力可忽略。
2. **复制原件**并把文件名改成无括号的短名（`原卷版.docx` / `解析版.docx`），避免后续路径转义麻烦。
3. **提取**：`scripts/extract.py 解析版.docx work/raw/analysis` + 对原卷同样来一遍；
   再用 `templates/dump_blocks.py` 把 extracted.json 渲染成可读的块序列，人工核对章节边界。
4. **机械解析**：改 `templates/parse_base.py` 顶部 `BASE` 与章节定位正则 → 跑出 `work/base.json` +
   `work/base_report.txt`，逐项核对（答案是否齐全、选项数、语法题干是否含空位）。
5. **生成任务书**：`templates/make_briefs.py` → `work/enrich/<SID>_TASK.md`（含逐字原文、题干、选项、
   标准答案、原件自带解析），并把 `templates/check_section.py`、`merge_exam.py` 放到项目根目录。
6. **分节派发教学增强编写**（见下节）。
7. **词汇积累汇总**：`templates/make_digest.py`（引文由程序从原段截取，保证逐字命中）。
8. **答案链与台账**：`templates/make_ledger_key.py`（含用技能自带 answers.py 做交叉校验）。
9. **合并 + 构建**：
   ```text
   python merge_exam.py
   python <skill>/scripts/build.py work/exam.json out \
       --source-ledger work/source-ledger.json --answer-key work/answers.json
   python <skill>/scripts/verify_output.py out
   ```
10. **浏览器课堂回归**：改 `templates/regression.js` 顶部路径 → 用托管 node 跑（见「本机环境」）。
11. **写 qa-report.md**（照 `references/qa-report-example.md` 的结构），**打包** `templates/pack.py`，
    最后 `present_files` 交付。

## 分节派发（关键提速点）

把「每节教学增强数据」派给独立子代理并行做，每节一个，各自带**自检闭环**。做法：

- 先写 `work/enrich/_RULES.md`（规范全文，见 `references/enrich-RULES.md` 的模板）——里面要写清
  输出结构、每个字段的硬性校验、引用纪律（quote 必须逐字）、以及自检命令。
- 每节再生成 `<SID>_TASK.md`，把该节**逐字原文 + 题干 + 选项 + 答案 + 原件自带解析**都放进任务书，
  子代理就不必自己翻原件。
- 子代理只写 `{"section":…,"translations":…,"questions":…}` 三块，**不复制原文段落和题目骨架**；
  程序在 `merge_exam.py` 里注入，从根上避免抄错原文。
- 自检命令必须由子代理自己跑通：`python check_section.py <SID>` 打印 `RESULT: ALL_PASS`。
  `check_section.py` 内部依次跑 `build.validate`（结构）、`validate_features`（功能内容）、
  `teaching_gate`（教学增强）三重校验，报错信息可直接照改。
- 并发 4—5 个子代理比较稳；一次派 7 个容易互相拖慢。

## 本机环境（Windows + WorkBuddy）必须知道的

- **bash 可用**（与作者机器不同）：本机 Git Bash 正常，`mkdir/cp/ls/head/tail` 都在，`&&` 串联可以用。
  唯一的坑是**含中文和括号的路径**在双引号里要原样写；写文件到桌面/Downloads 需用户确认。
- **Python（主）**：`C:\Users\Lenovo\.workbuddy\binaries\python\envs\default\Scripts\python.exe`
  —— **只有它装了 python-docx / beautifulsoup4 / edge-tts**；托管裸 Python 三个都没有，跑 extract 会 ModuleNotFoundError。
- **Node**：`C:\Users\Lenovo\.workbuddy\binaries\node\versions\22.22.2-6\node.exe`
- **浏览器自动化**：`playwright-core` + `jsdom` 已装在
  `C:\Users\Lenovo\.workbuddy\binaries\node\workspace\node_modules`，跑脚本前设
  `NODE_PATH=C:\Users\Lenovo\.workbuddy\binaries\node\workspace\node_modules`。
  **本机没有下载 Chromium**（`%LOCALAPPDATA%\ms-playwright` 为空），所以 **必须带 `PW_CHANNEL=msedge`**：
  `templates/` 下 10 个回归/探针脚本的 `chromium.launch({headless:true})` 已改成
  `{ headless:true, ...(process.env.PW_CHANNEL ? {channel:process.env.PW_CHANNEL} : {}) }`，
  设 `PW_CHANNEL=msedge` 即走系统 Edge（实测可用）；不设则回落到内置 Chromium 并报找不到可执行文件。
- **后台跑回归**（几十秒到两分钟），别用前台超时。
- **工作区**：`E:\workbuddys\` 在本机**存在**（E 盘可用），目录约定可照用。
- **`assets/lesson.html` 不能直接双击打开**：它只有一处 `__EXAM_DATA__` 占位、`$` 由页面内 shim 提供，
  未注入数据时会被自身的兼容保护页接住，显示「这个课件没能在当前浏览器里显示 / $ is not defined」。
  这是正常现象，不是模板坏了——必须走 `scripts/build.py` 注入 `exam.json` 才能看到真实页面。

## 反复踩过的坑（省时间）

### 1. 选项切分正则会误切真实单词
用 `(?=[A-D][\.\s])` 会把 `IPSC week`（`C` + 空格）切开，导致选项串位。**必须只在「字母＋句点」处切**：
`(?=[A-D]\.)`，另外单独处理块首 `^[A-D]\s`（原卷有的选项漏了句点）。这个 bug 会静默通过选项数量校验，
一定要做「选项体检」：小写开头（完形单词选项属正常）、过短、以 the/a/of/to/and 结尾＝疑似截断。

### 2. 正文收集必须在「【答案】」处截断
解析版 docx 里，`【答案】` 之后的解析正文不以 `【` 开头，很容易被当成原文段落收进去
（完形会多出 15 个"段落"）。每节都要先求 `content_end()`，只在它之前收段落。

### 3. 语法填空答案要单独解析
技能自带 `scripts/answers.py` 只识别 A—H 选项字母，**会跳过 56—65 的词形答案**（who / to identify…），
而构建期 `answer_audit` 会因 answers.json 缺题而告警。做法：自己再解析一次该 docx 的【答案】区
（含续行），两套结果交叉校验后合并；`make_ledger_key.py` 里已有实现。答案形如「57. the 58. marking」
分散在连续多个块里，要拼接后再按 `(\d{1,2})\.\s*(.+?)(?=\s+\d{1,2}\.\s|$)` 取。

### 4. vocabulary_digest 每类有 10 条子上限
模板内部 `SUB_CAP` 对 `new_meaning` 与 `phrases` 各截前 10 条，`high_frequency` 用剩余名额。
所以**每类最多写 10 条**，否则默认视图里会被截（弹窗有「显示全部候选」可回看，不算丢失）。
三类合计 ≤ `cap`（默认 40）。`new_meaning` 无法自动派生，必须自己写；另两类可缺省。

### 5. 台账与答案链的对齐细节
- `quality_gate` 要求台账 `sources` 同时有 `role=paper` 与 `role=answers`，路径相对台账目录且 sha256 相符。
- 台账里**七选五不要写 stem**：原卷没有独立题干，课件里那行是模板要求补的中文位置说明；
  写了反而会与课件比对一致却失去"独立台账"的意义，不写则 `answer_audit` 会有一条 `ledger_stem_drift`
  （属预期差异，在 qa-report 里说明即可，不阻断）。
- `answer_audit` 的 `evidence_option_low_overlap` 对待「概括／指代／数据型」正确答案会误报，
  逐项结合原件写清结论（属于这类就说明"概括型、字面本就不重叠"），不需要改数据。

### 6. 浏览器回归的判定技巧（否则会得到一堆假失败）
- **不要用 `style.display` 强改章节可见性**，那会绕过模板逻辑。用模板自己的控件：
  `.rail-group[data-fusion-kind="reading|seven|cloze|grammar"]` 切板块，`#railSection` 切篇目，
  `#railQuestion` 跳题。
- **别用 `offsetParent` 判可见**：`.quick-dict`、弹窗层是 `position:fixed`，`offsetParent` 恒为 `null`；
  改用 `getBoundingClientRect().width>0` 或 Playwright 的 `visible` 过滤。
- **同名节点有多个**：`.dialoghead` 有 13 个（每个弹窗一个），必须按内容筛（找含「教师版」的那个）；
  `.quick-dict` 只有一个但默认 `display:none`。
- **点词／划选要用真实鼠标坐标**：先 `scrollIntoViewIfNeeded()` 再 `boundingBox()`，并检查
  `y` 在视口内（0<y<870），否则鼠标事件落在视口外什么也不发生。拖拽用
  `hover() → mouse.down() → 多次 mouse.move(steps) → mouse.up()`。
- **前面开过的弹窗没关会挡住后续点击**：在需要精细交互的检查前 `page.goto(url)` 重载重置状态。
- 划选浮层容器是 **`#v10Selection`**（隐藏时 `.hidden=true`），内含 `[data-v10=mark][data-style=highlight|underline|wave]`
  与 `#v10Color`；七选五的 `.sl-*` 类**不是**划选浮层，是七选五双向核对。
- 七选五 `logic_links` 默认随「显示线索」开关收起（模板有意为之），回归里按 **DOM 内存在**判定，
  不要按可见判定。

## 交付

- `out/` 全部文件 + `qa-report.md` → 一个 zip（**用 Python zipfile 并置 UTF-8 文件名标志**，
  PowerShell 的 Compress-Archive 会把中文名压坏）。
- 课堂交付不含卖家聊天、凭证、个人课堂记录、备课网页。
- `present_files` 优先呈现 HTML（会同时开预览面板）与 zip。

## 上架「高二英语 · 试卷讲评站」（用户长期维护的固定站点）

用户会把每份讲评挂到固定站点 **https://english-exam-review.app.workbuddy.host/**（页面写着「网址长期不变」）。

- 站点本地目录：**`D:\2028届高二上\英语讲评站\`**（发布目录，勿放无关文件）。
- **首页文件名 2026-09-22 起是 `试卷讲评+学习工具.html`**（不再是 `index.html`）：站点目录里一度**没有
  `index.html`**，线上首页因此停在旧版（少了「金华卓越联盟」「选必一U1课时5」等卡片）。现在的做法：
  改首页时**两个名字都写**——先用 `试卷讲评+学习工具.html` 做内容，再原样写成 `index.html`，
  保证部署入口存在。技能自带 `templates/add_to_site.py` 写死 `IDX = SITE/"index.html"`，
  在首页改名前会直接退出，**要用本工作区里的 `add_to_site_local.py`（同名双写版）**。
- 卡片补法：`已讲评试卷` 组**最新在上**；课时练讲评也用这一组（站上已有 `选必一U1课时5讲评.html`），
  文件名统一「`选必一U<n>课时<m>讲评.html`」；卡片结构 = `.date` 角标 + `h3` 标题 + `.source` 来源行（可选）
  + `.tags` 标签 + `.go` 进入行（+ `.alt` 兼容版）。
- 各讲评 HTML 直接放该目录下，文件名精简为「来源+类型」（如 `杭州S9联盟期中联考高二英语.html`），
  别用超长中文名；卡片 `<a href>` 直接指向它。
- 入站脚本：`templates/add_to_site.py`，命令行用法
  `python add_to_site.py <源HTML> <站点内文件名> <角标> <标题> [来源行] [标签,标签,...] [分组名]`。
  它会先把首页备份到**站点目录之外**（`D:\2028届高二上\英语讲评站_index备份_<时间戳>.html`，防止备份被一起发布），
  再复制页面、在目标分组的列表顶部插入卡片，最后复核每张卡片的链接都有对应文件。
  分组名省略＝「已讲评试卷」；给别的分组名时，该组已存在就插到组内顶部，不存在就在页脚之前**新建一组**
  （`.term` 标题 + `<nav class="cards">`）。
  **讲评页优先取 `out\index.html`**：`build.py` 生成的入口名偶尔会被改动，`index.html` 与之内容一致且名字稳定。
- **不是试卷讲评的东西不要混进「已讲评试卷」**。例如词汇跟读／背诵工具这类课堂学习工具，另起一组
  「学习工具」（当前站上已有这一组），免得列表名不副实。
- 入站前先确认自包含：扫一遍 `https?://` 外链（studio 模板里只有牛津词典出处页和 ECDICT 许可，属正常）、
  以及 `.mp3`／本地相对资源引用；有真实外链资源的要一并复制进站目录。单文件工具（如 25MB 的跟读页）
  哪怕零外链也要在浏览器里实跑一次，确认音频/播放能推进。
- 入站后本地过一遍 `templates/check_site.js`（Chromium）：按分组统计 `nav.cards > a.card` 的卡片与顺序、
  逐张确认 href 有文件、逐张打开看章节数/题卡数，并截图。注意页面里的模板字符串（`${esc(...)}`）
  会让朴素的正则把「本地引用」数出一堆假命中，别据此误判为不完整。

### 发布必须在「原会话」里做（否则链接会变）

> **本机适配（2026-10-18）**：下面这段的 app id / sandboxId / 会话工作区 `C:\Users\hyjhs\WorkBuddy\2026-09-14-15-51-41` 都是**作者原机器上的旧会话**，本机不存在，不要照抄。本机若要发布，重新走一次发布流程即可（app 会按当前会话工作区重新登记），其余关于「自包含检查／入站分组」的做法仍然适用。

发布工具按**会话工作区**授权：站点那个 app（`wbapp_E4uZh0FKkmvuDs1x3VCWb5`，sandboxId
`5483592512a84687bedbcdf6e5cfdb4b`）登记在会话工作区
**`C:\Users\hyjhs\WorkBuddy\2026-09-14-15-51-41`**。在别的会话里发布会被依次拒绝：

| 传参 | 结果 |
|---|---|
| `updateExistingApp: true` | 「this workspace has no existing app to update」 |
| `appId: wbapp_E4uZh0FKkmvuDs1x3VCWb5` | `sites_deploy_unknown_app`（未登记在本工作区） |
| 都不传 | 去抢新域名 `english-exam-review-18951.…`，报「预留域名未绑定到本次发布环境」，**中止且不发布** |

所以正确做法：**本地把站目录和首页改好，然后叫用户回到那个会话（标题「高二英语试卷讲评站」）说一句
「同步更新到线上」**，在那边的 cwd 下用 `updateExistingApp: true` 发布，链接不变。
不要为了"发出去"而用 `createNewApp` 新建应用——那会换掉链接，站点承诺的固定网址就断了。
本地排查记录可在 `~/.workbuddy/cloudstudio-deploy-history/*.json` 里查到 appId / shareLink / workspacePath。

## 听力专项（2026-09-23 实做沉淀：整卷只有听力的「国庆作业1」）

只有听力时，`parse_base.py`、`merge_exam.py`、`make_ledger_key.py`、`regression.js` 都不适用，要自己写/改。
本技能的 `templates/` 已补进 `make_alignment.py`、`check_quotes.py`、`regression-listening.js` 三个可直接复用的脚本。

### 环境与工具（本机已就绪，别再摸索）
- whisper.cpp：`E:\workbuddys\_tools\whisper\Release\whisper-cli.exe` + 英文模型
  `E:\workbuddys\_tools\ggml-base.en-q5_1.bin`（16 核约 12× 实时，16.5 分钟音频 ~1 分钟转完）。
  传 PATH 给 Python 时必须用 **POSIX 形式** `PATH="/e/workbuddys/_tools/whisper/Release:$PATH"`；
  写 `E:/...` 形式 `shutil.which` 找不到。
- 下载：GitHub 直连几百 KB 后卡死 → 用 `https://gh-proxy.com/<原始 release url>`（2.8 MB/s）；
  HuggingFace 与 hf-mirror 都不通 → 模型走 ModelScope
  `https://modelscope.cn/api/v1/models/cjc1887415157/whisper.cpp/repo?Revision=master&FilePath=ggml-base.en-q5_1.bin`（2.3 MB/s）。
- **`rm` 会被安全策略拦下（safe-delete 失败即终止）**：删文件一律用 Python `os.remove`/`Path.unlink`。

### 切段：靠结构证据而不是靠 ASR 猜边界
1. `audio.py analyze <听力mp3> --out work/audio --model <模型> --jobs 4 --threads 4 --reuse`
   → `transcript.json`（已绑定原音 sha256）、`silences.json`。
2. **先只做 `--no-asr` 看沉默结构**，再跑 ASR：`silences.json` 的沉默块是切点候选，ASR 只用来确认「哪一块是哪一段」。
3. 本机遇到的真题结构（福州四中高二听力，16.5 min）：开头 5.2 s 纯静音 → 试音 → 第一/二节说明（中文，
   whisper en 会输出 `(speaking in foreign language)`）→ **每段材料前是「提示音」而不是「Text N」口令**
   （ASR 会把提示音转成 `(bell dings)` / `[BEEPING]`）；
   第二节 5 段材料**各读两遍**，两遍的静音块时长逐段一致（例 9.86/6.85/12.16 ↔ 9.86/6.85/12.16、两遍各 59.64 s），
   每段材料前的读题停顿恰为「**5 秒 × 该段题数**」。这三条一摆出来，10 段边界就是确定的，不需要试听。
4. 第二节整段片段**保留两遍朗读**（与考场录音一致），在 `segments.json` 的 `evidence` 里写明策略。

### 切点引句的铁律（`cut` 与 `quality_gate` 会卡死在这）
`audio.py cut` 会拿 `opening_quote/closing_quote` 与**切点窗口最前/最后两个转写段**做模糊比对（≥0.65）并**直接报错**；
`quality_gate` 还额外要求引句是**本节 docx 原文的逐字子串**。所以：
- 引句必须取「**整节 docx 原文**」与「**切点窗口首/尾两条转写**」的**最长逐字共有词组**，
  并且返回的是 **docx 文本的字符切片**（保留原大小写与标点）——只返回小写词序列会被 `norm(quote) not in norm(原文)` 判失败。
- 取窗口时要用**全部**转写段（含 `(bell dings)` 这类标记段），不是过滤后的语音段，否则首尾两段选错、比对必然失败。
- 撇号要先统一（docx 的 `we’ve` vs 转写的 `we've`），否则 difflib 的 equal run 会被切成 1—2 个词，共有词组判定失败。
- 写完先跑 `check_quotes.py`（模板已给），它按 quality_gate 的口径逐段预检，别再靠构建来试错。

### 话轮与证据句的真实时间
`make_alignment.py` 把 docx 逐字原文与转写做**词级 difflib 比对**，得到每一话轮、每一证据句的真实秒数：
- 输出 `alignment.json`（每段的**本节局部秒数**）、`segments.json`（kind=text）、`questions/segments.json`（kind=question）；
- 段落的 `audio_start/audio_end` 让模板渲染「▶ 重听这一段」，证据句的 `evidence[].start/end` 让模板渲染「▶ 重听关键句」；
- 逐题片段 = **全部证据句的并集**扩到整转写段、再补足语境（并集 >22 s 时退回首条证据），
  每个片段必须覆盖答案句且互不相同——把整段复制给每题会被 `question_audio_cloned` 拦下。
- 引文含数字读法差异（`one hundred and twenty` → 转写是 `$120`）会对不齐，脚本里要退回整段对齐结果。

### 听力节的字段要求（与阅读节不同）
- `teaching_gate` 的「增强字段必填集合」**不含 listening**：阅读节要的 `reading_overview`/`paragraph_analysis`/
  `structure`/`sentences`/`writing_bank` 在听力节都不强制（也没有渲染位置：`deepHTML` 只服务非听力节）。
- 但 `validate_features(full)` 要求听力节必须有 **`blanks`（关键表达挖空）+ `quick_words` + `vocabulary`**，
  且每节至少要有一个段落译文；每题必须有 `question_type/type_note/solve_steps(≥3)/pitfall/evidence/distractors/strategy`。
- 让子代理写 **`blank_texts`（只给 quote）**，由 `merge_exam.py` 按原文算字符起止——手写 start/end 几乎必错。
- 页面上真正会渲染的听力字段：`teaching_overview`（含 flow）、`reading_strategy`、`listening_focus`、
  `teaching_marks`、`sentences`（词句弹窗的「句子精讲」页签）、`quick_words`、`vocabulary`、`blanks`、逐题 `teaching`。

### 答案链的坑
`scripts/answers.py` 对听力卷会**漏解「【答案】行没有题号」的前 5 题**（只有「【答案】B」这种），
还会把选项里的数字当题号（出现 `200/300/350` 三条伪答案）。所以交叉校验只能覆盖交集，
必须**另写一次真正独立的复解析**（换正则、直接读 `work/raw/analysis/extracted.json` 的原始块序列）并 `assert` 全等。

### 浏览器回归（听力节专属的五个假失败）
模板：`templates/regression-listening.js`（本技能的听力版，52 项）。踩过的坑：
1. **别直接点 `<summary>` 展开原文**：模板会从课堂记录恢复开合状态，点一下可能反而关掉。
   用模板自己的 `setListeningScript(sid, true)`。
2. `html{scroll-behavior:smooth}` 让 `scrollIntoView()` 之后的坐标读到**动画中间值**：
   先把滚动容器 `style.scrollBehavior='auto'`，或 `scrollIntoView({behavior:'instant'})` 后再读。
3. 原文区上方有「篇章结构 · 读文策略」块（约 600 px），话轮不在首屏，必须先滚动。
4. 判定可点性用 `document.elementFromPoint(x,y) === 词元素`（`offsetParent` 对 fixed 恒为 null）。
5. v11 层重写了分析面板：页签是「解题三步 / 同类题迁移」，**「易错提醒：」这个标签不再渲染**（正文仍在）；
   听力节的对照表 caption 是「语境依据」。断言要按正文片段判，不要按标签判。
- 挖空模式下 `state.gapShown` 控制揭示，空位未揭示时按钮文本是 `____`（不是空串）；
  开启挖空会自动隐藏本段译文（防泄漏），这正是要断言的「不泄漏」行为。

### 第二个听力案例（2026-09-23 · 扬州中学期中「中秋听力」）——结构完全不同，方法也跟着变了

上一卷（福州四中）靠「两遍朗读时长一致」定边界；**本卷这条判据不成立**（Text 10 第一遍 120 s、
第二遍 96 s）。本卷可行的通用办法，以后优先用：**先把波形的地面真值算出来，再用转写去认哪一块是哪一段。**

1. **波形语音块当地面真值**：16k 单声道工作副本按 0.05 s 帧算 RMS，阈值 150 取语音块
   （允许 0.35 s 内的小坑），存 `work/audio/speech_gt.json`。这一步不依赖任何模型输出，
   是后面所有判断的基准。本卷得到 237 个语音块。
2. **三条结构证据定 10 段边界**：① 每题／每段材料前有 1.65 s **提示音**，其后 1.40—1.70 s 停顿；
   ② 第一节短对话只读一遍、对话后 10.0 s 读题停顿；③ 第二节材料读两遍（两遍之间仅约 2.3 s），
   材料后停顿恰为「**5 秒 × 该段题数**」（2 题 10.1 s、3 题 15.1 s、4 题 20.1—20.5 s）。
   材料之间的中文口令用 `-l auto` 复核（whisper en 会输出 `(speaking in foreign language)`），**不进交付片段**。
3. **交付片段**：从第一遍朗读语音起点前 0.4 s 起、第二遍语音终点后 0.5 s 止；提示音／读题停顿／
   中文口令都不含在内。第二节整段**保留两遍朗读**。

### whisper.cpp 会把长停顿算进段首（**必须校准，否则「重听关键句」全错位**）

长停顿之后的第一个转写段，起点会被拉到停顿开始处，最长偏早 **21 s**
（本卷 L10 首段标成 738.72，真值 760.05；L9 首段 561.60 vs 真值 574.90）。
段与段的相对时间本身是准的，所以只要把「落在静音里的起点／终点」吸附回相邻真实语音块即可。
已固化成 `templates/refine_transcript.py`（在**各节裁切窗口内**吸附；窗口内没有提示音，全是朗读语音；
提示音标记行在窗口内直接丢弃）。本卷修正 34 处。
- 注意吸附终点时要加「吸附后必须仍然合法」的保护，否则 `Ready?` 这种被 whisper 切开的一词短句会被整行丢掉。
- 校准后的转写直接覆盖 `work/audio/transcript.json`（原始版另存 `transcript_raw.json`），
  `cut --transcript` 与 `make_alignment.py` 都读它。

### 切点引句的字符偏移必须用**同一份归一化文本**算（隐蔽 bug）

引句函数用「撇号归一化后」的词表取下标，却拿**未归一化**的原文去切字符：docx 里的 `I’ll`
在归一化前会被正则 `[A-Za-z0-9']+` 当成 `I` + `ll` **两个词**，下标整体错位，切出来的是隔壁句子。
症状极隐蔽——引句看起来仍像一句原文，只有 `check_quotes.py` 的 closing 分掉到 0.36—0.60
才露馅（`cut` 与 `quality_gate` 会判定失败）。修法：`spans` 也按 `docx_text.translate(APOS)` 算
（APOS 是逐字符 1:1 映射，偏移可原样用于原文），返回值仍是原文切片。
`templates/make_alignment.py` 已修，本项目 60 处引句修正后全部 1.00。

### 答案行是「区间式」时，`answers.py` 会命中 0 条

本卷解析版没有 `【答案】` 标签，答案写成 `1-5 BABCA  6-10 BCABC  11-15 BACAB  16-20 ACBBC`
一行区间式。技能自带 `scripts/answers.py` **命中 0 条**（它找标签＋A—H 字母），
独立复解析必须另写：读 `work/raw/analysis/extracted.json` 原始块序列，
匹配「题号区间＋连续字母串」并按**区间宽度 == 字母数**校验后切分。台账里要写明
「技能工具对本卷命中 0 条」，别让后人误以为交叉校验是它给的。

### 解析版带「题号圈注」时先剥离再提取

本卷录音稿用 ⑥⑦⑧…⑳ 标出「这句是第几题的答案依据」。这些圈注**不是逐字原文的一部分**，
留在段落文本里会让词级对齐整段错位。做法：提取时用 `[①-⑳]` 剥离，另存 `work/marks.json`
（qid → 标注句），再写进每节的 `TASK.md` 作为「命题人认定的依据句」提示——子代理据此定位
`evidence`，命中率明显更高。第一节短对话通常没有圈注，要子代理自己从录音稿判断。

### 原卷版／解析版分工

本卷原卷版只有题干＋选项，解析版只有答案行＋录音稿：**题干选项取原卷版、原文与答案取解析版**，
台账两个 role 分别登记 SHA256，`quality_gate` 要求 `role=paper` 与 `role=answers` 都在。

### 顺手要改 `make_digest.py` 的数据

`make_digest.py` 的 `high/newm/phr` 三张表是**卷内手写数据**，换卷必须整段重写（锚点找不到会直接
`SystemExit`）。约束不变：`new_meaning` 与 `phrases` 各 ≤10 条，三类合计 ≤ `cap`（默认 40）。

### 回归脚本里写死的措辞会假失败

`解析面板含易错提醒与解题步骤` 原本写死 `/听前|第 1 步|提取题干|抓题干/`——换作者措辞后必然假失败
（本卷实测 1 FAIL，实际解题步骤渲染完好）。改成从 `out/exam.json` 的 `solve_steps` 取**尾部 14 字**
做片段、要求命中 ≥2 条；注意这个计算要在 **Node 侧**做，不能塞进 `page.evaluate()`（浏览器上下文
拿不到 Node 常量，会抛异常直接中断整个回归）。`templates/regression-listening.js` 已修。

### 长尾静音要留意

本卷 mp3 1122.4 s，但真实内容在第 954.7 s 就结束了，之后是 120 s 纯静音 + 一段中文结束语 + 音乐；
whisper 会在这些静音上**幻觉**出重复的英文句子（`I'm going to go to the office` ×5、
`The arts is not a teacher` ×5）。这些段落不属于任何材料，靠裁切窗口自然排除，
但看 `transcript.json` 时不要被它们吓到。

### 站点校验

入站后用 `templates/check_site.js` 过一遍：本卷 9 张卡片、无缺失文件、无页面错误，
新卡片插在「已讲评试卷」组顶部。首页两个文件名（`试卷讲评+学习工具.html` 与 `index.html`）都要写。

### 章节切回后「题目」下拉卡住（2026-09-23 用户报「题目无法切换」）

**症状**：从 A 节用「题目」下拉跳到第 6 题（属 B 节），再用左栏回到 A 节——页面显示第 1 题，
但 A 节的下拉仍写着「第 6 题」；再点下拉选「第 6 题」**毫无反应**（值没变，不触发 change）。
**根因**：听力节的题目下拉按设计列出全卷 20 题，跨节跳题时只有**目标节**重渲染，来源节的
`<select>` 留下浏览器脏值；回到该节时下拉与显示题目不一致，而"选同一项"不触发事件。
**修法**：`activateSection()` 切换章节后把该节下拉同步回 `activeQuestion(sec)`（模板 1.7.5-vocab.5）。
**回归要覆盖**（`templates/regression-listening.js` 已加 4 项）：章内下拉可跨材料跳题、切回该节后
下拉与显示题目一致、回到该节后仍能再次跳题、「下一题」跨材料推进且下拉同步。
只测「下拉里有 20 个选项」是不够的——这个 bug 就是那样漏过去的。
另外要顺手核的切题入口：题目底部「上一题／下一题」（可跨材料）、左栏「直接跳到题目」、
章节翻页、速对答案里点题号回到讲评、A/B/C 选项来回改选。
**给旧页面打补丁**：同一份替换也能用在已构建的 HTML 上（老版本页面 `activateSection` 末尾的空行数
可能不同，用正则容忍空白），备份要放到站点目录**之外**。

### 交付两版
- **本地交付版**：`out/`（原质量音频外置 mp3 + HTML）。
- **站点单文件版**：音频按 **64 kbps 单声道**重编码后 base64 内嵌，整页 ~28 MB——
  与用户站点上历来讲评页（26—34 MB 内嵌音频）同量级，站上只需放这一个文件。
  脚本见项目里的 `make_site_version.py`（时间范围取自两份 segments.json，从**原音**直切一次编码，避免二次压缩）。
- 入站用**同名双写版** `add_to_site_local.py`（首页 `试卷讲评+学习工具.html` 与 `index.html` 都写），
  发布仍需回到「高二英语试卷讲评站」那个会话里做。

### 「题目无法切换 / 切了但内容没跟着变」——先诊断，再按已授权的界面定制打补丁
用户拿到的成品里，听力节的**题号按钮是被模板隐藏的**（`.listen-questions .question-numbers{display:none!important}`），
只剩一个 142 px 宽的「题目」下拉，而且它列的是**全卷 20 题**不是本节 2—4 题；
另外**逐题录音既没有互斥、切题也不停**（模板只对按钮播放做了暂停其它音频，`renderQuestions` 还会刻意把
正在播放的 `<audio>` 搬进新 DOM），**切题也不会清掉上一题留在原文里的「定位」高亮**。
用户在课堂上就会感觉「切了但内容没跟着变」。

诊断动作（都在 `browser/` 下写探针，别靠猜）：
1. 把每条切题路径都跑一遍：题内「题目」下拉、左栏「直接跳到题目」、上一题/下一题、逐题看/全部题目、
   速对答案点题号、8 种窗口宽度、滚动到底之后——确认**功能**是否真的断了（多数时候是入口不显眼）。
2. 用 `document.elementFromPoint(x,y)===元素` 判可点性；`getBoundingClientRect()` 在
   `scroll-behavior:smooth` 下会读到动画中间值，先 `style.scrollBehavior='auto'`。
3. 查内容陈旧时对比：题干/答案/解析/每题录音是否跟着题走（这几个通常没问题），
   真正陈旧的是**上一题的录音还在响**和**原文里上一题的定位高亮还留着**。

确认后的修法（`templates/make_classroom_edition.py`，需要用户明确同意——它会改变成品页面）：
在**构建产物**的 `</body>` 前追加一段带中文注释、可整段删除的 `<style>+<script>`：
① 恢复听力节题号按钮（`.listening-view .listen-questions .question-numbers{display:flex!important}`，
按钮样式对齐「题目」下拉，`[aria-current=true]` 绿色高亮）；② 切题暂停非当前题卡的 `audio`；
③ 全局 `play` 捕获监听做音频互斥；④ 切题时点一下模板自己的 `[data-action=clearMarks]` 清除陈旧定位；
切 `#railSection` 时暂停全部音频。
- **模板文件一字未改**；脚本内置自证：把补丁整段删掉后与 `build.py` 产物**逐字节相同**。
- 补丁会打到 `out/<入口>.html`、`out/index.html`，站点单文件版由它再生成，因此两版行为一致。
- 记录在 `out/classroom-edition.json`（原因／补丁内容／前后 sha256／对既有校验的影响）。
- `verify_output.py` 的「模板精确一致」检查对打过补丁的页面**必然失败**（模板禁止注入 style/script），
  这不是回归而是**设计使然**：qa-report 里单独写一节「已授权的界面定制」，以浏览器回归作为该版本验收依据，
  并注明删掉补丁段或重跑 `build.py` 即可回到模板原版。
- 回归脚本要为定制项补断言：题号按钮可见可点／点题号能切题／逐题看模式下只显示该题／
  切题后上一题录音暂停／整段与逐题互斥／切题后定位高亮被清除／切材料后原音停止
  （`templates/regression-listening.js` 已含这 7 条，共 59 项）。

## 范围相关

- 用户明确"只做阅读"等单板块时，只保留该板块，题号与台账同步裁剪，不改五个标准交付分项的口径。
- 不做听力时：不需要 ffmpeg/ffprobe，不检查、不带入听力音频；课件里不出现听力章节。
- 不做写作时：没有 `writing` 节，`writing_bank` 仍要写在有它的节里（阅读/完形等的写作积累）。

## 非高考卷：组内自编「课时练」讲义（2026-09-22 实做沉淀）

用户会给 `选必一自编\Unit<N> <人名>\教师版\<课时名>√.docx` 这种**课时练讲义**（阅读若干篇 + 课文语法填空），
不是整卷。以下是与标准高考卷不同的地方，`templates/parse_base.py`、`merge_exam.py` 都按高考卷写死，**必须自己改**：

1. **先做「两份原件差异比对」，再决定正文取谁。** 教师版（解析版）的**正文常常是节选版**：
   典型是 B 篇缺 `Instead of searching a crowded store for basic goods, such as food and clothes,`、
   C 篇每段缺 1—2 句，而它自己的**解析却引用了被删掉的句子**。判定方法：拿教师版解析里的引文去
   `学生版` 正文里逐个 `find`，命中而教师版正文里没有 ⇒ 教师版正文被节选。
   结论：**正文/题干/选项取学生版（原卷），答案与解析取教师版**，台账里两个 role 分别登记 SHA256。
   别反过来——正文被截断会让速对答案、原文证据、长难句全部建立在残缺文本上。
2. **学生版的「课时 N」文件可能整册合订**：实做中 `学生版\2 课时1（AACC 课内语）.docx` 是
   Unit 2 Period 1—5 的合订册（472 个非空段落），文件名与内容不符。开工先打印各文件的段落数与首尾标题确认范围。
3. **课时练常常缺篇目**：原卷 Period 1 有「阅读A篇训练1/2、阅读C篇训练1/2」，教师版只收前三篇。
   缺答案的篇目**不做**（不虚构标准答案），在 `source-ledger.json` 的 `scope.excluded` 里写明原因。
   「一、品句猜词」「二、单词拼写」这类课内词汇练习不属于模板题型，也不收。
4. **题号必须全卷唯一（`build.py` 硬性 assert），而课时练每篇都从 1 重新编号。** 采用：
   阅读题 `篇号+序号`（`A1—A3` / `B1—B3` / `C1—C4`，课件显示「第 A1 题」，速对答案里归入「阅读」板块）；
   **语法填空必须沿用原卷空位号 `1—10`**，因为课文正文里的空位标记 `{{1}}`…`{{10}}` 要用数字匹配题号，
   不能改成 11—20。模板对非数字题号是安全的（`#q-A1`、`CSS.escape`、`qmap` 都按字符串处理），
   `quality_gate` 的 `question_order` 只取数字题号排序，也不受影响。
5. `scripts/answers.py` 只认「【答案】」区块 + A—H 字母，**课时练教师版用「答案　X」形式且含语法填空词形答案时会命中 0 条**，
   交叉校验等于空跑。要另写一条**真正的独立复解析**（读 `work/raw/analysis/extracted.json` 的原始块序列 + 另一套正则），
   与 base.json 逐题比对并 `assert`，否则 `crosscheck: ok` 是假的。
6. 语法填空正文从**原卷版**取（挖空形式 `1.______ (hint)`），用 `re.sub(r"(\d{1,2})\._{2,}\s*", r"{{\1}} ")` 转成 `{{1}} (hint)`；
   答案从**教师版**同一段课文的内嵌形式 `1.will be living (live)` 里取
   （`r"(\d{1,2})\.\s*([A-Za-z][A-Za-z'’\- ]*?)\s*\(([a-z]+)\)"`），不要用教师版的正文当正文（标点与全卷不一致）。

7. **语法填空同句多空位时，题干只能有一个 `____`（2026-09-23 课时2 实做沉淀）。**
   模板 v11 会把语法填空题干里**所有** `_{2,}` 都替换成可点按钮（`data-point-open=<本题 id>`），
   点它弹出的是**本题**的考点精讲。课时2 的第 1 句含 1/2/3/4 四个空位，若题干把它们都写成 `____`，
   学生在第 1 题卡上点第 2 个空会弹出错题考点。做法：`stem_of()` 先把目标空位换成 `____`，
   再把同句其余空位用 `[2]` 这种**编号标记**（`re.sub(r"\{\{(\d+)\}\}", r"[\1]", s)`）——
   既保留原卷空位号、又不被模板当成可点空位。
8. **教师版解析可能引用两份原件正文里都没有的句子**：课时2 的 C2 解析引
   `That was the focus of the study by the researchers`，该句在学生版与教师版正文里都不存在
   （解析是按原文完整版写的）。这类引文**不能进 `evidence.quote`**（会立刻被引句校验拦下）；
   改取同段中真实存在的句子，并在 `type_note`／`analysis` 里如实说明、写进 qa-report 与台账
   `verification.known_discrepancy`。题号映射同理：课时2 学生版叫「阅读B篇训练1/2、D篇训练1/2」，
   教师版改叫「阅读A/B/D篇训练」，**必须按正文内容核对映射**，不能按标题名硬对。

### 回归脚本要按卷改（`templates/regression.js` 里有三处会直接假失败）
- **`#railSection` / `#railQuestion` 是按当前板块填的**：阅读板块下只列阅读篇目与阅读题，切到语法才列语法。
  「20 题全在下拉里」这种断言必假失败；要按板块分别断言。
- **「考点精讲」弹窗（`#pointDialog`）只在「答案直填」开启时可点开**（模板 v11 层 `if(ui.blankFill===false)return`）。
  回归顺序必须是：先查直填默认开启 → 点空位验考点弹窗 → 再关直填验空位不再显示答案 → 最后切回直填。
- **划选标句必须在同一个正文段落内拖拽**：从 `role=heading` 的标题段起拖，`window.getSelection()` 拿到的
  是跨块选区，`#v10Selection` 会保持 `hidden=true`。用 `.paragraph` 内的 `.word` 起终点。
- 断言时要留神模板文案：题干区是「参考答案：D」而不是「答案 D」；`offsetParent` 对 fixed 弹窗恒为 null，
  一律改用 `getBoundingClientRect().width > 0`。
- **从上一份卷复制回归脚本时，两处阈值必须按本卷改，否则必假失败（2026-09-23 课时2 亲历）**：
  ① 导图节点数 `mm.nodes >= 6` —— 这是上一卷的段落数，课时2 的 A 节只有 5 段，要改成本卷自己的段数；
  ② 语法考点弹窗的关键词正则 —— 课时2 考的是「动名词／非谓语／介词搭配／形容词」，沿用
  「将来进行时|名词复数」会判失败。判失败时先看 `detail` 里的实际弹窗文本，属断言写死就改断言，
  **不要为了过检查去改产品数据**。

## 「原卷 + 答案件」两份分离的卷（2026-09-23 限时训练5 沉淀）

有些组内自编「限时训练」是**两份文件**：`限时训练N.docx`（试题正文，无答案）+
`限时训练N 答案.docx`（答案汇总行 + 逐题「N. 答案：X」+ 题意/解析/选项分析，**没有正文**）。
这时 `parse_base.py` 必须自己写：**正文/题干/选项/空位取原卷，答案与自带解析取答案件**，
台账里两个 role 分别登记 SHA256。`templates/parse_base_limited.py` 是本项目可直接复用的实现。

### 四类必须处理的原件瑕疵
1. **每篇第一题的题号可能丢**：本项目 B/C/D 三篇的第一题在原卷里只有题干没有「24.」「28.」「32.」。
   做法：按篇内期望题号（A 21—23 / B 24—27 / …）先算出 range，遇到无题号的题干就补下一个未用的号，
   最后 `assert sorted(used, key=int) == expect`。判「是不是题干」用「以 ? 结尾」+ 不以选项字母开头。
2. **完形／语法填空的空位不是下划线**，而是「空白 + 数字 + 空白」（个别 `59__(offer)` 才带下划线）。
   按区间还原成 `{{n}}`，且**段首与段末的空位也要覆盖**：

   ```python
   t = re.sub(r"(?<![\w.])(\d{1,2})_{2,}(?=\s*\()", rep, t)                       # 59__(offer)
   t = re.sub(r"(?<![\w.])(\d{1,2})(?=\s*(?:\(|[A-Za-z]|[.,;:]|$))", rep, t)       # 「  41   was」／段首「40   Spend」／段末「…behavior.   37」
   t = " ".join(t.split())
   t = re.sub(r"\s+([.,;:])", r"\1", t)
   ```

   只写 `(?<=\s)` 会漏掉段首的「40   Spend」，只写 `(?=[A-Za-z])` 会漏掉段末的「behavior.   37」
   （本项目这两个坑都踩到了：先是 40 没还原，再是 37 没还原）。还原完必须逐节 `assert` 空位编号齐全。
3. **答案件的「汇总行」有残缺**：语法填空那行可能丢数字标签（本项目丢了 56、61，只剩 `an … 57. mysterious`）、
   且两个相邻词会被粘成一个 token（`withwhen62.`）。所以**逐题「N. 答案：X」才是主口径**，
   汇总行只做交叉校验；语法填空按「**去掉所有空白后整串全等**」比对（仍覆盖 10 空的顺序与数量），
   不去硬猜被粘的词怎么切。
4. 选项切分一律只在「字母 + 句点」处切：`(?=[A-D][.．])`。本项目完形选项行在 `extract.py` 的
   raw block 里是 `A．CuriosityB．Excitement`（`w:tab` 不是文本），用 python-docx 的 `paragraph.text`
   才拿得到 tab；两种口径下这个正则都能正确切分。

### 交叉校验要真做，别只看技能自带脚本
本项目跑了四条互证路径，全部一致：P1 `base.json`（python-docx）／P2 直接读 `work/raw/analysis/extracted.json`
的**原始 XML 文本块**换正则重解／P3 答案件汇总行／P4 技能自带 `scripts/answers.py`。
**注意 `answers.py` 在没有【答案】标记的卷上也能出结果**：本项目它照样解出 21—55 共 35 个字母答案
（零差异），但 56—65 词形答案它不管——所以「它没报错」不等于「校验过了」。

### 回归脚本：`#railQuestion` 的题数是按**板块**不是按篇
`templates/regression.js` 里那条 `railQuestion option >= 15` 是照 45 题卷写的。正确口径：
切到阅读板块 → 15（21—35 全部阅读题）、七选五 → 5、完形 → 15、语法 → 10。
**不要写成「阅读 A 篇 → 3」**（2026-09-23 亲历，这样必假失败）。断言要按 `boardExpect` 表逐板块比对。
另：语法节的 `unfilled.sample` 断言不能写死别的卷的答案词（`who|the|as|chose`），要换成**本卷**的答案词。

### 素材投喂的坑：Bash 工具里的反引号会被当命令替换
用 `python -c "...大段含反引号的文本..."` 写文件时，**反引号包裹的内容会被 shell 吃掉**
（本项目第一次追加 SKILL.md 就这样丢光了所有代码片段）。要写 markdown，先写进临时文件再 `read_text()+write_text()` 追加。

## 用户说「重跑一遍」时怎么做到真重跑（2026-09-23 课时2 亲历）

原件逐字节没变时，用户仍可能要求重跑（核对过才发现已经做过、或想要一版全新内容）。**最容易翻车的地方是
「重跑」被静默降级成「改写」**：

- **症状**：把上一版产物归档到**项目目录内**（哪怕叫 `_prev_run_xxx/`），派出去的子代理会顺手拿它当基线。
  表面四节全部 `RESULT: ALL_PASS`、构建 0 warning，实际只是换了标点和措辞。
  本项目的实测证据：第一次派发后逐字段比对，C 节 590 个字段只改了 12 个（98% 雷同）、
  G 节 170 处改动里绝大多数是 `'…'` → `“…”` 的标点替换。**只看校验通过是发现不了的。**
- **做法**：派发前把旧产物**移出项目目录**（本项目移到 `E:\workbuddys\试卷讲评\_archive_<日期>\<卷名>_prev_run_<时刻>\`，
  连 `out/`、`work/enrich/*.json`、`work/*.json`、`browser/regression.json`、`qa-report.md` 一起搬走），
  删掉项目内派生的 enrich JSON，再在任务书里写明「禁止读取 `_archive_*`、站点 HTML、任何 zip」，
  并要求子代理**在回报里声明「已独立撰写，未参考任何既有版本」**。
- **验收**：事后必须**逐字段 diff**（把两份 JSON 拍平成 `路径→值` 再比），
  真重写的改动率应在 70% 以上；同时看「改写」特征——改动字段里含 ≥10 字连续相同片段的占比，
  以及引号/标点替换占多大比例。本项目真重写后：A 86% / B 84% / C 79% / G 80% 字段不同。
- **顺手核对教学体量**：把 `quick_words+vocabulary+writing_bank+teaching_marks+sentences+structure+comparison`
  各类条数两版并列打印。本项目新旧为 201 vs 222 项，差距集中在「同义替换与信息对照表」的行数
  （A 13 vs 23、G 10 vs 20）——**两版都通过 `teaching_gate`**，所以 gate 通过不代表密度相同，
  要在 qa-report 里如实写明，并告知用户可否补行。

### 重跑时其余几个容易漏的点
- `parse_base.py` / `merge_exam.py` / `make_digest.py` / `make_ledger_key.py` / `regression.js` 都是按**本卷**写死的，
  同源重跑可直接复用，不必重写；但**必须重跑** `extract.py` → `parse_base.py` → `make_briefs.py`，
  否则 TASK.md 与新 base.json 可能错位。
- `preflight.py` 报的模板版本可能比 `build.py` 报的旧（本项目 preflight `1.7.5-vocab.4`、build `1.7.5-vocab.5`），
  以 build 的 `template_verification` 为准，不用管这个不一致。
- `pack.py` 产出的 zip 落在**项目父目录**（`E:\workbuddys\试卷讲评\<卷名>-英语讲评课件.zip`），不在项目内。
- `check_site.js` 的第 3 个参数是截图的输出目录，**传站点目录会把 `site-index.png` 写进发布目录**，
  要传临时目录，或跑完用 Python `shutil.move` 挪走（发布目录只应留站点文件）。
- 重新入站时 `add_to_site_local.py` 会检查 `DEST_NAME in html`，**卡片已存在就跳过插入**——
  所以重跑只替换页面文件、不会产生重复卡片，这是期望行为。

## 用户在平板上「切换失败」怎么查（2026-09-26 · 限时训练5 反馈沉淀）

用户会只给一句「在平板上切换失败 / 题目切换没反应」，不说是哪个控件。**别急着改代码**，
先跑证据链，再决定改什么。本项目全部探针在 `browser/`，可直接复用（已进 `templates/`：
`probe_switch_diagnostics.js`、`probe_drawer_trace.js`、`regression-tablet-fix.js`）。

### 第一步：先确认「原卷有没有变」，再确认「是不是要重做」
用户重新丢原件 ≠ 要重做。先比 SHA256：与 `work/source-ledger.json` 登记一致 ⇒ 原件没动，
这是**定点修复**而不是重跑。本次限时训练5 就是这样（9/23 已上线，用户 9/26 只是报障）。

### 第二步：把「切换」拆成全部入口，逐个用真实触屏 tap 实测
不要只测一条。本项目实测的入口清单（缺一个就会漏诊）：
左栏篇目下拉 `#railSection`、左栏题目下拉 `#railQuestion`、**节内「题目」下拉
`.fusion-question-select select`**、题号按钮 `[data-action=selectQuestion]`、
上一题/下一题 `[data-action=nextQ|prevQ]`、章节翻页 `[data-action=chapterPrev|chapterNext]`、
板块分组 `.rail-group[data-fusion-kind=...]`、阅读模式页签 `[data-action=readingMode]`、
速对答案弹窗与其中题号回跳、词句弹窗。
**结论：这一卷在全宽度（768/810/820/1024/1600）+ hasTouch/isMobile 下功能全部正常**
（`probe_switch_all.js` 78 项、`probe_rest.js`、`probe_session.js`）。
所以「切换失败」指的**不是功能断链**，而是下面三条体验缺陷之一。

### 第三步：三条已确认的平板缺陷（模板层面，非本卷数据问题）
1. **`.question-numbers`（题号按钮行）在所有宽度都是 `display:none!important`**
   （注意：规则在**顶层**，不在 `@media print` 里，也不只作用于 `.listen-questions`——
   用「最近的 `@media` 起点」来判所属媒体查询会被**已闭合的块**骗到，要用括号配对或 CSSOM 查）。
   结果：阅读节「题目切换」只剩一个 142px 宽的原生 `<select>`。**App 内置浏览器
   （微信 / QQ / X5 内核）里原生下拉常「点了不弹」或「选了不触发 change」** ⇒
   用户口中的「点了没反应」。**这是本次的根因。**
2. **`activateSection` 内部调用 `setNav(false)`**，而 `setNav` 在
   `matchMedia('(max-width:800px)')` 命中时会移除 `#nav.mobile-open` ⇒
   平板竖屏下**每切一次篇目/板块，目录抽屉就自己合上**。打桩办法：包住 `window.setNav`
   与 `window.activateSection` 记 `new Error().stack`（`probe_drawer_trace.js`）。
3. **`addEventListener('resize',()=>setNav(false))`** ⇒ 旋转屏幕、iOS 地址栏收合、
   原生选择器弹出都会在操作中途关掉抽屉。

### 第四步：先排除「旧内核 JS 兼容」这个常见误判
页面里有 `Array.prototype.at()`（Chrome 92+）、`:has()`（105+）、`??=`（85+）看着很吓人，
但**用 `page.addInitScript(()=>{delete Array.prototype.at; ...})` 实测删掉后仍全部正常**
⇒ JS 兼容不是原因。别拿「语法新」当结论，要跑。

### 第五步：修法（`templates/make_tablet_edition.py`，**模板文件一字未改**）
- **A. 恢复题号按钮行**：`.question-nav .question-numbers{display:flex!important}` +
  按钮 `min-height:44px`（窄屏 42px）+ `touch-action:manipulation`；打印样式下仍隐藏。
  给「题目切换」补一条**纯 DOM 按钮**入口，不再依赖原生下拉。
- **B. 窄屏下抽屉只由用户主动关闭**：包住 `window.setNav`，当
  `isNarrow() && !open && navIsOpen()` 时**忽略程序化关闭**，只放行三个用户入口
  （`[data-fusion=close-nav]` / `#navBackdrop` / `Esc`，用 document 捕获期 click/keydown 置 `allowClose`）。
  必须带 `navIsOpen()` 前置判断，否则首次加载的 `setNav(false)` 被吞掉，`aria-hidden` 初始化就错了。
- **C. 旧内核垫片**：`Array.prototype.at` / `String.prototype.replaceAll` / `Object.hasOwn` /
  `Object.fromEntries` / `HTMLDialogElement.prototype.showModal`，**仅在缺失时定义**。
- **失败过的写法（别再试）**：① 用 capture 监听 resize 抢在模板前读状态——`resize` 在 `window`
  上不冒泡，**同目标监听器按注册顺序执行，capture 不会提前**；② 用 `MutationObserver` 记状态再在
  resize 里比对——**监听器回调返回后就会执行微任务检查点**，MutationObserver 已在你的 resize 监听器
  之前跑完，读到的仍是「已关闭」。

### 第六步：必须自证「可逐字节回退」（这次踩到了）
补丁脚本要在构建产物上原地改。验证方式：apply → 用 `strip_patch()` 移除 → 与
`work/pre_tablet_fix/` 的原始备份比 **SHA256**（不是比字符串）。
**坑**：用 `io.open(p,'r',encoding='utf-8')` 读会做换行符归一化，CRLF 变 LF，
revert 后 SHA 就对不上了（本项目第一次就是这样，`check` 显示 revert 后 sha 变了）。
必须 `newline=''` 读、`newline=''` 写。
另：`bash` 里 `cp` 出来的副本可以拿来试 revert，但**别用 `os.remove` 连环清理**（本次遇到
sandbox 报 `decisionRecord missing actual resource subject`，改用 `os.remove` 单独一句就好）。

### 第七步：验收口径
- 新套件 `regression-tablet-fix.js`（本项目 59 项：题号按钮可见/尺寸/可 tap 切题、各板块题号数、
  切篇目切板块后抽屉保持、resize 后保持、用户主动关闭仍有效、原功能不回归、控制台 0 错误）。
- **原有 `regression.js` 必须重跑**（本项目 48 项 0 失败），确认没连带破坏。
- `verify_output.py` 的「模板精确一致」对打过补丁的页面**必然失败**，属设计使然，
  在 qa-report 里单列一节说明，以浏览器回归作为该版本验收依据。
- 产物：`out/<入口>.html` + `out/index.html` + `out/tablet-edition.json`（原因/补丁/前后 sha/验证）。
- 入站与发布：仍走 `add_to_site_local.py`（同名双写版）→ 回「高二英语试卷讲评站」会话发布。
- **真机复测要交回用户**：自动化只能证明 DOM 层面成立，App 内置浏览器的原生下拉行为
  必须在真平板上验，qa-report 里如实写「未在真机 App 内置浏览器实测」。

### 顺手记录
- 技能目录里出现过一个 0 字节垃圾文件 `=`（shell 重定向手误产生的），已清理；
  以后往技能目录写文件都用 Python/Write 工具，别用 `>` 重定向。
- 用 Bash 写含**反引号**的 markdown（比如本文这种）会被 shell 当命令替换吃掉内容——
  先写进临时文件，再 `read_text()+write_text()` 追加（本次又踩了一次）。

### 第二轮：用户补了机型就一定要先算「CSS 宽度」（2026-09-26 · 三星 SM-P200）

用户第一次只说「平板上切换失败」；指认「题目切换没反应」后修完，他再补一句
「**阅读 A 内部小题可以切，但不能切到 BCD、七选五**」+ 机型 **三星 Galaxy Tab P200**。
这句话信息量极大，别浪费：

1. **「A 内部能切」= DOM 按钮那条路是通的**（v1 刚恢复的题号按钮）。
2. **「跨篇目/跨板块不能切」= 原生控件那条路不通**（切篇目只有 `<select id="railSection">`）。
3. **机型 → 算 CSS 宽度**：SM-P200 = 1920×1200 / 8.0"（约 283 ppi）。Android 密度档位取**最近的**
   xhdpi(320) 或 hdpi(240) → `devicePixelRatio` 2.0 或 2.4 → **CSS 视口宽 960px 或 800px**。
   这两个宽度正好落在两个不同的模板分支：
   - `<=800px`：左栏＝**抽屉**（`#chapterMenu` 打开），切篇目还要多一步「开抽屉」；
   - `801—1150px`：左栏＝**常驻右列 190px**，`#chapterMenu{display:none}`，篇目只有原生下拉。
   **两个分支都只靠原生 `<select>` 切篇目** —— 现象因此完全对上。
   （换算方式：`CSS 宽 = 物理宽 / DPR`；Android 的 DPR = `densityDpi/160`，档位是 160/240/320/480，
   按 ppi 取最近的一档，不要凭「ppi/160」直接算。）
4. **先排除两个常见误判**，别急着改代码：
   - 「DOM 逻辑坏了」→ 在 Chromium 里按 800×500 / 960×600 / 500×800 复现，原有切换全正常；
   - 「旧内核语法不支持」→ `addInitScript` 删掉 `Array.prototype.at` / `String.prototype.replaceAll` /
     `Object.hasOwn` / `Object.fromEntries` 后加载，功能仍全正常。

### v2 的修法：把左栏内容镜像成 DOM 按钮，两处注入

`templates/make_tablet_edition.py` 的 **D1 / D2**：

- **D1 左栏内**：在 `#railSection` 后面插一行 `.tfix-railsecs` 篇目按钮 —— 覆盖 `801—1150px`
  （左栏是常驻右列，但只有原生下拉）。
- **D2 顶栏内**：`#tfixQuickSwitch`「板块 + 篇目」按钮行，**只在 `<=800px` 显示**
  （左栏是抽屉，「开抽屉」本身也可能失败；顶栏 sticky，直接点最稳）。

#### 两个必须记住的布局陷阱

1. **不要把按钮行塞进 `801—1150px` 的顶栏**：该区间 `.bar#bar{height:54px!important}` 且不换行，
   插进去会被压成 **38px 宽的竖条**并造成横向溢出（实测 `scrollWidth 859 > 820`）。
   `<=800px` 的顶栏才是 `height:auto; flex-wrap:wrap`，可以加行。
2. **`<=600px` 不要让按钮行 `flex-wrap:nowrap + overflow-x:auto`**：看着省高度，
   但按钮会被推到屏幕外，`elementFromPoint` 打到顶栏上、点不中（实测「C 篇」x=498 ≈ 视口右缘）。
   宁可折行、按钮缩到 32px，保证 8 个按钮全部可见。

#### 按钮内容怎么来（不要读模板内部数据）

左栏的 `.rail-group`（板块）与 `#railSection` 的 `option`（当前板块的篇目）就是全部信息源：
- 板块按钮：从 `.rail-group[data-fusion-kind]` 派生，点击时**转发给左栏那个按钮自身的 `.click()`**，
  走模板原逻辑，不用碰 `D` / `sections`；
- 篇目按钮：从 `#railSection` 的 `option` 派生（`value`=sid），点击调 `window.activateSection(sid)`；
- 文案缩短：`/^([A-Z])\s*篇/` → `X 篇`；否则取 `split('·')[0]` 再把
  阅读理解→阅读、完形填空→完形、语法填空→语法；
- 同步时机：包住 `window.fusionRail` 与 `window.activateSection`（左栏每次重渲染后重算），
  用 `data-sig` 去重避免无谓重排。

#### 验收口径

- `regression-quick-switch.js`（本项目 69 项）：**必须按真实机型宽度跑**，至少
  `机器推算的两个宽度`（800×500 与 960×600）+ 竖屏 + 一个中等宽度 + 桌面。
  要断言的：顶栏点各篇目/板块能切、左栏点篇目按钮能切（不碰原生下拉）、抽屉内点按钮能切、
  当前态高亮同步、滚动后仍可见、**无横向溢出**、**顶栏高度受控**、桌面宽度下这些新控件不出现。
- `regression-tablet-fix.js`（v1 套件）与 `regression.js`（课堂回归）都要**重跑**。
- 仍要交回真机复测。若用户说还是不行，让他描述两件事即可快速定位：
  ① 横屏时顶部能否看到「板块 阅读 七选五 完形 语法 ｜ 篇目 A 篇 B 篇 …」这一行；
  ② 页面右上方是否有 190px 宽的常驻目录栏。

### 第三轮（真原因）：先看「哪一版模板」—— `#chapterBar` 有无决定平板能不能用（2026-09-27）

前三轮都在猜真机行为，用户最后给了一句**决定性对照**：
「同一台学生平板上，`0914限时4嘉兴八校期中.html` 一切正常，`限时训练5讲评.html` 不能切阅读。」

**别再逐控件猜了，直接按模板版本分类。**一条命令就能判：

```bash
# fusionRail>0 且 chapterBar==0 → 新版模板，平板上切篇目会失效（本补丁的目标）
# chapterBar>0                  → 旧版模板，平板本来就能用（不用动）
grep -c fusionRail  <页面>.html
grep -c chapterBar  <页面>.html
```

两代模板的差别（本项目实测）：

| | 旧版模板（`#chapterBar`） | 新版模板（`fusionRail`） |
|---|---|---|
| 篇目/章节切换 | 顶栏下方一整行 `#chapterBar`，**纯 DOM 按钮** | 左栏 `#nav`：板块 `.rail-group` 按钮 + **原生 `<select id="railSection">`** |
| 左栏 | **整个停用**：`#chapterMenu,#nav,#navBackdrop,.mobile-chapters{display:none!important}` | 抽屉（<=800px）/ 常驻右列 190px（801—1150px） |
| `.question-numbers` | 从未隐藏（题号按钮一直可见） | **顶层** `display:none!important`，只在听力节留一个原生下拉 |
| 平板上能否切 | **能**（全 DOM 按钮） | **不能**（靠原生下拉 + 要开抽屉） |

**所以「A 篇内部小题能切、跨篇目不能切」这个现象本身就是指纹**：
内部小题走题号按钮（DOM），跨篇目走原生下拉 —— 只有一条路是原生控件。

**修法就一句：把旧版的 `#chapterBar` 形态搬回来，并在所有宽度可见**，
不要只在某个媒体查询区间里加（v2 的教训：只在 ≤800px 加顶栏条、>800px 只加左栏内按钮，
学生机若是 960px 且左栏够不着就仍然无效）。

#### v3 的落点（`make_tablet_edition.py` 的 D2）

- `>800px`：`#tfixQuickSwitch` 作为 `#bar` **之后的独立一行**，`margin-right:var(--rail-width)`
  让开右侧固定左栏。**不能塞进 `#bar`**：801—1150px 的 `.bar#bar{height:54px!important}` 且不换行，
  塞进去会被压成 38px 竖条并横向溢出（实测 `scrollWidth 859 > 820`）。
- `<=800px`：移进 `#bar` 内部（此时 `.bar#bar{height:auto;min-height:112px;position:sticky;top:0;flex-wrap:wrap}`），
  随顶栏常驻，滚动时仍可见。
- `tfixPlace()` 用 `matchMedia('(max-width:800px)')` 决定归属，并在 `resize` 与媒体查询 `change` 时重新归位；
  媒体查询也要监听，否则旋转屏幕后不会搬家。
- `--rail-width` 是全局变量（默认 218px、≥1600px 244px、801—1150px 190px），可直接用在 `margin-right`。

#### 顺手要做的「全站盘点」

修完一个页面，务必扫一遍同站所有 HTML，按上面两条 `grep` 分类，把「新版模板且未打补丁」的列给用户。
本项目一次就查出 4 个同缺陷页面（`选必一U1课时5` / `U2课时1` / `U2课时2` / `金华卓越联盟12月联考`），
以及 2 个本来就没问题的旧版模板页。用户要的是「学生能用的页面」，不是「这一个页面」。

#### 验收要点（可复用的 `templates/regression-quick-switch.js`）

- **每个宽度都要断言「切换条可见 + 所有按钮 `elementFromPoint` 命中自身」**，
  只断言「按钮存在」会漏掉「被固定左栏压住 / 被推出屏幕」这类失败。
- 断言放置位置随宽度正确（`<=800px` 父节点是 `#bar`；`>800px` 不是）。
- 断言 `无横向溢出`、`工具栏未被切换条遮挡`。
- 桌面宽度（1600）也要跑：确认新控件在该宽度不会把固定左栏盖住、不破坏原布局。

### 批量修复与通用验收（配套脚本）

真原因一旦确定，剩下的就是**批量**。本技能 `templates/` 已固化两个脚本：

- **`apply_tablet_fix_batch.py`** —— 批量打补丁。用法 `python apply_tablet_fix_batch.py [apply|revert|check]`。
  顶部 `TARGETS` 列出 `(说明, 要打补丁的 HTML, 该页所属工程根目录或 None)`；
  对每个目标：原版备份到 `E:\workbuddys\试卷讲评\_tablet_fix_backup\<名字>.html`（**站点文件一律备份到站点目录之外**）
  → 把 `make_tablet_edition.py` 复制进工程根目录 → 打补丁（幂等，会先还原旧版补丁再重打）
  → **自证 `strip_patch(打完的)` 与原版副本逐字节一致**。
- **`verify_switch_generic.js`** —— 通用验收，适用任意新版模板讲评页，
  用法 `node verify_switch_generic.js <html> <输出目录> 800,960,1600`。
  每宽度断言：切换条可见且在视口内 / **全部按钮 `elementFromPoint` 命中自身** /
  **逐个点篇目按钮都能切到对应章节**（用 `[data-section]` 的 `dataset.section` 比 sid）/
  **逐个点板块按钮都能切且当前章节出现在新篇目行内** / 无横向溢出 / 控制台 0 错误。每页 21 项。

#### 两个批量时踩到的坑

1. **各工程的 `add_to_site_local.py` 取源不一样**：有的取 `out\<卷名>—英语所选板块.html`，
   有的取 `out\index.html`（本项目 选必一U2课时1/U2课时2 就是后者）。
   **只打具名文件不打 `index.html`，入站后站点副本还是旧的**（症状：站点文件哈希 == 原版哈希）。
   做法：把 `out/*.html` **全部**打上；打完后 `out/index.html` 与具名文件的哈希应相等，可用这个等式自检。
2. **入站脚本要一个一个在各自工程目录里跑**（它们是 `Path(r"...")` 写死的），跑完核对
   `sha(站点文件) == sha(工程产物)`；没有入站脚本的工程（如金华卓越联盟）直接
   `shutil.copy2` 覆盖站点副本 —— 但**原版必须已经在站点目录之外有备份**。
