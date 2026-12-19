---
name: 读后续写极简分析02
description: 把一篇（或多篇）读后续写材料做成**单文件双栏互动课件**「读后续写练习」——左栏六卡（角色特征含环境 / 主题 / 场景情节推测 / 场景挖空 / 官方范文赏析 / 写作微技能通用词块填空）＋原文卡，右栏六栏带圆圈数字的目录手风琴（点标题即左栏跳转，点按钮揭晓答案并回填左栏），范文逐句配音、中文翻转卡、背诵只留动词、左栏「答案全部显示」、顶栏一键导出 Word 学案（后附参考答案）。当用户给出读后续写原文＋两个段落开头语（最好还有官方范文），要求"做成双栏互动课件 / 读后续写练习网页 / 极简分析版互动页 / 点击揭晓答案的续写课件"时使用。硬约束：挖空只挖实义动词（绝不挖 be/助动词，had done 只挖 done）；通用词块不给首字母、必带中文翻译、来源只写 P1场景1/范文；全页不得出现教师辅助提示语；揭晓只把所填词变红。
agent_created: true
---

# 读后续写极简分析02（读后续写双栏互动课件）

> 本文件是 **2026-10-11 定稿版《读后续写练习》**（两篇：Leo 与钢琴老人 / Phil 与 Otto）的**完整复刻规范**。
> 模板、数据、脚本都在本技能里。**照做即可，不要重新设计版式、不要手写 HTML。**
> 与近邻技能的分工：要"教师带着一步步走"的过程性互动页 → `continuouswriting-互动`；要下发印制的成稿资料 → `continuouswriting01`；**要这篇"极简分析 + 挖空 + 词块 + 一键 Word 学案"的课件 → 本技能**。

---

## 一、成品长什么样（先认清）

- **单文件 HTML**（含全部音频 base64，约 0.8 MB），文件名固定 `读后续写练习.html`。
- **顶栏**：篇目切换（多篇时 第1篇/第2篇）＋ `📄 学案 Word` ＋ `⛶ 全屏`；右侧悬浮工具条：手写标注 ✎、字号 Aa（22–48px）、背景 ▣（白/黑/蓝/绿/粉，默认绿）。
- **双栏 7:3**（左宽右窄），各自独立滚动。
- **左栏卡片**（自上而下，序号即卡片上的中文序号）：
  | 序号 | 卡片 | id | 作用 |
  |---|---|---|---|
  | — | 原题与原文 | `ogbox` | 提示句1/2＋出处＋原文，可「收起原文」 |
  | 一 | 角色特征（含环境） | `chcard` | 每个角色 4–5 条特征句，**核心动词挖空**，揭晓后出绿色「情绪／特征词」 |
  | 二 | 主题 | `thcard` | 主题句＋走向＋思维导图（点右栏「主题答案」揭晓） |
  | 三 | 场景（情节推测） | `sccard` | 每段核心情节＋3 个「场景N　四字标题」 |
  | 四 | 场景挖空练习 | `flcard` | 每场景 3 个 Version 的续写句，**动词挖空**＋中文译文 |
  | 五 | 官方范文赏析 | `mcard` | 成段范文，点句翻转成中文，动词常显红 |
  | 六 | 写作微技能 · 通用词块填空 | `sumcard` | 5 组功能词块 × 3 条，纯下划线挖空＋中文翻译 |
- **右栏目录**：带圆圈数字的手风琴，**6 栏**：`1 角色特征｜2 主题线索问题｜3 情节推测｜4 场景多版本｜5 范文赏析｜6 短语精华`。
  - **点栏标题文字 → 展开本栏 ＋ 左栏平滑滚到对应卡片 ＋ 金色闪光 1.4s**（`secJump`）。**绝不能要求用户先点下面的按钮才跳。**
  - **点角色名**（`1 Leo …`）→ 左栏滚到该角色块并闪光，**不揭晓答案**（`jumpCh`）。
  - 点任意按钮揭晓：左栏同步回填答案并滚动定位。
- 三处「答案全部显示／隐藏」总按钮：`#bch`（角色）、`#bfill`（挖空）、`#bsum`（词块）。

---

## 二、正确流程（照顺序做）

### 步骤 0　收齐输入
原文（分段）· 两个段落开头语 · **官方范文**（有就逐句用，没有才自写）· 出处（如"湖北省武汉市2027届高中毕业生九月调研考试"）· 篇数（本篇是第几篇）。

### 步骤 1　抽/写数据 `data.js`
```bash
PY3=/Users/sunsanwu/.workbuddy/binaries/python/versions/3.13.12/bin/python3
SK=~/.workbuddy/skills/读后续写极简分析02
# 以旧成品为底改新篇 → 先反抽数据
$PY3 $SK/scripts/extract_data.py --html 旧成品.html -o data.js
# 全新一篇 → 复制示例数据再改
cp $SK/templates/demo-data.js data.js
```
`data.js` 必须是 `const E=[ … ];`，每篇一个对象。**字段清单与逐字段说明见 `references/schema.md`**（改数据前必读）。参照 `data.js` 里两篇现成样本改，**不要新造字段名**。

### 步骤 2　配音 → `snd.js`
```bash
PY=/Users/sunsanwu/.workbuddy/binaries/python/envs/default/bin/python   # 只有这个环境装了 edge_tts
$PY $SK/scripts/gen_audio.py --from-data data.js -o snd.js
# 多篇分次做时保留已有音频：
$PY $SK/scripts/gen_audio.py --from-data data.js -o snd.js --merge 旧snd.js
```
默认 P1 段男声 `en-US-GuyNeural`、P2 段女声 `en-US-AriaNeural`、`rate=-5%`，ffmpeg 压成 24k 单声道再 base64（自动用 `generatevoice` 技能自带的 ffmpeg）。**音频键 = 数据里 `model[].k`**，不要手工改名。

### 步骤 3　拼装成品
```bash
NODE=/Users/sunsanwu/.workbuddy/binaries/node/versions/22.22.2-6/bin/node
$PY3 $SK/scripts/build.py --data data.js --snd snd.js --node $NODE -o 读后续写练习.html
```
脚本会把 `const E=/*__DATA__*/[];` 和 `/*__SND__*/{}` 两个占位替换掉，并先用 `node --check` 验数据语法。

### 步骤 4　强制自检（不绿不交）
```bash
$PY3 $SK/scripts/verify_data.py --data data.js --snd snd.js --html 读后续写练习.html --node $NODE
```
逐项断言见 `references/checklist.md`：**空数==答案数、0 个 be/助动词空、词块无首字母、来源写法、音频键一一对应、成品 HTML 不留教师提示语、锚点 id 与函数齐全、双栏 7:3**。退出码非 0 就必须改到绿。

### 步骤 5　浏览器抽查（≥2 项）
用 Playwright（msedge）或直接打开：①点右栏标题「角色特征」→ 左栏是否跳到该卡；②点 `答案全部显示` → 是否只把所填词变红；③点 `📄 学案 Word` → 是否下载 .docx 且末尾有「参考答案」；④点范文句是否翻中文。

### 步骤 6　交付
交付**单文件 HTML**（`读后续写练习.html`）。Word 不预先给，由用户在页面上按需一键导出。

---

## 三、硬性铁律（违反即退回）

1. **挖空只挖实义动词**：绝不设 be/am/is/are/was/were/been/being、have/has/had、do/does/did、will/would/shall/should/can/could/may/might/must 的空；`had done` **只挖 done**，不挖 had。
2. **每空下划线数 == 该题答案词数**（多空按顺序对应）。
3. **通用词块 5 组 × 3 条**，标题是"如何表示××"这类**功能类**；只收**可迁移词块**——`walked to the front desk`、`the dusty piano` 这类具体动作/具体物一律剔除。
4. **通用词块不给首字母**：一律纯 `______`，**不许出现 `d___` 这种首字母提示**。
5. **通用词块每条必带中文翻译**（如 `take a ______ ______` → 深吸一口气）。
6. **来源只写短标签**：`P1场景1` / `P2场景3` / `范文` / `原文`，不写 "P1 场景1 V2｜范文 ✔「…」" 这种长串。
7. **揭晓只把所填的词标红**（`.fw`），其余字保持原色。
8. **全页不得出现教师辅助提示语**——例如"每一组＝一类通用词块（脱离本文也能套用）""点任一条只揭晓这一条""先读特征句猜核心动词""点英文句＝翻成中文"等操作说明，一律不要。界面只留任务性文字（如"找出不同角色（包括环境）的特征描写："）。
9. **角色特征板块必须在最前**（一、角色特征），且**必须包含环境**这一类角色（第 3 个角色常写"环境·××××）。
10. **栏宽固定 7:3**；左栏序号 一~六 连续，右栏目录固定 6 栏。
11. **音频只做范文逐句**（不整篇朗读），P1 男声 / P2 女声。
12. **不引入任何外部依赖**（无 CDN、无外链字体/图片/音频），单文件离线可用。

---

## 四、坑位（做错过，别再犯）

| 坑 | 现象 | 正确处理 |
|---|---|---|
| 删"提示行"没改上一行结尾 | 上一行以 `'+` 结尾，删行后变成 `'…' + e.chars.forEach(…)`——**语法合法但语义错**，字符串里多出 `undefined` | 删行时把上一行尾部 `'+` 改成 `';` |
| 删行连声明一起删 | `let b1='…提示语…';` 整行删掉 → `b1 is not defined`，整页白屏 | 删提示语后补回 `let b1='';` |
| 板块太高用居中滚动 | 目标元素顶部被顶出视口（实测 top = −680） | 高板块用 `block:'start'` |
| 平滑滚动距离大 | 截图/断言在 900ms 时读到中间态 | 等 ≥2200ms 再断言 |
| 挖空写到 be 动词 | 用户直接退回 | 跑 `verify_data.py`，它会拦 |
| 词块来源写太长 | 用户直接退回 | 只写 `P1场景1` / `范文` |
| 词块给了首字母 | 用户直接退回 | 纯 `______`＋中文翻译 |
| 音频键与 `model[].k` 不一致 | 页面上"缺音频"警告、跟读无声 | 键一律 `P{篇}_P{段}_{两位序号}`，由 `gen_audio.py` 自动生成 |

---

## 五、文件地图

```
读后续写极简分析02/
├── SKILL.md                      ← 本文件（必读）
├── templates/
│   ├── template.html             ← 母版（含全部 CSS/JS，数据与音频是占位符）★不要改结构
│   ├── demo-data.js              ← 样例数据：Leo 与钢琴老人 / Phil 与 Otto 两篇完整实例
│   └── sents.example.py          ← 手写配音文本源示例（一般不用，走 --from-data）
├── scripts/
│   ├── build.py                  ← 数据 + 音频 → 成品 HTML
│   ├── gen_audio.py              ← Edge TTS 逐句配音 → snd.js
│   ├── verify_data.py            ← 自检（数据铁律 + 成品 HTML 硬约束）
│   └── extract_data.py           ← 从成品 HTML 反抽 data.js
└── references/
    ├── schema.md                 ← 数据字段完整说明（改数据前必读）
    └── checklist.md              ← 交付前逐项打勾清单
```

---

## 六、本机适配（Lenovo / Windows，2026-10-18 全流程实测通过）

原文命令全是 macOS 路径，**照抄会全部报 no such file**。本机统一用这套变量：

```bash
SK="$HOME/.workbuddy/skills/读后续写极简分析02"
PY3="C:/Users/Lenovo/.workbuddy/binaries/python/versions/3.13.12/python.exe"   # build/verify/extract 用（纯标准库）
PY="C:/Users/Lenovo/.workbuddy/binaries/python/envs/default/Scripts/python.exe" # 只有它装了 edge_tts
NODE="C:/Users/Lenovo/.workbuddy/binaries/node/versions/22.22.2-6/node.exe"
WORK="C:/Users/Lenovo/AppData/Local/Temp/cw02"   # 别用默认 /tmp/cw_audio02
```

四步（照抄可跑）：

```bash
cp "$SK/templates/demo-data.js" data.js                      # 或 extract_data.py 反抽
"$PY"  "$SK/scripts/gen_audio.py" --from-data data.js -o snd.js --work "$WORK"
"$PY3" "$SK/scripts/build.py"     --data data.js --snd snd.js --node "$NODE" -o 读后续写练习.html
"$PY3" "$SK/scripts/verify_data.py" --data data.js --snd snd.js --html 读后续写练习.html --node "$NODE"
```

| 原文写法 | 本机状态 / 改法 |
|---|---|
| `PY3=/Users/sunsanwu/.../bin/python3` | 改上面的 `$PY3`（托管 Python，纯标准库够用） |
| `PY=/Users/sunsanwu/.../envs/default/bin/python` | 改上面的 `$PY`；**edge_tts 只装在 venv 里**，裸 Python 会 ModuleNotFoundError |
| `NODE=/Users/sunsanwu/.../bin/node` | 改 `$NODE`；`node` 本身已在 PATH 上，`gen_audio.py` 里 `shutil.which('node')` 能取到 |
| `--work /tmp/cw_audio02` | Windows 下 `/tmp` 会落到当前盘根，**显式传 `--work "$WORK"`** |
| ffmpeg「用 generatevoice 技能自带的」 | 本机**没有 generatevoice**，但 `gen_audio.py` 的 `ffmpeg_bin()` 会回退到 `shutil.which('ffmpeg')`，本机 ffmpeg 在 PATH 上（winget Gyan.FFmpeg 8.0.1），实测正常压缩到 24k 单声道 |

**实测结果（demo-data.js 两篇）**：配音 35 句 / 21 秒 → `snd.js` 710 KB → 成品 HTML **815 KB** → `verify_data.py` **自检全绿**（仅 1 条可接受提示：篇1 `It was Mr. Henderson.` 系表结构无高亮动词）。浏览器实测：双栏 7:3 正常；点「答案全部显示」→ 按钮翻成「答案全部隐藏」、答案回填且**只有所填词变红**，其余保持原色（符合铁律 7）；挖空全是实义动词，无 be/助动词（符合铁律 1）。

**注意**：`gen_audio.py` 默认并发 6、失败重试 3 次，网络差时可能整批失败；`--merge` 时旧 snd.js 必须是 `window.SND={...};` 格式。

