# 七节 HTML 骨架 · 填空时的直接依据

> 模板 `assets/template.html` 里已经把 CSS 与交互 JS 备好了，**你只填内容位**。
> 本文给出每节要填的**精确 class 结构**。class 名一个字母都不要改——CSS 和 JS 全靠它们挂。
>
> 通用约定：
> - 答案一律进 `.ans`（默认隐藏，点按钮才 `.show`）
> - 每张卡片用 `style="--accent:var(--cN)"` 指定主色，N 取 1–6
> - 英文原句照录，中文讲解自己写

---

## 顶栏 / 标题区 / 流程条

模板已写好，只需替换三处文字：

- `.brand` 里的 `<b>`：讲评页短名（如「读后续写精讲」）
- `.brand` 后面：卷别（如「B卷」「11.6 随堂作业」）
- `h1`：英文题目名（如 `Continuation Writing · Benjamin &amp; Grandma`）
- `.sub`：一句话副题

---

## ① 原题呈现

```html
<div class="lead">题目要求：……续写词数应为 <b>150 左右</b>；请按如下格式在答题卡的相应位置作答。</div>

<div class="passage">
  <div class="para-row">
    <div class="para-no">1</div>
    <div class="para-txt">
      原文第 1 段，关键处用 <mark>标出</mark>。
      <div class="clue"><b>线索：</b>这一段埋了什么（明线 / 暗线 / 情感锚点 / 时空）。</div>
    </div>
  </div>
  <!-- 有几段写几段，.para-no 依次 1 2 3 … -->
</div>

<div style="margin-top:12px"><button class="btn" id="clueBtn">显示原文线索标注</button></div>

<div class="opener">
  <div class="oc">
    <div class="lab">Paragraph 1 · 给定段首句</div>
    <div class="en">“Then, Benjamin looked after his grandma with great care.”</div>
    <small><b>段首句要求：</b>把笼统的 great care 拆成一件件具体动作；段末必须自然引渡到「七天后」。</small>
  </div>
  <div class="oc p2"><!-- 同上，Paragraph 2 --></div>
</div>
```

**线索写法**：每段一条，说清「这一段给续写供了什么弹药」，不写段落大意。

---

## ② CTTPP 五张卡 + 小测

五张卡放在 `.grid5` 里，**顺序固定**，accent 依次 `--c1`–`--c5`：

```html
<div class="card" style="--accent:var(--c1)">
  <div class="card-head"><span class="n">C</span>Character 人物</div>
  <div class="card-body">
    <p>明线主角是谁？暗线角色有哪些？暗线人物不在场时怎么参与故事？</p>
    <button class="reveal-btn" data-target="c1">显示拆解</button>
    <div class="ans" id="c1">
      <p><b>明线：</b>……</p>
      <p><b>暗线：</b>……</p>
      <p><b>要点：</b>……</p>
    </div>
  </div>
</div>
```

`data-target` 与 `.ans` 的 `id` 必须一一对应，全页唯一。

**小测**（3–4 题，放在 `.card` 里）：

```html
<div class="quiz-item">
  <p class="q">① 续写里可以让奶奶出院回家，Benjamin 给她做早餐。</p>
  <div class="opts" data-answer="c">
    <span class="opt" data-k="a">可以，祖孙情深</span>
    <span class="opt" data-k="b">可以，但要在 P2 写</span>
    <span class="opt" data-k="c">不可以，Place 锁死在病房</span>
  </div>
  <p class="fb">✔ 对：原文只给「住院几天」，P2 段首也只说好转。自行加场景＝脱离给定线索。</p>
</div>
```

`data-answer` 的值必须等于某个 `data-k`。**`.fb` 正文在答对/答错两种情况下都要成立**
（答错时 JS 只把开头的 `✔ 对：` 换成 `✘ 再想想：`）。

---

## ③ 主题探索 & 核心情节

`.grid2` 里两张卡：

```html
<div class="card" style="--accent:var(--c6)">
  <div class="card-head">① 待推翻的命题 &amp; 主题</div>
  <div class="card-body">
    <p>原文反面观念：<b>“You're still in high school. It's too hard for you.”</b></p>
    <button class="reveal-btn" data-target="th">显示主题</button>
    <div class="ans" id="th">
      <p><b>主题：</b>……</p>
      <p><b>走向：</b>doubted → trusted → brave</p>
      <p><b>翻转方式：</b>……</p>
      <p><b>提醒：</b>不许凭空编道理，主题句必须回扣原文锚点「……」。</p>
    </div>
  </div>
</div>

<div class="card" style="--accent:var(--c3)">
  <div class="card-head">② 两段核心情节（一句话）</div>
  <div class="card-body">
    <p><b>P1</b>（时空：医院病房 · 七天里）……</p>
    <p><b>P2</b>（时空：七天后 · 爸爸归来）……</p>
    <button class="reveal-btn" data-target="core">显示分解情节</button>
    <div class="ans" id="core">
      <p><b>P1 分解：</b>① …… ② …… ③ ……</p>
      <p><b>P2 分解：</b>① …… ② …… ③ ……</p>
      <p><b>五个关键位置：</b>P1 首句承接 / P1 末句过渡 / P2 首句承接 / 结局句 / 升华句。</p>
    </div>
  </div>
</div>
```

---

## ④ 故事弧线六幕

### 图例（放在 `.grid2#acts` **之后**）

```html
<div class="legend">
  <h3>📘 How to read this story-arc legend（故事弧线图例）</h3>
  <ul>
    <li><span class="arc">① The Promise</span> — 冲突与请缨：清单即大纲。<span class="para">前文</span></li>
    <!-- 六条，一条一幕 -->
  </ul>
</div>
```

### 每幕（复制六份）

```html
<article class="card" id="act1" style="--accent:var(--c1)">
  <div class="card-head" style="font-size:19px">① The Promise <span class="para">前文回扣</span></div>
  <div class="scene">
    <!-- SVG 片段，由 scripts/scene.py 渲染后贴入 -->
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
      <p class="analysis"><b>分析：</b>从草稿到成句具体改了什么、为什么。</p>
    </div>
  </div>
</article>
```

**id 编号规则**（全页唯一）：`act1`–`act6` / `idea1`–`idea6` / `up1`–`up6`。

**气泡位置**：`tl` `tr` `bl` `br`，别压住人物头部。

**`.quote`**：这一幕对应的原文/范文原句，加引号照录。

---

## ⑤ 关键位置表 + 逐句精讲 + 挖空检测

### 关键位置表

```html
<table class="keytab">
  <tr><th>位置</th><th>范文对应句</th><th>作用</th></tr>
  <tr><td>①</td><td><i>范文原句</i></td><td>……</td></tr>
  <!-- ①②③④⑤ 五行 -->
</table>
```

注意：这张表**没有 `<thead>`**，`<tr>` 直接挂在 `<table>` 下。

### 逐句精讲

```html
<div class="sentbox" style="margin-top:18px">
  <span class="para-label">Paragraph 1</span>
  <p>
    <span class="sent"><span class="sent-tip"><span class="sp-tag">给定段首句</span>讲解……</span>Then, Benjamin looked after his grandma with great care. </span>
    <span class="sent"><span class="badge">①</span><span class="sent-tip"><span class="sp-tag">关键位置① · P1 开头承接句</span>讲解……</span>He bought fresh milk…. </span>
    <!-- 范文每句一个 .sent，句尾留一个空格 -->
  </p>
  <span class="para-label p2">Paragraph 2</span>
  <p><!-- P2 各句 --></p>
  <div class="sent-panel" id="sentPanel"><div class="sp-en" id="spEn"></div><div id="spTip"></div></div>
</div>
```

**`.sent` 内部顺序固定**：`<span class="badge">` → `<span class="sent-tip">` → 句子正文。
JS 点击时会把 `.sent-tip` / `.badge` 摘掉再显示正文，所以顺序错了会显示错。

**`.sp-tag`**：这一句的**手法标签**（如「动作链」「象征意象 · 回扣原文」「时空细节」）。

### 挖空检测

```html
<p class="qline">1. He helped Grandma sit up and <span class="blank" data-ans="fed" style="--w:8ch"><input autocomplete="off"><span class="kans">fed</span></span> her <span class="blank" data-ans="slowly" style="--w:9ch"><input autocomplete="off"><span class="kans">slowly</span></span>.</p>
```

- `data-ans` 与 `.kans` 文本**必须一致**（判分按 `data-ans` 归一化比对）
- `--w` 估算：`round(字母数 × 0.62) + 2`，单位 `ch`
- **每个空一个 `input`**，别共用
- 从范文里挑**重难点**挖（动词、情绪词、连接词），5–8 行

---

## ⑥ 三大结尾策略

```html
<div class="tabs">
  <div class="tab active" data-tab="t1">① 顿悟独白法</div>
  <div class="tab" data-tab="t2">② 象征意象法</div>
  <div class="tab" data-tab="t3">③ 薪火相传法</div>
</div>

<div class="tabpane show" id="t1">
  <div class="grid2">
    <div class="card" style="--accent:var(--c6)">
      <div class="card-head">定义 &amp; 适用</div>
      <div class="card-body"><p>定义……</p><p><b>本题落点：</b>……</p></div>
    </div>
    <div class="card" style="--accent:var(--c1)">
      <div class="card-head">高质量例句（范文原句）</div>
      <div class="card-body">
        <p>先想：……</p>
        <button class="reveal-btn" data-target="e1">显示例句</button>
        <div class="ans" id="e1"><div class="final">例句</div><p class="analysis"><b>点评：</b>……</p></div>
      </div>
    </div>
  </div>
</div>
<div class="tabpane" id="t2"><!-- 同上，accent --c3 / --c2 --></div>
<div class="tabpane" id="t3"><!-- 同上，accent --c5 / --c4 --></div>
```

第一个 pane 带 `show`，其余不带。`data-tab` 与 `id` 一一对应。

末尾挂三种冲突卡（`.card` + `.card-body` 里的 `ul`）。

---

## ⑦ 一题两写

### tab 与 pane

```html
<div class="mtabs">
  <button class="mtab active" data-mp="mA">① 参考答案范文 · 动作链（简）</button>
  <button class="mtab" data-mp="mB">② 积木块升级范文 · 情绪 + 句式（繁）</button>
  <span class="mhint">一题两写 · 同一情节，两种语言密度</span>
</div>
<div class="mpane show" id="mA">…</div>
<div class="mpane" id="mB">…</div>
```

> 注意：第 ⑥ 节的 tab 是 `div.tab`，第 ⑦ 节的 mtab 是 `button.mtab`，**两套别混**。

### 参考答案 pane

```html
<div class="mpane show" id="mA">
  <div class="model">
    <h4>Paragraph 1</h4><p>范文 P1 全文，段首句照录题给的。</p>
    <h4>Paragraph 2</h4><p>范文 P2 全文。</p>
  </div>
</div>
```

### 积木块升级 pane

```html
<div class="mpane" id="mB">
  <div class="model">
    <h4>Paragraph 1</h4>
    <p>
      <span class="bs" data-bs="b1">Determined to keep every promise, he arrived at the ward before sunrise.</span>
      <span class="bs" data-bs="b2">He brought her meals on time and then fed her slowly, spoonful by spoonful.</span>
      <!-- 每句一个 .bs -->
    </p>
    <h4>Paragraph 2</h4><p><!-- 同上 --></p>
  </div>
  <div style="margin-top:10px"><button class="bs-all-btn" id="bsAll">显示全部溯源</button></div>
  <div class="bspanel" id="bspanel"><span class="bt">点上方任意彩色句子，这里会显示它的积木块出处（第几天 · 句式 · 情绪词 · 语料原句 · 本题用法）。</span></div>
  <details class="bsrc">
    <summary>📋 展开：本篇积木块清单（N 处）</summary>
    <table class="bslist">
      <tr><th>#</th><th>第 N 天</th><th>句式</th><th>情绪词</th></tr>
      <tr><td>1</td><td>第35天</td><td>Determined to..., 主句</td><td>determination 决心</td></tr>
    </table>
  </details>
  <div class="cmp"><b>🔍 两版差在哪？</b><br>……</div>
  <!-- 再挂两张卡：积木块版动笔自查 / 迁移公式 -->
</div>
```

**`data-bs` 的值必须与 `BLOCKS` 对象的键一一对应**，且 `bspanel`、`bsAll` 这两个 id 不可改（JS 靠它们挂）。

### 自查清单

```html
<label class="check" data-ck="1"><input type="checkbox">情节没有脱离前文线索，没有脑补原文不存在的设定</label>
```

`data-ck` 全页唯一（1、2、3 给「写完自查」，4、5、6 给「积木块版自查」）。
勾选状态存 localStorage，前缀由 `/*@CKPREFIX@*/` 决定，**每篇换一个前缀**避免串状态。

---

## 页脚

```html
<div class="footer-note">材料出处 · 语料出处 · 生成日期</div>
```

---

## 交付前必查

| 项 | 要求 |
|---|---|
| `data-target` / `id` | 一一对应，全页唯一 |
| `.sent` 内部顺序 | badge → sent-tip → 正文 |
| `data-ans` / `.kans` | 文本一致 |
| `data-bs` / `BLOCKS` 键 | 一一对应 |
| `data-tab` / `data-mp` | 与 pane 的 id 对应 |
| `data-ck` | 全页唯一 |
| 外部资源 | 除 Google Fonts 外为零 |
| 三个占位符 | `/*@BLOCKS@*/` `/*@ACTCOUNT@*/` `/*@CKPREFIX@*/` 全部替换掉 |
| `<!-- 填写：… -->` | 一条不剩 |
