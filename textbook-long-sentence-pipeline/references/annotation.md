# 阶段2：句法标注规范与 HTML 实现

## 一、五条标注规范（用户定稿版，不得擅自更改）

| # | 成分 | 视觉 | 实现 |
|---|---|---|---|
| 1 | 谓语 | **红色字 ＋ 红色下划线 ＋ 正下方小爱心** | `.v` + `.v::after` |
| 2 | 主语／宾语／表语 | 绿色加粗 | `.s` / `.o` / `.p` |
| 3 | 修饰成分（介词短语、从句、非谓语） | 灰色圆括号，**括号互不套叠** | `.mod::before/::after` |
| 4 | 并列连词 and / but / or / not only…but also | 橙色描边＋浅橙底小方框 | `.cj` |
| 5 | 层级 | **不显示**"单层／嵌套 N 层"角标 | 不加任何 badge |

第 5 条是用户明确要求删除的，早期版本有 `<span class="badge">嵌套 2 层</span>` 之类角标，现已全部移除，连 CSS 一并删掉，避免文件里留死样式。层级信息只保留在会话中的文字备注里。

## 二、谓语标注的判据

标"限定性谓语"，即**每个分句的谓语动词**，包括：
- 主句谓语（含情态动词整体，如 `can improve`、`must have finished`）
- 各从句谓语（定语从句/名词性从句/状语从句内的动词）
- 并列分句各自的谓语
- 被动语态整体（`are connected` 标整个短语）
- 强调句 `It was the teacher who noticed it` 中，被强调部分后的 `noticed` 是从句谓语，要标；`It was` 不标（它是强调框架，不是实义谓语）

**不标**：不定式、动名词、现在分词/过去分词（它们属 `.mod`，即使充当表语或宾语也不标红——用绿字＋括号双重标注，见下文）。独立主格中的非谓语也不标。

## 三、括号"连括号"：核心规则

### 规则

括号**只并列，不套叠**。括号内若还有修饰成分，**先收前一个括号，再开下一个**，全句呈 `( )( )( )`。切分落点应在原文的短语边界上，切完连起来读仍是原句。

### 判例对照

| 原句片段 | 错误（套叠） | 正确（并列） |
|---|---|---|
| `tell the others where the food is` | `(to tell the others (where the food is))` | `(to tell the others) (where and how far away the food is)` |
| `the method used in the experiment worked well` | `(the method (used in the experiment) worked well)` | `(the method) (used in the experiment) (worked well)` |
| `The tree, which stands in the school yard, has witnessed …` | 层层嵌套 3 层 | `(The tree) (which stands in the school yard) (has witnessed a century of changes)` |
| `As they walked from one classroom to another` | `(As they walked (from one classroom) (to another))` | `(As they walked) (from one classroom) (to another)` |
| `When the firefighters arrived at the scene` | `(When … arrived (at the scene))` | `(When the firefighters arrived) (at the scene)` |
| `Not until he saw the look on her face did he realize …` | `(Not until … (did he realize))` | `(Not until he saw the look on her face) (did he realize …)` |

注意倒装句的取舍：`did he realize` 是主句部分倒装后的谓语＋主语，按"先收后开"规则与主句的状语分开成括号，即使读起来略碎，也要遵守规范；碎片化是这套标注的既定风格，不是缺陷。

### 实现方式（结构上保证不套叠）

```css
.mod{color:#5c646c;}
.mod::before{content:"(";color:var(--paren);font-weight:400;padding-right:1px;}
.mod::after {content:")";color:var(--paren);font-weight:400;padding-left:1px;}
```

括号由伪元素生成，**文本里永不出现手打的 `(` `)` 字符**。这样每个 `.mod` 自带一对，相邻即 `( )( )`；嵌套只可能来自 `.mod` 里再套 `.mod`，而改用并列结构后不可能发生。

**但 `.mod` 内部允许出现 `.s/.v/.o/.p/.cj`**（从句内部成分仍需绿/红/框），这是"括号内着色"，不是括号嵌套。

## 四、双重标注：非谓语充当表语/宾语

当不定式、动名词充当表语或宾语时，绿色（成分）与括号（形式）同时使用：

```html
<span class="mod"><span class="p">to take a walk after class</span></span>
```

图例区须写明这条约定，否则学生会误以为绿色和括号互斥。

并列分句**不加括号**（它不是修饰成分），只标内部成分并框出连词：

```html
<span class="s">We</span> <span class="v">need</span> <span class="o">each other</span> <span class="mod">to grow</span>, <span class="cj">and</span> <span class="s">friendship</span> <span class="v">is</span> <span class="p">one</span> <span class="mod">of the best examples of this connection</span>.
```

## 五、CSS 关键值（踩过坑的，别改）

```css
/* 谓语：红字+下划线+爱心 */
.v{
  position:relative;font-weight:700;color:var(--red);
  text-decoration:underline;text-decoration-color:var(--red);
  text-decoration-thickness:2.5px;text-underline-offset:4px;
}
.v::after{
  content:"\2665";position:absolute;left:50%;bottom:-13px;
  transform:translateX(-50%);font-size:9px;line-height:1;color:var(--red);
  opacity:.92;text-decoration:none;pointer-events:none;
}
```

**爱心必须用 px 定位**（`bottom:-13px`）。曾用 `bottom:-1.02em`，因 `em` 参照伪元素自身字号（9px），结果爱心被压在下划线上并撞到下一行文字。这是本流程唯一反复返工的样式点。

长句换行处：

```css
.orig{
  font-size:17px;               /* 17.5px 时三层句会只剩 is). 孤行 */
  line-height:2.4;
  padding:2px 0 18px;           /* 下划线下方要留出爱心空间，不能小于 16px */
  text-wrap:pretty;             /* 减少末行仅剩两三个词 */
}
```

> 高中课文长句普遍比初中长，若最长句仍出现孤行，可下调到 16.5px 或把 `line-height` 提到 2.5，但不要改爱心定位。

## 六、结构分析文字必须与图示同步

这是最容易出错的一致性检查。规则：

- 凡画了三段并列括号来表示一个从句，文字写"**（括号连括号的三段合起来即该从句）**"，而不是"括号内是从句"。
- 凡括号只覆盖一部分（如 `(to tell the others)` 只是目的状语的前半），文字要说明"括号只到……为止，后面的宾语从句另起一对括号"。
- 主干描述用"主干：**X（主语）＋ Y（谓语）＋ Z（宾语）**"格式，加粗，与绿字对应。
- 倒装句要说清"正常语序应是 …，此处因 Not until 置句首而部分倒装"，与图中框出的 `did he realize` 对应。

## 七、页面结构

1. **页头**：`人教版（2019） · 选择性必修第一册 · Unit N` 眉标 + 单元标题 + "共 N 句｜主语料：Reading 第 X 段、Discovering Useful Structures…"副标题 + 右上"打印 / 导出 PDF"。
2. **图例区**：四条样例（每类一个 demo 词），下方"标注约定"四条小字说明。
3. **锚点目录**：1–N 圆角胶囊，`href="#s1"` 对应 `id="s1"`。
4. **句子卡片**：`chead`（编号）+ `.orig`（标注原句）+ 三行 `.row`（结构分析／翻译／高考语法点）。
5. **页脚**：三枚爱心装饰 + 单元信息。

打印样式：隐藏按钮与目录，卡片 `break-inside:avoid`，`@page{margin:14mm 12mm}`。

## 八、交付前自检清单

- [ ] `python scripts/check_markup.py <html>` 通过（零嵌套、卡片数正确、无角标残留）
- [ ] 最长一句单独截图：无 `))`、无孤行、括号成对
- [ ] 最短一句截图：爱心位置正常，未压下一行
- [ ] 图例四条 demo 与正文样式一致
- [ ] 文件内无外部依赖（无 CDN、无网络字体），双击即可打开
- [ ] 文中不出现"单层""嵌套 N 层"字样（`grep` 计数为 0）
- [ ] 教材眉标为"人教版（2019）"和册次单元，无初中字样残留
