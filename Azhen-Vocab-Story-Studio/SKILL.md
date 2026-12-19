---
name: azhen-vocab-story-studio
description: 英语生词故事工作室：用户给一份英语单词表或英语课件（PDF、Word、课本照片、PPT、一段文字都行），把生词编进一个短故事，做成带英文讲故事配音、中英双语字幕、彩色难词和生词卡的代码动画视频（背景纯图与透明底元素分层生成，横版竖版都能出），再做一个可分享的互动网页：先播视频，播完出生词选择题，星空背景、星座进度。用户说“把这些单词做成故事视频”“用这几个词编个英语动画”“英语启蒙动画 + 单词测验”“按灰姑娘那套流程做”“给这份课件做个单词故事和选择题”时使用；只给单词、没提视频或网页时也可以用，但先问清楚要视频、网页还是都要。单纯查词义、背单词表、只要普通 PPT 课件时不用。
---

# 英语生词故事工作室

把一组英语生词变成三样东西：
1. **故事视频**：约 1 分钟的代码动画（场景背景和透明底元素分层合成），英文配音、中英双语字幕，难词标色，念到时弹出生词卡。横版 16:9 或竖版 9:16。
2. **双语字幕文件**：SRT。
3. **互动网页**：先看视频，播完自动出现生词选择题（看图选词、看英文选中文、原句填空），每题可回听原句，进度是一组逐颗点亮、最后连成星座的星星。

## 这个 Skill 里有什么

| 位置 | 内容 |
|---|---|
| `assets/engine/` | 动画引擎 `engine.js`（所有故事通用，不要改）、页面外壳 `index.html`、`demo.js`、`fx.js`、故事文件骨架 `story-skeleton.js` |
| `assets/example-cinderella/` | 完整示例：故事文件 `story.js`（8 场 5 个场地）、`narration.json`、`quiz-data.json`、`urls.txt`、项目记录 `brief.md` |
| `assets/quiz-template.html` | 生词挑战网页模板（星空、星座进度），由 `build_quiz.py` 填数据 |
| `assets/fonts/ChillRoundGothic/` | 寒蝉圆黑体 Medium / Bold（SIL OFL，可商用、可嵌入网页） |
| `scripts/` | 见下面流程里的命令 |
| `references/production-notes.md` | 制作要点：写故事文件的套路、比例、遮挡、字幕区、等旁白、渲染、字体授权、发布。**写动画前读** |
| `references/prompts.md` | LibTV 出图提示词模板、被内容过滤时的改法。**出图前读** |

安装步骤与依赖见仓库根目录的 README.md。**（本机 Windows 适配 2026-11-27）**：Python 一律用系统 `python`（3.13，装在 `C:\Users\Lenovo\.workbuddy\binaries\python\versions\3.13.12\python.exe`），已装 faster-whisper / numpy / pillow / scipy / scikit-image / fonttools / brotli / ffmpeg / node / npm；本机**没有 zsh / uv**，所有 `.sh` 脚本已改为 bash，用 `bash scripts/xxx.sh` 调用（不要直接执行）。`$CTV` 渲染器目录用 `bash <本 skill>/scripts/renderer_path.sh` 查询，正常返回 `<本 skill>/renderer`。`python3` 一律写 `python`。音效库默认 `~/Documents/Codex/素材库/code-to-video-sounds`（首次用 `python $CTV/scripts/sound_library.py fetch` 联网下载）；playwright 浏览器首次 `new_project.sh` 会自动装到本机。`scripts/doctor.sh` 已改为 bash 版，开工前可跑一遍看环境。

## 流程

### 0. 开工检查

`scripts/doctor.sh` 检查 ffmpeg、node、Python 环境、whisper、渲染器、音效库，不就绪的项会打印安装命令。LibTV 用它自己的 `doctor` 工具确认连通。

### 1. 读入生词

- 从用户给的单词表或课件里提取生词。词很多时挑 8～15 个最适合讲故事的，具体名词、形容词和动作动词优先；把选中的列给用户，没选的也列出来并说明原因，不要悄悄丢掉。少于 4 个词做不了选择题（每题 4 个选项），要告诉用户并请他补几个。
- 每个词记下：词形、词性（n. / v. / adj. / phr.）、在故事里的中文意思（按语境写，例如 slipper 写“（舞会穿的）轻便鞋”）。
- 用户没说时默认：学习者是小学到初中水平，旁白句子短，每句不超过 20 个词。

### 2. 出提纲，等用户确认（第一个关卡）

用一条消息给出：
- **故事**：优先改编公有领域童话或寓言；生词放不进去就原创。一句话梗概。
- **场景表**：6～8 场，每场写地点、画面动作、一句英文旁白（生词用 `[ ]` 标出）、中文翻译。每个生词至少在一句旁白里出现。
- **主线物件**：故事里最有代表性、剪影一眼认得出的一样东西（灰姑娘是玻璃鞋），用于网页的星座和片尾光圈。
- **角色表**：用身份描述，不用知名作品里的专名。
- **画风**：没给就用默认的复古喜剧卡通平涂风。
- **规格**：画幅问清楚发在哪。横屏平台、课堂投屏用 16:9；抖音、小红书、视频号用 9:16。没说就按 16:9。时长约 50～70 秒，以配音实际长度为准。
- **预计消耗**：出图约 25～30 次（设定图 1 张、每个场地 1 张背景、15～20 张姿势图，加上重出），配音每场 1 次。

用户确认后：`scripts/new_project.sh 项目目录 16:9`（或 `9:16`）建好项目，把旁白和生词表写进 `assets/narration.json`（格式照示例）。

### 3. 角色设定图，再等用户看一眼（第二个关卡）

1. 所有图片默认先调用系统自带的生图工具。仅当系统没有可用工具，或自带工具不支持该素材必需的原生透明输出时，询问用户“是否使用 LibTV 插件生成这些图片？”。收到明确同意后才可为这些图片建画布、上传参考图或发起 LibTV 生图。 用户同意后，LibTV 流程从 `doctor` 和 `create_project` 开始。
2. 只出一张**角色设定表**。被内容过滤拦下就按 `references/prompts.md` 的改法换说法，不要原样重试。
3. 把设定图发给用户看长相和画风。后面二十多张图都以它为参考，这一步不对，后面全部白出，所以等用户点头再继续。

### 4. 出背景和姿势图

1. 背景直接生成完整、不透明的纯场景图，每个场地一张，画幅与成片一致。人物、动物、独立道具以及需要移动、替换或叠加的前景元素，直接启用生成工具的透明背景参数输出 PNG，姿势图参考已确认的设定图。若当前工具不支持原生透明输出，按上一步询问用户是否使用 LibTV。
2. 多半会有几张被拦或效果不对：换说法重出一次，再不行就用已有图加代码动作替代，并记进 `brief.md`。
3. 系统工具返回本地文件时，用其绝对路径对应的 file URI（空格等字符做 URL 编码）作为网址。把成功的图写进 `assets/urls.txt`（`B1 网址`、`C01 网址`……），运行 `$PY scripts/fetch_assets.py 项目目录`：下载、背景按画幅裁成画布大小、透明 PNG 保留原始 Alpha 通道。
4. `$PY scripts/contact_sheet.py 项目目录` 出带刻度的联系表，看三件事：
   - 透明元素是否具有真实 Alpha 通道，分别叠在深浅底上检查边缘、空洞和道具完整性；
   - **手持道具的结构对不对**（柄是否连续、两只手是否握在同一件东西上）。AI 常在这里画错，错了就重出；
   - 读出每张图里角色头顶的刻度，算身高系数 `fact`（算法在联系表脚本开头和制作要点第 2 节）。
5. 一张图里有两个体型差很多的角色时，用 `scripts/split_sprite.py` 拆成两层。

### 5. 配音

1. 每场一句，LibTV `synthesize_speech`（`speech-2.8-hd`，音色 `English_Graceful_Lady`），把返回的音频网址写进 `narration.json` 对应句子的 `voiceUrl`。
2. `$PY scripts/voice_prep.py 项目目录`：下载配音、量时长、用 whisper 听写出每个生词实际念到的时刻，写回 `narration.json` 并生成 `page/narration.js`。
3. 看它打印的“原稿 / 听写”对照：有念错、漏念或听写差别大的句子，改写那一句重新合成。

### 6. 写故事文件

只写 `page/story.js` 一个文件，引擎不动。从 `story-skeleton.js`（新项目里已经复制好）起步，对照 `example-cinderella/story.js`，写法细节见制作要点第 1 节。

- **配置**：场地和精灵图、`fact` 身高表、`ground` 地面透视、`sceneT`（每句旁白从哪个故事时刻开始）、`holds`（配音比画面长时让画面等旁白）、标题、片尾光圈的形状。
- **每个场地一个绘制函数**：先列事件时刻常量，声音提示和画面引用同一个常量；姿势切换不补间，用烟团遮住换图再配落位挤压；动作先预备再爆发。
- **安排画面时记住三件事**：角色按 `fact` 和 `gAt()` 统一比例；背景前景有遮挡物时角色站到它后面；脚、手持道具和关键动作都要在字幕框上方（横版字幕框上沿约 y=817，竖版约 y=1500）。
- **至少设计一个这个故事专属的视觉想法**，片尾光圈换成主线物件的轮廓。
- 字体固定：中文寒蝉圆黑体，英文 Fraunces。用户要换中文字体时先查授权（制作要点第 7 节）。

### 7. 渲染与检查

```bash
export PLAYWRIGHT_MODULE=$PWD/node_modules/playwright         # 在项目目录里
node $CTV/scripts/preview.mjs page 8 <8 个时刻>                # 先抽帧看构图，反复改到满意
node <本 skill>/scripts/export_timeline.mjs .                  # 导出配音时间轴；旁白互相重叠会在这里报出来
node $CTV/scripts/render_page.mjs page --out build/v1          # 整片渲染，放后台（约 2000 帧要二三十分钟）
python <本 skill>/scripts/mix_voice.py . build/v1/output/page.mp4 build/v1/mix-page.wav 成片/<片名>-v1.mp4
python $CTV/scripts/check_video.py 成片/<片名>-v1.mp4 --sheet 成片/联系表-v1.png
```

- 抽帧时每一场至少看一帧带字幕的画面，确认脚和道具没被挡住。
- 版式审查报内边距不足就按提示加内边距重渲，不要关掉审查。
- 交付时写明没有人耳试听过配音和音乐的音量比例。

### 8. 生词挑战网页

1. 星座：`$PY scripts/constellation.py assets/cut/<主线物件>.png <生词数> build/constellation.json --name <物件>座`。
2. 写 `web/quiz-data.json`（照 `example-cinderella/quiz-data.json`）：
   - `slug`、`title`（中文片名）、`enTitle`、`seconds`（视频秒数）、`footer`（素材与字体来源）、`perfect`（全对时的标题）
   - `lines`：`{"n1": [英文原句, 中文], …}`，与旁白一致
   - `words`：按故事顺序，`{w, pos, m, line, type}`。题型：画面里有清楚对应物的名词或表情用 `pic`（看图选词）；抽象词、形容词用 `mean`（看英文选中文）；原句里不可替代的关键词用 `fill`（原句填空）。三种题型都要有，`pic` 不超过一半。
   - `picHint`：每道看图题一句中文提问；`picSrc`：每道看图题用哪张透明底元素图，如 `{"laundry": "C04"}`
   - `constellation`：上一步生成的内容
3. `$PY scripts/web_assets.py 项目目录 成片/<片名>-vN.mp4`：压缩视频、截封面、题图转 webp、复制配音。
4. `$PY scripts/build_quiz.py web/quiz-data.json web/index.html --local`：先检查数据和素材（词不在原句里、选项凑不满、缺文件都会报错），再生成网页和一份本地预览副本。
5. 用本地服务器打开 `_local.html`，把题目从头答到尾，再看一眼手机宽度；测完删掉 `_local.html`。
6. 用 Artifact 工具发布 `web/index.html`，`files` 带上素材。先发网页和小文件，再单独发一次 `story.mp4`，更不容易超时。

网页的设计是固定的：只有夜晚星空，奶油色答题卡，“① 看故事 / ② 生词挑战”可点击切换，进度用星座。用户明确要别的视觉再改模板，不要每次重新设计。

### 9. 交付与清理

- 交付：成片 MP4、SRT、网页链接（要在分享菜单里开启分享别人才能看），以及 `brief.md` 里的取舍记录：被过滤替换掉的画面、字体来源与授权、没试听的部分。
- 清理中间文件（制作要点第 9 节）；旧版成片问过用户再删。

## 改片

用户指出某一场有问题时：只改 `story.js` 里那一场（或重出那张图后重跑 `fetch_assets.py`），抽帧确认，再整片重渲出新版本号。换了图要重新量那张图的 `fact` 和道具端点。改了旁白要重新合成那一句并重跑 `voice_prep.py`。

## 进度表现的通用规则

进度默认用“星座”：每题一颗星，答对金色、答错暗红，答完连成主线物件的形状。它不依赖故事内容，任何主题和题数都能用。故事本身有很强的计数或倒计时意象时（午夜钟声、豆茎长高），可以在星座之外再加一个专属进度皮肤，但星座始终是默认。
