# IDEA 情节分解 · 第 ③ ④ 节怎么写

> **IDEA** = **I**nteraction 互动 / **D**ialogue 对话 / **A**ction 动作 / **E**motion 情绪
>
> **术语硬规定**：写 `IDEA`，不写 IDME / IDAE；写 `Action`，不写 Movement。
> （IDEA 从 IDME 演化而来，Movement → Action 更易懂；本技能统一用 IDEA 四维。）

## 核心口径

**Interaction 是核心**，分两种方向：

- **向外** —— 人物与他人 / 环境互动
- **向内** —— 人物与自我博弈

对话、动作、情绪都是**互动的外在表现**，不是并列的四项。

**对话配额硬规定**：每段最多**一处**服务主题的关键对话，**拒绝大段闲聊**。

## 第 ③ 节 · 主题探索 & 核心情节（2 张卡）

### 卡 1 · 待推翻的命题 & 主题

- **原文反面观念**：摘一句原文里**阻碍主角的判断**（如爸爸那句「You're still in high school. It's too hard for you.」）。
  这是全篇要推翻的靶子。
- **主题**：一句话（默认隐藏，点「显示主题」）。
- **走向**：情绪弧，如 `doubted → trusted → brave`。
- **翻转方式**：用什么具体动作推翻那个反面观念，结尾怎么把开头的情绪掉个头。
- **提醒**：不许凭空编道理，主题句必须回扣原文锚点。

### 卡 2 · 两段核心情节（一句话）

每段一句话说完，**必须标时空**：

```
P1（时空：医院病房 · 七天里）…… 兑现承诺，把笼统的 great care 落成具体小事。
P2（时空：七天后 · 爸爸归来）…… 见证成长，悟出主题。
```

下面挂一个「显示分解情节」，出：

- P1 分解：①②③
- P2 分解：①②③
- **五个关键位置预告**：P1 首句承接 / P1 末句过渡 / P2 首句承接 / 结局句 / 升华句
  （第 ⑤ 节会逐个展开，这里先埋一句）

## 第 ④ 节 · 故事弧线六幕

六幕是**把两段续写拆成 6 个叙事单位**，不是 6 个自然段。

### 幕的划分法

| 幕 | 位置 | 常见功能 | 颜色 |
|---|---|---|---|
| ① | 前文回扣 | 承接原文最后一句，给出**动机 / 冲突** | `--c1` 红 |
| ② | Para 1 | 第一个具体动作，把笼统概念落成小事 | `--c2` 紫 |
| ③ | Para 1 末 | 象征 / 回扣物象，埋结尾伏笔 | `--c3` 蓝 |
| ④ | Para 1 → P2 过渡 | 外部视角收束，引渡到 P2 段首 | `--c4` 橙 |
| ⑤ | Para 2 | 暗线人物出场，见证变化 | `--c5` 绿 |
| ⑥ | Para 2 末 | 结局句 + 主题升华 | `--c6` 粉 |

> 幕名用**英文小标题**（如 `The Promise` / `Milk and a Steady Hand` / `The Same Storybooks`），
> 后面挂一个中文位置标签（`前文回扣` / `Para 1` / `Para 1 末` / `Para 2` / `Para 2 末`）。

### 每幕的固定结构

```html
<article class="card" id="act1" style="--accent:var(--c1)">
  <div class="card-head" style="font-size:19px">① The Promise <span class="para">前文回扣</span></div>
  <div class="scene">
    <!-- SVG 场景，见 scene-svg.md -->
    <div class="bubble tr"><span class="who">Benjamin</span>“Dad, let me take care of Grandma.”</div>
  </div>
  <div class="panel-foot">
    <span class="tag">Motivation · 冲突</span>
    <p class="quote">“He took a deep breath and said...”</p>
    <p class="note">这一幕在情节上的作用，一句话。</p>
    <button class="reveal-btn" data-target="idea1">展开 IDEA 拆解 ＋ 草稿→成句</button>
    <div class="ans" id="idea1">
      <div class="chips">
        <span class="chip i">Interaction <small>向外：说服爸爸</small></span>
        <span class="chip d">Dialogue <small>一处请缨＋承诺</small></span>
        <span class="chip a">Action <small>took a deep breath</small></span>
        <span class="chip e">Emotion <small>担忧→笃定</small></span>
      </div>
      <div class="draft">草稿句：<i>Benjamin said he would look after Grandma.</i></div>
      <button class="mini-reveal" data-target="up1">显示成句</button>
      <div class="ans" id="up1"><div class="final">He took a deep breath and said, “Dad, let me take care of Grandma. ……”</div></div>
      <p class="analysis"><b>分析：</b>升级点在哪、为什么这么改。</p>
    </div>
  </div>
</article>
```

### 四色 chips 写法

| chip | class | 写什么 |
|---|---|---|
| Interaction | `chip i` | `向外：……` 或 `向内：……`，**必带方向** |
| Dialogue | `chip d` | 这一处对话的功能；**没有对话就写「无」**，不许留空 |
| Action | `chip a` | 动词原形串，如 `bought / helped sit up / fed slowly` |
| Emotion | `chip e` | 情绪及变化，如 `担忧→笃定`、`耐心（以动作写）` |

### 草稿句 → 成句（核心教学动作）

**草稿句**：学生保底能写出来的句子。
- **≤20 词**，平均 10 词，两小句封顶
- 初中生词汇
- 允许空洞（`He was very careful.`）

**成句**：在草稿句上升格。
- **必须与草稿句同情节**，不许换内容
- 升级点通常是：动作链 / 伴随状语 / 情绪词 / 特殊句式
- 长度 15–30 词

**分析行必答**：从草稿到成句，**具体改了什么、为什么**。
写「更生动」不算；要写「删掉 He was very careful 这类空话，改用动作链让『细心』自己显现」。

### 六幕的 SVG 场景

每幕一张手绘风 SVG + 一个对话气泡，规格见 `scene-svg.md`。
气泡位置四选一：`tl` / `tr` / `bl` / `br`（左上 / 右上 / 左下 / 右下），避开人物头部。

## 第 ④ 节顶部还要放

1. **IDEA 释义 lead 段**：讲清 IDEA 四字母、Interaction 是核心、对话配额。
2. **故事弧线图例**（`class="legend"`）：一条弧线 SVG + 文字说明「怎么读这张图」。

## 红线

1. **不许把六幕写成段落摘要**。每幕必须出 IDEA 四维 + 草稿→成句。
2. **不许漏 Dialogue chip**。没对话就写「无」，空白等于没拆。
3. **成句必须与草稿句同情节**，只升语言不换内容。
4. **分析行不许写空话**（「更生动」「更地道」一律返工）。
5. **每段对话不超过一处**，超了就是闲聊。
6. **六幕颜色按表用**，不乱配（投屏时颜色是学生的定位锚）。
