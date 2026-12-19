---
name: 单词领读网页
description: 把教材词汇表（docx，含音标+词性+释义）做成「单词领读」网页——一个页面三种模式：单词领读（左栏超大词条：**单词 70px、音标 42px、汉语释义 35px，英文:汉语=2:1**；**单词按音节切块上色 + 右上角带圈序号 ①②③，短语不划分**；顶部**手动输入「每词读几遍」「间隔几秒」** + **显示中文 / 彩色音节**两个开关；右栏词表读到即高亮）、单词全解（词形变化 / 短语 / 例句填空，例句带朗读）、单词默写（听写 + 汉翻英，可批改、得分），左侧可收缩单元目录。交付主页面（+audio_w/ 领读音轨、audio/ 例句音轨）与自包含「单文件版」HTML（音频全内嵌，可直接发人）。支持**整册多单元**与**只做一个单元出独立单页**两种形态。中文别名"单词领读 / 带读网页 / 单词全解 / 单词默写 / 词汇领读 / 大字领读 / 音节划分 / 跟读 / 加一个单元"。当用户给出词汇表 docx 并要求做成可点击朗读、自动翻页、大字显示的领读页面，或要求给已有页面**新增某个单元**、要求**单词分音节带序号**、要求**可设置朗读遍数与间隔**时使用。技能内含词表抽取器、例句导入器、音节划分器、并发配音器、单文件打包器、四套自测与页面结构规范，给词表即可产出。
agent_created: true
---

# 单词领读网页（词汇表 → 大字领读单文件网页）

## 何时使用
用户给一份**教材词汇表 docx**（词条格式：`word /ipa/ 词性 释义`，续行是另一词性），
要求做成**可点击朗读的领读网页**：大字显示、自动翻页、声音跟着高亮走。
典型说法：「单词领读」「带读网页」「点击就开始读，读到哪个哪个亮」「大字显示 + 读音」。

**与相邻技能的分工**（别混）：
- `kebiao` = 词汇**闯关测验**（随机抽题、判分）
- `vocabularytestvoice` = 词汇闯关**加读音**（点击朗读、听音写词）
- `单词领读网页`（本技能）= **课堂带读**，一遍遍顺序读、大字投影

## Windows 运行环境（本机已适配，2026-11-23）

- 解释器：`python` / `python3` 均为 3.13.14，`edge_tts` 已安装；`ffmpeg` 在 PATH（gen_lead_audio.py 会自动找）。
- 技能脚本目录：`S="$HOME/.workbuddy/skills/单词领读网页/scripts"`（Git Bash 下 `~` 可用）。
- 下文命令里的 `/Users/sunsanwu/...` 是作者 mac 上的历史示例路径，**照实际工程目录替换**；
  `PY=...` 一律用 `PY=python`，`PYV=python` 即可，无需另建 venv。
- `gen_audio.py [all.json 路径] [audio 目录]`、`fetch_dict.py [输出路径]` 已改为可传参，默认落在当前目录。

## 三步流水线

```bash
# 找词 / 建页用系统 python3（纯标准库，zipfile 直读 docx）；配音用装了 edge-tts 的 venv
PY=python
S=~/.workbuddy/skills/单词领读网页/scripts

# 1) 词表 docx → wordlist.json（按单元分组：w / ipa / body / star）
$PY $S/extract_wordlist.py "高中译林版新教材词汇表（每页一单元）.docx" wordlist.json

# 2) 每个词条出「男声+女声连读」mp3 → audio_w/u{单元}_{序号}.mp3
$PY $S/gen_lead_audio.py                 # 按 wordlist.json 产音频，可重复跑（断点续跑）

# 3) 把 wordlist.json 内联进页面（页面骨架见下面「页面结构规范」）
```

**`scripts/` 清单**（已成套，拿到就能跑）：

| 脚本 | 作用 |
|---|---|
| `extract_wordlist.py` | 词表 docx → `wordlist.json`（`UNIT_MAP` 白名单 + 词头反推切分） |
| `gen_lead_audio.py` | 领读音轨 `audio_w/u{单元}_{序号}.mp3`（男+女连读） |
| `gen_audio.py` | 例句音轨 `audio/{行号}.mp3`（跳空例句） |
| `import_example_unit.py` | 《词汇短语例句应用 <单元>.docx》→ 追加 `all.json` 例句行 + `unit_extra.json` 覆盖表 |
| `fetch_dict.py` | 有道抓音标/释义 → `dict_cache.json`（前 6 单元的 `dict2.json` 由此而来） |
| `vocab_logic.py`／`mark.py` | `build_web.py` 的依赖（释义推导 `build_hzh`、词形变化 `build_wf`、行定位 `locate`） |
| `gen_syllables.py` | 词表 → `syl.json` 音节划分表（已核对词库优先，其余规则初稿 + 待核对清单） |
| `syllables_db.json` | **人工核对过**的音节词库（累积复用，新词核对后往里追加） |
| `build_web.py` | 数据内联 → 页面；**输出名/封面文案可在文件头 `OUTNAME / BOOK_TITLE / BOOK_SUB` 改，或用环境变量覆盖** |
| `inline_audio.py` | 内嵌 `audio_w/` → 自包含单文件版 |
| `check_web.py` | 网页合规检查（词条数/音标/释义/词形变化 + **音节拼接、短语不划分、syl.json 覆盖**） |
| `test_reader.js`／`test_visual.js`／`test_dict.js`／`test_single.js` | 四套自测（见文末） |

## ★ 0.5 只做一个单元（独立单页版，2026-11-22 定稿）

用户手上只要某一册某一单元的领读页（不发整册）时走这条，比 §0 轻：

```bash
PY=python
S=~/.workbuddy/skills/单词领读网页/scripts
SRC=/Users/sunsanwu/WorkBuddy/2026-09-26-08-35-12/vocab     # 既有整册工程（有 dict2.json / all.json）
BK=<新工程目录>                                              # 例：book1u1

# ① 建目录 + 拷依赖（构建脚本、词典、覆盖表、封面图、该单元的领读音轨）
mkdir -p $BK/audio_w $BK/audio $BK/shots
cp $S/build_web.py $S/vocab_logic.py $S/mark.py $BK/
cp $SRC/dict2.json $SRC/unit_extra.json $SRC/home_bg.jpg $BK/
cp $SRC/audio_w/u{单元序号}_*.mp3 $BK/audio_w/

# ② 只留这一个单元的例句行 + 词表
$PY - <<'PY'
import json
U='必修一 Unit 1'; SRC='/Users/sunsanwu/WorkBuddy/2026-09-26-08-35-12/vocab'
rows=[r for r in json.load(open(SRC+'/all.json')) if r['unit']==U]
json.dump(rows, open('all.json','w',encoding='utf-8'), ensure_ascii=False, indent=0)
wl=json.load(open(SRC+'/wordlist.json'))
json.dump({U: wl[U]}, open('wordlist.json','w',encoding='utf-8'), ensure_ascii=False, indent=0)
PY

# ③ 补齐「教材有、例句文档没有」的词条（只有释义，按教材原序号插回）
#    判据：词表 66 条 vs all.json 只覆盖 53 条 → 差 13 条（lie in / rise to / a.m. / pudding …）
$PY - <<'PY'
import json, re
U = '必修一 Unit 1'
rows = json.load(open('all.json', encoding='utf-8'))
wl = json.load(open('wordlist.json', encoding='utf-8'))[U]
have = {r['word'] for r in rows}
add = [{'unit': U, 'no': i, 'word': it['w'], 'pos': '', 'ph': '', 'cn': '', 'en': '', 'zh': '', 'genre': ''}
       for i, it in enumerate(wl, 1) if it['w'] not in have]
merged = rows + add
order = {id(r): k for k, r in enumerate(merged)}
merged.sort(key=lambda r: (r['no'], order[id(r)]))      # 按教材序号穿插；同号保持原有次序
json.dump(merged, open('all.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=0)

ex = json.load(open('unit_extra.json', encoding='utf-8'))
ex[U] = {'ipa': {it['w']: it['ipa'] for it in wl if it['w'] not in have},
         'hzh': {it['w']: re.sub(r'\s+', ' ', it['body']).strip() for it in wl if it['w'] not in have}}
json.dump(ex, open('unit_extra.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('补入', len(add), '条；总行数', len(merged))
PY
#    ★ 这段只适合「单单元工程」——整册工程里 ex[U]=... 会覆盖该单元原有覆盖表，
#      必须先 ex.setdefault(U, {}) 再逐键合并。

# ④ 音节表（见 §3.6）
$PY $S/gen_syllables.py $BK/wordlist.json $BK/syl.json     # 产出后逐词核对 → 抄进 syllables_db.json

# ⑤ 重建（输出名 / 封面文案用环境变量，或直接改 build_web.py 头部三行配置）
cd $BK && VOCAB_OUT="单词领读-必修一Unit1.html" \
  VOCAB_TITLE="译林必修一 Unit 1" VOCAB_SUB="Back to school · 66 个词条" \
  $PY build_web.py

# ⑥ 例句音轨 / 单文件版 / 自测 —— 同 §0 的 ⑥⑦⑧
```

**产出断言**：领读词表条数 = 教材词汇表该单元条数（66）；「多音节词」数 = 单词数 − 单音节词数（48/56）；
「无音节数据」应只剩短语（10 条）；`written` 后的 KB 数与源单元页相当（66 词约 135 KB）。

## ★ 0. 给已有页面「新增一个单元」（2026-09-27 定稿，最常做的活）

页面一旦建好，后续就是**一个单元一个单元往上加**。单元序号 = `UNIT_MAP` 的顺序 = `u{序号}` 前缀，
**所以新单元只能追加在最后，既有单元绝不能重排**（重排会让全部音轨错位）。

### 每次要动的地方（照顺序，八步）

```bash
PY=python   # 找词/建页用系统 Python
S=~/.workbuddy/skills/单词领读网页/scripts

# ① 词表抽取器加一行单元名映射（源 docx 的标题写法 → 页面显示名）
#    extract_wordlist.py: UNIT_MAP 追加 '选择性必修一Unit4': '选择性必修·第一册 Unit 4'
$PY $S/extract_wordlist.py "高中译林版新教材词汇表（每页一单元）.docx" wordlist.json
#    ★ 断言：既有 6 个单元逐字节不变、新单元条数 = 教材词汇表该单元条数

# ② 把新单元的《词汇短语例句应用 <单元>.docx》并进例句集
$PY $S/import_example_unit.py "词汇短语例句应用 选择性必修一Unit4.docx" wordlist.json all.json
#    产出：all.json 追加该单元的「短语-例句」行（行序即例句音频编号）
#         unit_extra.json 写入该单元的 hzh(释义) / wf(词形变化) / ipa(音标) 覆盖表
#    ★ 断言：all.json 前 N 行逐字节不变（旧行零改动）；只对新增行做插入

# ③ 音节表（新单元的词若不在 syllables_db.json 里）
$PY $S/gen_syllables.py wordlist.json syl.json
#    脚本只给初稿 → 逐词核对 → 定稿抄进 $S/syllables_db.json 累积
#    ★ 断言：每个词拼回去 == 词头；短语不入表

# ④ 重建页面（build_web.py 会读 unit_extra.json 覆盖有道词典的缺失项）
$PY build_web.py
#    ★ 断言：未定位 0、释义为空 0；领读词表出现新单元条数；课文短语出现新单元条数；
#            「多音节词」数 = 单词数 − 单音节数；「无音节数据」只等于短语数

# ⑤ 领读音频（男+女连读）→ audio_w/u{新序号}_{n}.mp3     ★ 配音要用装了 edge-tts 的 venv
PYV=python
cd <工程目录> && $PYV gen_lead_audio.py       # 可重复跑，跳过已存在（断点续跑）

# ⑥ 例句朗读音频 → audio/{行号}.mp3（只补新增行，同样用 venv）
$PYV gen_audio.py

# ⑦ 单文件版（内嵌 audio_w 全部音轨）
$PY inline_audio.py 词汇短语闯关.html 单词领读-单文件版.html

# ⑧ 四套自测 + 交付（见文末「自测」「交付」）
```

### 新单元的「释义 / 词形变化 / 音标」从哪来（★ 关键）
新单元**没有有道词典数据**（`dict2.json` 只有前 6 单元的词），所以三样一律以
**《词汇短语例句应用》+《教材词汇表》原文为准**，由 `unit_extra.json` 覆盖 `build_web.py` 的默认推导：

```python
EXTRAF = os.path.join(HERE, 'unit_extra.json')
EXTRA  = json.load(open(EXTRAF, encoding='utf-8'))    # {单元名: {hzh:{}, wf:{}, ipa:{}}}
EX = EXTRA.get(unit) or {}
ipa = EX.get('ipa',{}).get(word) or (DICT2.get(word) or {}).get('ipa','') or ''
hzh = EX.get('hzh',{}).get(word) or build_hzh(...)
wf  = EX.get('wf',{}).get(word)
if wf is None: wf = build_wf(...)     # ★ 用 None 判空，不能用 or——空列表是合法值（=真的没有词形变化）
```

### 例句文档与教材词汇表「对不齐」时怎么办
两份源文件的词条集合**通常不相等**，必须做双向差集：
- **教材有、例句文档没有** → 补一条「只有释义」的词条，保证默写/全解**不丢词**
  （本轮 U4 补了 8 条：unconstrained、vitality、distinguish、exaggeration、metaphor、representative、frost、make allowance for）。
  这类词条**没有例句** → `build_web.py` 里 `if not (en or '').strip(): continue` 不进例句索引；
  `gen_audio.py` 里 `if not text.strip(): return` 不产音轨；渲染时空的「短语」「填空」栏**整块不显示**。
- **例句文档有、教材没有** → 记提示，按教材为准（例句文档的编号可能跳号，如 U4 缺 57–63）。
- **编号一律以教材词汇表序号为准**（`no = wi + 1`）——例句文档自己跳号会导致 triumph/impostor/unforgiving 整体错位 1。

### 单元名写法不一致（`characterize (alsocharacterise)` vs `characterize/characterise`）
用 `cands()` 生成可比对变体：整体 / 去括注 / 斜杠分支 / 去 `also` 前缀，做**双向**匹配。
音标同理用 `ipa_key()` 归一（`'`↔`ˈ`、`:`↔`ː`、只比第一个读音），否则 `kluː` vs `klu:` 这类会误报。

### U4 实测结果（可作为下次的基准）
| 指标 | 值 |
|---|---|
| 教材词汇表条数 | 74（含 5 条短语） |
| 例句文档条数 | 66（缺 57–63） |
| 并入后词条 | 74（补 8 条只有释义）／例句 115／短语行 115／有词形变化 41 |
| 教材词组短语题 | **4 条**（dig up / set sth aside / break with sth / make allowance for） |
| 领读音轨 | u6_0 … u6_73 共 74 个 |

## 1. 词表抽取（extract_wordlist.py）
- docx 正文里，**单元标题行**形如 `必修一Unit 1`、`选择性必修一Unit 2`——用 `re.search(r'Unit\d+$', 去空格去点)` 匹配，
  **不在白名单里的单元必须把 cur 置空**，否则后面的单元会串进上一个单元（实测把 66 条的 U2 串成 210 条）。
- **续行判定**：以词性标记（`n./v./vt./vi./adj./adv./prep./...`）开头，或以 `/` 开头 → 并入上一条。
- **词头切分（2026-09-27 重写，务必照此实现）**：**不要**用手写功能词白名单——
  旧版 `\s+for` 缺词边界，把 `look for|ward to` 切成「look for」、`take a|dvantage` 切成「take a」，
  实测 457 条里 **25 条词头被截断**。正确做法是「**按释义从哪里开始反推词头**」：
  1. 切到第一个**词性标记**（`\b(?:n|v|vt|vi|adj|adv|prep|pron|conj|num|int|art|aux|abbr|pl)\.`）之前；
  2. 再切到第一个**中文/全角括号** `[\u4e00-\u9fff（]` 之前；
  3. 词头若以未配对的 `(` 结尾，把它还给释义（`keep one's head (在困境中)保持冷静`）。
- **音标有两种位置**，得分清：
  - 行首注音（`potential /pəˈtenʃl/ n. …`）→ 音标属于词条；
  - **夹在词头中间**（`due /djuː/ to由于，因为`、`get rid/rɪd/of摆脱…`、`rely /rɪ'laɪ/ on 依赖…`）
    → 音标后面**还跟着词头**（to/of/on），必须接回去，否则词头只剩 `due`/`get rid`/`rely`；
  - **夹在释义中间**（`graduate vi. & vt. 毕业 /ˈɡrædʒuət/ n. 毕业生`）→ 那不算词条音标，
    判据：音标**前面已有中文**就走「无音标」分支。
- **括注分两类**：`(AmE chili)`、`(shot， shot)` 是变形/异体标注要丢；
  `get down to (doing) sth`、`see eye to eye with sb (on sth)` 是语法补语要留。
  判据：**括号内含大写字母或中文/全角标点就丢**。
- **去掉行尾教材页码**（`(12)` 和全角 `（2）` 都要去，页码中间还可能有空格 `（3 ）`）；保留行首 `*`（课标外词汇）标记为 `star`。
- **源 docx 的排版脏字符要顺手清掉**（都在 `clean_tail` 里做，纯文本层的小手术）：
  - `[ \t]+([，。；、）】：])` → 去中文标点前的空格（`n. 怒气 ，怒火`）；汉字之间的空格也去掉（`n. 态 度 ，看 法` → `n. 态度，看法`）。
  - **括号不配对**：教材原件偶有 `n.攻击的）目标，对象；靶子`（少一个左括号），
    用 `fix_paren()` 按「义段（以 `；` 切）」处理——**段内余额为负**才补左括号（补在该段词性标记之后），
    跨义段的合法配对（`adj. 广阔的（指面积；范围）`）不动。
- **★ `fix_paren` / 任何「整行级」清洗都不能作用到含词头的整行**：它会把 `（` 补到**行首**，
  使词头切不出来、该条被并进上一条（实测 `target` 整条消失、unit 变成 65 条）。
  **只对 `rest`（释义部分）和续行调用；改完必须**比对「旧/新词头列表逐条相等 + 条数相等」**。
- 抽完必须交叉核对：把用户**手上那份** docx 也抽一遍，两个文件的同名单元词头列表要**逐条相等**。
- **改切分逻辑不会改变条数**（条数只由续行判定决定）→ 音频下标不会错位；
  但**词头文本变了就得重录那几个词的音频**：删掉对应 `audio_w/uX_Y.mp3` 再跑一次 `gen_lead_audio.py`（它会跳过已存在的）。

## 2. 配音（gen_lead_audio.py）
音色、并发、拼接的坑见 `generatevoice` 技能「大词表批量配音」一节，要点：
- **英式**：`en-GB-RyanNeural`（男）+ `en-GB-SoniaNeural`（女）——教材音标是英式；
- 语速 `-10%`（领读比正常慢一点）；
- 男、女各存一个临时 mp3，再用 ffmpeg `concat` 拼成一个，**中间不停**（每段前垫 `apad=pad_dur=0.2`）；
- `asyncio.Semaphore(8)` 并发，531 词 × 2 音色 ≈ 3.5 分钟；
- 文件命名 `u{单元序号}_{单元内序号}.mp3`，**必须与页面里的下标一一对应**；
- `sb→someone`、`sth→something`、去掉 `(...)` 补语，否则会念成字母。

## 3. 页面结构规范（照抄这版就对了）

```
首页封面 ──点击──> 次页（顶部固定栏 + 左侧可收缩目录 + 中间三个大按钮）
                        ├─ 单词领读
                        ├─ 单词全解
                        └─ 单词默写（听写 / 汉翻英，可批改、得分）
```

### 布局硬指标（实测通过）
| 位置 | 规格 |
|---|---|
| 顶部栏 · 左 | 单元下拉 ＋ **「⇄ 选择模式 ▾」下拉菜单**（点开四项：单词领读／单词全解／单词默写／模式选择页，**选中即跳转**；当前项金色高亮） |
| 顶部栏 · 右（**最右端**） | 全解页的功能按钮（收藏/自动播放/暂停/倍速）→ **A－ A＋ 字号** → **🎨 配色**（配色必须在最右边缘，字号紧邻其左） |
| 左栏 | 超大显示，居中：**单词 70px**、**音标 42px**、**汉语释义 35px**（★ 英:汉 = 2:1，2026-11-22 用户令），三个 div 竖排；**占宽 70%** |
| 右栏 | 词汇表列表：**占宽 30%**，**字号 = 左侧目录字号**（都是 `.82em` ≈ 16.4px）、一行一个词条、**只显示「单词 + 一个汉语词」**（`potential → 潜力`、`take advantage of → 利用`），读到的整行金色底；超长词条折两行不裁字 |
| 顶部条 | 开始 / 暂停 / 停止 / 倍速（1× 1.25× 1.5× 0.75×）＋ 分隔线 ＋ **每词读 [2] 遍**、**间隔 [3] 秒**（数字输入框）＋ 分隔线 ＋ **☑ 显示中文**、**☑ 彩色音节**（有音节数据才出现），固定在领读页最上；**原来的「单词间隔」底部滑块已删除** |
| 右栏底部 | 固定一栏：上一页 / 下一页 / 自动连读 |
| 每页词数 | 20（`RPER`） |
| 主题 | 黑（默认，黑底白字）/ 白 / 浅蓝 / 绿 / 粉，五套走 CSS 变量，**按钮颜色跟着主题变** |
| **手机（≤900px）** | 改上下排：**大字占 7、列表占 3**（`grid-template-rows:minmax(0,7fr) minmax(0,3fr)`），工具条/翻页条一并收紧，字号降为 **44 / 26 / 22**（圈号 `.26em`）；进页面时**目录默认收起**（否则 80% 宽的面板挡住内容） |

### 右栏「一个汉语词」怎么取（`brief_cn`）
源词表的一行常把词性、音标、页码、甚至下一个词条都挤在一起，直接显示会很难看。按顺序清洗：
1. 剥词性标记（**不加前导限定**——源数据里词性和汉字会粘连成 `n. 个人adj. 单独的`）；
2. 去掉 `vi. & vt.` 留下的孤儿 `&`；
3. 去掉行内音标 `/[^/]{2,}/`；
4. 把教材页码 `(\d+)` 换成 `；`（它是同行下一个词条的分界）；
5. 词头若在正文里重复出现，先剥掉；
6. 按 `；` 分段，**取第一段含有中文字符的**（跳过 `(AmE flavor)`、`(shot, shot)` 这类纯标注段）；
7. 去括注 → 取第一个逗号/顿号前的部分 → 去掉开头残留英文 → 截 8 字。
> 531 条实测异常 0 条；不做这步会有 6 条显示成 `&`、`'s point`、`毕业 /ˈɡræ` 之类。

### 关键实现点
- **左右两栏各自独立滚动**：`.rgrid{display:grid;grid-template-columns:minmax(0,7fr) minmax(0,3fr);min-height:0}`，
  右栏 `.wlist{flex:1;overflow-y:auto}`；领读页整体 `position:fixed;top:var(--topH)`（`--topH` 由 JS 量 `#top.offsetHeight` 写入）。
- **★ 电脑模式「大字 : 目录词条」= 7 : 3（用户硬要求，2026-09-27 定稿）**：大字（含音标、释义）占宽 **70%**。
  手机模式（`max-width:900px`）同样 7:3，但换成**上下两行** `grid-template-rows:minmax(0,7fr) minmax(0,3fr)`。
- **右栏窄了会长词条溢出**（`see eye to eye with sb (on sth)` 一条就 340px）→
  `.wi` 用 `flex-wrap:wrap`，`.w` **不要** `white-space:nowrap`（改 `overflow-wrap:break-word`，`.w/.c` 都加 `min-width:0`）：
  短词条仍是一行，超长词条自动折成两行、**一个字都不裁**。
  校验脚本：遍历全部单元×全部页，断言 `item.scrollWidth <= item.clientWidth+1`，在 1440/1100/920 三档宽度下都要 0 溢出。
- **字号只作用内容区**：`body{font-size:20px}` 固定；`.wrap{font-size:var(--fs)}`；
  领读大字用 `calc(70px * var(--rk))`，`--rk = fs/20`，A＋/A－ 时一起等比缩放。
  （顶栏 `#top`、左侧目录 `#toc` 是 `.wrap` 的**兄弟节点**，所以调字号时纹丝不动。）
- **「选择模式」用下拉而不是按钮**：`#modeBtn` + `#modeMenu.thememenu.mode`，点开时现渲染
  `<b>标题</b><small>副标</small>`，当前项加 `.on`；`document` 的 click 里判 `closest('#modeMenu')/('#modeBtn')`
  来点外关闭；**顶栏按钮在任何页面都保留**（模式页也别隐藏，否则切不回去）。配色菜单同理，两个菜单互相 `toggleXxxMenu(false)` 收起。
- **手机进入后先收起目录**：`enterStudy()` 里 `if(innerWidth<=900 && body.classList.contains('toc-open')) toggleToc()`。
- **朗读主循环**：`new Audio(it.f)` → `onended` → `setTimeout(间隔)` → `R.i++` → 再 `rPlay()`。
  用一个 `R.tk`（token）作废过期回调，否则「停止/翻页」后旧回调还会往下跑。
- **翻页后必须重算本页数组**：自动连读翻页时若沿用翻页前的 `pageArr`，会重复读上一页第一个词。
- **高亮 + 大字同步**：`renderReader()` 里同时刷 `.wi.on` 与三个大字 div。
- 音频**放在 HTML 同级目录**（相对路径 `audio_w/xxx.mp3`），比 base64 内嵌省体积、好替换。
- **例句朗读开关**：全解模式的例句音频（`audio/`，上千个文件、几十 MB）用一个 JS 常量管起来——
  `let SENT_AUDIO = true;`，`playFile()` 开头 `if(!SENT_AUDIO){ toast('此版本不含例句朗读音频…'); stopPlaySafe(); return null; }`。
  打包单文件版时把它改成 `false`，就避免了几千个 404 静默失败。

## 3.5 单词默写页（2026-09-27 新增）

次页第三个模式。顶部除常规栏外，自己有一条工具条：
**默写词数 [10|15|20|25] · 🎧 听写 · 中→英 汉翻英 · 每页显示 [5|10|15|20|25|自由(数字框)]**；
下面一条**单词间隔**滑块（3–30 秒，**默认 10**，只在听写模式显示）；
底部条：**👁 答案全部显示 · ✔ 批改 · 🏆 得分**（左）＋ **页码 · 上一页 · 下一页 · 🔄 换一组**（右）。

### 两种题型
| | 听写 | 汉翻英 |
|---|---|---|
| 抽题源 | 词汇表 `WL`（全部 531 词） | 词形变化词条 / **课文短语** / 动词 / 名词 / 形容词 五池 |
| 每题显示 | 只有一个 🔊（听音写词） | `______ n. 汉语；______ adj. 汉语`（短语题只给汉语） |
| 音频 | `audio_w/u{ui}_{ni}.mp3`，读完停 `间隔` 秒再读下一个，自动翻页 | 无音频 |
| 答案 | `it.w` | 每个空的 `a` |

### ★ 短语题必须取自教材词汇表（用户硬要求，2026-09-27 定稿）
> 用户原话：「默写的短语（汉翻英）**必须是这个词汇表中的短语**，请找到对应的单元的短语进行修改。」

- **绝对不能**再拿例句集 `all.json` 的 `phs`（1408 条自造搭配，如「制作海报→make a poster」「推进计划→advance the plan」）当短语题
  ——那些不是教材词汇表里的短语，学生背了也没用。
- 短语题只有**一个来源**：`wordlist.json` 里该单元的**短语词条**（词头、汉语都原样照抄），
  构建期算好注入为 `const PH = DATA_PHRASES`，形如 `{u, w, cn, acc}`。
- **怎么判定「短语词条」**（三条同时成立才算；逐条核对过 6 个单元）：
  1. 词头含空格；
  2. 释义**不以词性标记开头**——`roll call  n.点名` 是名词复合词，落选；
  3. **音标不覆盖整个词头**——`dim sum  /ˌdɪm sʌm/ 点心` 是名词复合词，落选。
  实测 **7 单元共 55 条**（每单元 10/9/10/8/7/7/**4**），落选 3 条（`roll call`、`dim sum`、U4 的 `characterize (alsocharacterise)`——后者其实是动词，不是短语）。
  > 坑：**不能只看「音标为空」**。`due to /djuː/`、`get rid of /rɪd/`、`rely on /rɪˈlaɪ/`、`consist of /kənˈsɪst/`
  > 这几条短语是带（局部）音标的，只用空音标筛会漏掉 4 条。
- **去重**：这 55 条里有 **45 条**同时出现在例句集 `ENTRIES` 里。`buildPools()` 按 `单元|词头（弯直撇号归一）`
  先把它们从 A/C 池里 `return` 掉——否则同一页会出现「汉语不同、答案相同」的两题，等于泄题。
- **批改宽松度 `acc`**：短语带括注时（`see eye to eye with sb (on sth)`、`get down to (doing) sth`）
  自动生成可接受写法 `原形/去括注/只脱括号`，`dCalc()` 用 `ansList(pt.acc || pt.a)` 判分；
  `normAns()` 另加 **全角括号 `（）`→ 半角**，免得学生打全角括号被判错。

### 汉翻英抽题规则（★ 用户口径，2026-09-27）
- 五组池：`A`＝**有词形变化的词条**（234）、`B`＝**教材词汇表短语**（55，逐单元）、`v`／`n`／`adj`＝其余词条按主词性（另有 `other` 兜底 13）。
  实测 7 单元池子：A=234、B=55、v=65、n=141、adj=19、other=13。
  词性判定：`hzh` 拆成词性段后，含 `v./vt./vi.` → 动词组，否则含 `n.` → 名词组，否则含 `adj.` → 形容词组。
  **名词组排除专有名词**：词头首字母大写的（`Sichuan pepper` / `Roman` / `Polish` / `Cantonese`）直接不进池。
- **轮转配额**：`while(还有名额) 每组各取 1 个`（组不够了就跳过），这样 A/B/v/n/adj 都能被抽到；
  输出时**按 A→B→v→n→adj 的顺序拼接**，于是页面上的题目天然就是「词形变化 → 短语 → 动词 → 名词 → 形容词」。
  > 若改成「先把 A 取满再取 B」，`默写词数 ≤ 25` 时永远只出 A 组，B/C 形同虚设——所以用轮转。
- **一个空 = 一个「词性 + 汉语」单位**，空之间用 `；` 分隔，与用户给的格式一致。
- **★ 同一拼写必须合并成一个空**：`equal` 的 `hzh` 有 n./v./adj. 三个段，若各占一个空，就会出现三个答案都是 `equal` 的空——
  等于自我泄题。用 `mergeParts()` 按答案拼写归并，标签用 `／` 连接（`n. 同等的人，相等物／v. 等于／adj. 平等的`）。
  派生词标签里若还嵌着词性（`adj. 典型的，独特的；n. 特征，特点`），也先 `posSegs()` 拆开再归并。

### 批改 / 得分（用户硬要求：「不点击就不起作用」）
- 输入时**只记录**（`D.ans[i][p]`），不清算、不判分。
- **批改**：`dCalc()` 逐空比对 → 对的 `.dmk` 打 `✓`（绿字绿下划线），错的打 `✗` 并在空后插 `→ 正确答案`（红字），整行加 `.okrow/.norow` 边框色。
- **得分**：只报 `得分 X / N（P%）`＋`答对/答错/未作答`，**算完立刻把 `D.mark` 清空、`D.graded=false`**，不留批改痕迹（与「批改」分开）。
- **判分按「空」计数**，不是按题（一道多空题算多个分）；空着 = 计错但单列「未作答」。
- 归一化：小写 → 弯撇号 `’‘\`` → `'` → 各类连字符 `‐‑‒–—−` → `-` → 折叠空白 → 标点前后去空格；
  答案里含 `/`（如 `flavour/flavor`）时**任一命中即算对**。
- 作答存在 `D.ans`（`items[i].parts[k]`），**翻页/重建渲染都不丢**；改动某个空时同步清掉它的对错标记。
- 「答案全部显示」：先存用户输入 → 填答案 + `readOnly` + `.rev`（金色点线）→ 再点还原用户输入；**批改前会先自动收起**，免得把答案当成学生答的。

### 两处实测坑
- **手机端必须「一空一行」**：`.dparts{flex-direction:column}`＋`.dpart{display:flex;white-space:normal}`＋隐藏 `.dsep`。
  否则 `.dpart{white-space:nowrap}` 会让 `n. 风格，文体，式样，类型／v. 设计，给……造型` 这种长标签撑出横向滚动。
  校验：390px 宽下断言 `#dList.scrollWidth <= clientWidth+1`。
- **`#toast` 底距要留够**（`bottom:78px`）：默写页底部是操作条，28px 会被提示条压住。

`test_dict.js` 覆盖以上全部（工具条按钮数、抽题顺序正则 `^A*B*C*$`、抽题数＝默写词数、
每页 5/25/自由 7、批改 ✓/✗+纠正、得分格式、答案全显可还原、听写默认 10 秒且自动播放、换单元重抽、无 JS 报错），
另有三道专项断言：
- 【二·补】本页每条 `kind==='B'` 题目的答案都必须命中 `PH`（同单元），且短语不再作为普通词条重复出题，
  并核对每单元短语条数 = `10,9,10,8,7,7,4`；【七】再切到最新单元（U4）确认短语池 = 该单元教材短语 4 条、越界 0；
- 【八】**55 条教材短语全量回归**：逐单元把 `D.items` 换成该单元短语池、逐条 `renderDict()` 确认渲染出 1 个空、
  按课本原形作答 `dCalc()` 必须判对（异常/误判 0 才是绿）。
- 【九】**最新单元（U4）词条完整性**：词条数 == 教材词汇表条数（74，全解/默写不丢词）、音标/释义齐全、
  「没有例句/短语的词条不显示空白栏」（`renderCard` 里不能留空的 `.sech` 标题）、领读音轨齐备。
  > ★ 音轨断言要**同时接受两种音源**：`it.f` 以 `u6_` 开头（普通版外链）**或** `data:audio` 开头（单文件版内嵌）。
  > 只判 `includes('u6_')` 会在单文件版下把全部 74 条误报成「缺音轨」——本轮就踩了。

## 3.6 音节分块 + 带圈序号 + 手动朗读设置（2026-11-22 定稿，用户硬要求）

### 需求口径（原话）
> 「可以手动输入：每词朗读几遍，朗读间隔几秒，是否显示中文，单词彩色音节」
> 「必须有音节划分，在音节上加上带圈的数字。短语不需要。」
> 「英文单词的字体要比汉语大两倍，请把汉语字体大小缩小。」

四条落成：**每词遍数**（1–9，默认 2）、**间隔秒数**（0–60，可填 0.5，默认 3）、**显示中文**开关、**彩色音节**开关；
字号 **单词 70 / 音标 42 / 汉语 35**（英:汉 = 2:1，原汉语 45px 缩小）。

### 数据：`syl.json`（唯一真值源）
```json
{ "_note": "...", "potential": ["po","ten","tial"], "path": ["path"] }
```
- 键 = **词头原样**（含大小写）；值 = 音节数组，**拼回去必须与词头一字不差**；
- **短语（含空格）不入表**，`build_web.py` 里写死 `'sy': None if ' ' in it['w'] else SYL.get(it['w'])`；
- 单音节词给长度为 1 的数组，页面据此整词显示、不加圈号；
- `build_web.py` 开头读到表就**断言**：`''.join(ss) == w`，不等直接报错停构建（防手改出错）。
- 没有 `syl.json` 也不报错（`SYL={}`）→ 全部整词显示，且「彩色音节」开关**不渲染**（`HAS_SYL` 判断，
  免得页面上挂个永远没效果的勾选框）。

### 音节划分：先查词库，再走规则，最后必须人工过一遍
```bash
$PY $S/gen_syllables.py wordlist.json syl.json            # 全部单元
$PY $S/gen_syllables.py wordlist.json syl.json "必修一 Unit 1"   # 只做一个单元
```
- **优先级**：`scripts/syllables_db.json`（人工核对过的累积库）→ 缺的才用规则算法；
- 脚本会打印「★ 以下 N 条是规则初稿，务必逐词核对」，**逐词看一遍**，把定稿抄进 `syllables_db.json` 累积；
- 规则已处理：不发音尾 e（make/these）、`-le` 自成音节（ta·ble / lit·tle）、
  单辅音归后（o·pen / op·por·tu·ni·ty）、digraph 与 blend 不拆（tea·cher / in·struct / ex·tra）、
  音节首合法性修复（tec·hno → tech·no、la·nguage → lan·guage）；
- **规则做不到的**：断音节依赖重音。river/never 词典断 riv·er、算法给 ri·ver；interesting 给 in·te·re·sting。
  这类只能人工定稿 —— **教学稿不要信规则**。

### 渲染（`showBig()`）
```js
const parts = it.sy, phrase = /\s/.test(it.w) || !it.ipa;
if(!parts || parts.length < 2 || !R.syl || phrase){ bw.textContent = it.w; }   // 整词
else { /* 逐音节：<span class="syl" style="color/background/border-bottom-color"> */
       /*   + <span class="syl-no">①</span>音节 </span> 之间插 <span class="sylsep">·</span> */ }
bw.setAttribute('aria-label', it.w);   // ★ textContent 已含圈号，测试/复制要读 aria-label
```
| 元素 | 规格 |
|---|---|
| `#bigWord .syl` | `inline-block; position:relative`，`padding:.02em .09em .06em`，底边 `.045em` 同色条，圆角 `.10em`，浅色底 = 同色 12% alpha |
| `.syl-no` | 绝对定位 `top:-.36em; right:-.18em`，直径 `1.7em`，**字号 `.22em`**（手机 `.26em`）→ 跟着大字等比缩放；数字颜色由 `inkOn()` 按底色亮度选深/白 |
| 配色 | `html{--sy1..--sy8}`：深色主题用亮色系；`html[data-theme="bai|lan|lv|fen"]` 覆盖成深色系（否则白底上看不清）；`sylColors()` 读变量，`tint(c,.12)` 生成浅底 |

★ **切主题必须重绘大字**：`setTheme()` 里加
```js
const rd = $('#reader'); if(rd && rd.classList.contains('on')) showBig();
```
否则从黑主题切到白主题，音节颜色还是黑的（白底黑块，一眼看出没刷新）。

### 播放循环：同一词读够遍数才前进
```js
R = { ..., repeats: 2, rep: 0, key: -1 }        // rep = 本词已读遍数，key = 页*1000+index
function rPlay(){
  const wkey = R.page*1000 + R.i;
  if(wkey !== R.key){ R.key = wkey; R.rep = 0; }          // 换词就归零
  const total = Math.max(1, R.repeats|0);
  const next = () => { if(R.rep + 1 < total){ R.rep++; rPlay(); } else { R.rep = 0; R.i++; rPlay(); } };
  a.onended = () => { R.timer = setTimeout(() => { if(ok) next(); }, R.gap*1000); };
}
```
- 状态条：`第 7 / 66 个　第 3 / 3 遍`（`total > 1` 才显示后半段，`showStat()` 供改遍数时即时刷新）；
- 夹值：`setRepeats` 夹 1–9，`setGap` 夹 0–60；`oninput` **和** `onchange` 都要绑（手输 3 位数字也行）；
- 存 localStorage：`vocab_repeats_v1` / `vocab_gap_v1` / `vocab_showcn_v1` / `vocab_sylcolor_v1`；
  进页时 `syncReaderCtl()` 把值回填到四个控件（**不能只依赖 HTML 的 value 属性**）。

### 两个开关
- `setShowCn(false)`：`#bigMean` 加 `.hide-cn{display:none}`，**同时**右栏 `#wList` 加 `.hide-cn`（`.wlist.hide-cn .wi .c{display:none}`）
  → 只留单词做认读自测；
- `setSylColor(false)`：`R.syl=false` → `showBig()` 走整词分支（不切块不编号）；
- 两个函数都要**回写 checkbox 的 checked**（`el.checked = R.cn`），否则用代码调用时开关状态和画面不一致。

### 踩过的坑
- **切点语义搞反过一次**（`op/por/tun/it/y`）：切在 `a_end`＝中间辅音**归后**，切在 `b_start`＝**归前**。
  单辅音默认归后（切 `a_end`），只有 x/y/w 归前；digraph 整体归后（切 `a_end`）；其余双辅音从中间劈（`a_end+1`）。
- **`-le` 那节不能参与音节首修复**：否则 `lit·tle` 的 `tle` 被当成非法 onset `tl`，改成 `litt/le`。
  顺序必须是「先修前几节 → 再 append `-le`」。
- **`ng / ck / dg / gh` 只能做韵尾**，别放进 onset 白名单（`la·nguage` 就是这么错的）。
- 两个「短语判据」别混：**音节/渲染**用 `' ' in w`（词头含空格即不切），`|| !it.ipa` 只是**兜底**
  （个别词没音标时宁可不切）；
  而 **§3.5 的短语题池**必须用三条组合判据，**不能**只用「音标为空」——`due to /djuː/` 这类短语是带局部音标的。
- 圈号字号用 `em` 相对大字（`.22em`），A＋/A－ 时自动跟随；写成 px 会在 390px 手机上糊成一团。
- 同一词相邻音节**颜色不能撞**：`cols[no % cols.length]`，5 音节词正好用完 5 色。

### 自检口径（`check_web.py` 已内置）
```
音节   : 多音节词 48   短语 10（不划分）   syl.json 已读
```
- **多音节词** = `sy` 长度 ≥ 2 的词条数（U1：48 = 56 单词 − 8 个单音节词）；
- **短语** 必须全部无 `sy`，有就 FAIL；`''.join(sy) != 词头` 也 FAIL；
- `syl.json` 缺词只 WARN（那些词整词显示，不影响页面可用）。

### 工程内把构建参数固化下来
单单元工程的 `build_web.py` 与技能里**保持同一份代码**，另加一个 `rebuild.sh` 只放三行环境变量：
```sh
export VOCAB_OUT="单词领读-必修一Unit1.html"
export VOCAB_TITLE="译林必修一 Unit 1"
export VOCAB_SUB="Back to school · 66 个词条"
$PY build_web.py
```
这样重建永远一条 `./rebuild.sh`，也不会因为忘了传参数而覆盖掉带版本名的产物。

### 参考文件只借交互，不借数据
用户常扔一份别家的「XX单词跟读.html」说「借鉴这个」。**先解析它的数据再判断**：
本轮参考的是**人教版**必修一（Welcome Unit + U1–U5，276 词），与译林 U1 只重合 **26/66**。
→ 音节/交互/样式可以学，**词表必须用教材原表**；重合词沿用其人工核对过的切分，其余逐词自拟。

## 4. 单文件版（inline_audio.py，便于分发）
老师常要把页面**发给学生/同事**，一个文件夹级的东西不好发。`scripts/inline_audio.py` 把
`audio_w/*.mp3` 与封面图 `home_bg.jpg` 全部换成 `data:` URI，产出一个**自包含** HTML：

```bash
$PY scripts/inline_audio.py 词汇短语闯关.html 单词领读-单文件版.html
# 封面背景图内嵌 1 处
# 内嵌音频 531 个（唯一 531）；残留外链 0；例句朗读开关已关闭 1 处
```

- 531 个 32kbps 单声道 mp3（8.6 MB）→ base64 后约 **11.3 MB**，加载无感（音频是**按需** new Audio，不预解码）。
- **只内嵌领读音轨，不要内嵌例句音轨**：`audio/` 有 1530 个文件 50 MB，内嵌后 HTML 会到 **80 MB**，
  浏览器解析那个巨字符串会明显卡。单文件版点例句朗读改为 toast 提示「请用文件夹版」。
- 内嵌前先扫一遍**除音频外**还有没有别的外链：`src=` / `href=` / `url(...)` 里非 `data:`、`http`、`#` 的都要处理
  （本页只剩一个 `home_bg.jpg`）。
- 验证必须**把单文件版放进一个没有 audio_w 的空目录**里打开，才算真自包含。

## 自测（四套，都要跑）
```bash
# 1) 逻辑自测（jsdom，快）：模式切换/主题/字号作用域/领读流程，Audio 用桩
#    2026-11-22 追加：音节切 3 块 + 圈号 1·2·3、每块异色、样式表 70px/35px、
#    遍数默认 2 可改 3、间隔默认 3 可改 2、关「显示中文」→ .hide-cn、关「彩色音节」→ 不切块
NODE_PATH="$HOME/.workbuddy/binaries/node/workspace/node_modules" \
  node scripts/test_reader.js 页面.html      # 用 PATH 上的 node，别写死版本号（版本升级过 22.22.2-3→-6）

# 2) 真实浏览器自测（本机装的是 Edge，无需下载 Chromium）
#   chromium.launch({channel:'msedge', args:['--autoplay-policy=no-user-gesture-required']})
#   断言：两栏并排、单词 70px、**音标 42px、汉语 35px（英:汉=2:1）**、
#        工具条在顶且**四件手动设置齐备、旧间隔滑块已移除**、
#        **音节块数与圈号 1..N 连续、每块颜色互不相同**、翻页按钮在右栏底、
#        播放 9 秒后左右同步推进、A＋ 后顶栏高度不变
#   ★ 读大字用 #bigWord 的 aria-label —— textContent 里混着圈号数字

# 3) 单文件版自测：把 HTML 拷进空目录（无 audio_w）再跑
#   node scripts/test_single.js      # 断言 currentSrc 是 data:audio/mpeg 且 currentTime>0

# 4) 默写页自测（Edge 真实渲染）：脚本见 §3.5，跑法同上
NODE_PATH="$HOME/.workbuddy/binaries/node/workspace/node_modules" node scripts/test_dict.js
```

**Playwright 三坑（都踩过）**：
- 领读页用 `new Audio()`，**不挂 DOM** → `document.querySelector('audio')` 拿到 null。
  必须 `page.addInitScript` 包一层 `window.Audio` 记录实例，才断得到 `currentSrc` / `currentTime`。
- **断言里的选择器要照抄页面真实 id**：领读按钮 `#rStart/#rPause/#rStop/#rRate`、翻页 `#rPrev/#rNext/#rAuto`、
  页码 `#rPageInfo`（`#rStat` 是"第 N / 总 个"那个计数，别混）。
- 音频不出声先怀疑 autoplay 策略 → 加 `--autoplay-policy=no-user-gesture-required`，否则 `currentTime` 恒为 0，会误判成音频坏了。

## 交付
- **两件套**：主页面 HTML + 同级 `audio_w/`（领读）+ `audio/`（例句朗读），三者同目录才能全功能。
  主页面建议同时留一份 `单词领读-单文件版.html`（自包含，发给学生用）。
- 交付目录：`/Users/sunsanwu/WorkBuddy/词汇/单词领读/`（HTML×2 ＋ 音频夹 ＋ 各单元实拍截图，截图平铺在根目录）。
- **交付前跑一遍「外链残留」检查**，并 md5 比对源目录与交付目录，确认落盘
  （工作区外的目录写入**可能不落盘**——写操作一律 `dangerouslyDisableSandbox`，写完再用非沙箱 `md5` 复核）。
- 词表 docx 可能只覆盖部分单元：**先问清**是只做这一册，还是整本书；
  若只抽到部分单元，其余单元要留空提示，别静默串行。

### 当前进度（2026-09-27 定稿基准，7 个单元）
`必修一 Unit 1 / Unit 2`、`必修三 Unit 1 / Unit 2`、`选择性必修·第一册 Unit 1 / Unit 2 / Unit 4`
＝ 词表 **531** 条（66/66/87/70/86/82/74）／词条 **523** 个（例句 **1530** 句）／教材短语 **55** 条／有词形变化 **234** 条。
新单元一律**追加在最后**（U4 是 7 号，`audio_w/u6_*`）。

### 单单元独立版（2026-11-22 起）
`/Users/sunsanwu/WorkBuddy/词汇/单词领读/必修一Unit1/`
＝ 词表 **66** 条（含 10 条短语）／例句 **233** 句／多音节词 **48** 个（词库复用 26 + 人工拟定 22+）／
领读音轨 **66**、例句音轨 **233**，主页面 135 KB、单文件版 2.0 MB。
文件：`单词领读-必修一Unit1.html`、`单词领读-必修一Unit1-单文件版.html`、`audio_w/`、`audio/`、`截图/`（12 张）。
> 做法见 §0.5；音节数据 = 参考文件（人教必修一，276 词）里重合的 26 词 + 其余逐词拟定，全表校验拼接 0 异常。
