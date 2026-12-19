#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""一次性组装 assets/template.html：原页 CSS + 通用 JS + 七节骨架。

CSS 逐字取自范式页面（015_continuation_writing_benjamin_grandma.html），
只做三件事：
  1 去掉页面构建器注入的 data-page-node-id / <!--pnid--> 噪音
  2 把题目专属的积木块数据换成 /*@BLOCKS@*/ 占位
  3 把 localStorage key 前缀与逐幕数组改成可配置常量

骨架里的内容位一律写成 <!-- 填写：… -->，由模型按 references/ 填。
"""
import io
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))
SKILL = os.path.dirname(HERE)
REF = os.path.join(SKILL, "references", "sample-page.html")

SRC = (r"D:\学海无涯\AI-全国英语教师作品荟萃（第1，2季）"
       r"\05_写作\01_读后续写\015_continuation_writing_benjamin_grandma.html")


def load():
    h = io.open(SRC, encoding="utf-8", errors="replace").read()
    h = re.sub(r'\s*data-page-node-id="[^"]*"', "", h)
    h = re.sub(r"<!--pnid:[^>]*-->", "", h)
    css = re.search(r"<style[^>]*>([\s\S]*?)</style>", h).group(1)
    js = re.findall(r"<script(?![^>]*src)[^>]*>([\s\S]*?)</script>", h)[0]
    return css, js


CSS, JS = load()

# ---- JS 改造：题目专属 → 占位 / 可配置 -------------------------------
i = JS.index("var BS = {")
j = JS.index("};", i) + 2
JS = JS[:i] + "var BS = /*@BLOCKS@*/{};" + JS[j:]

JS = JS.replace(
    "var step = 0;\n  var acts = [1,2,3,4,5,6].map(function(i){ "
    "return document.getElementById('act' + i); });",
    "var step = 0;\n  var ACT_COUNT = /*@ACTCOUNT@*/6;\n"
    "  var acts = [];\n"
    "  for (var ai = 1; ai <= ACT_COUNT; ai++){\n"
    "    var ae = document.getElementById('act' + ai);\n"
    "    if (ae) acts.push(ae);\n"
    "  }")

JS = JS.replace(
    "key = 'cw-b-ck-' + lab.dataset.ck;",
    "key = CK_PREFIX + lab.dataset.ck;")

JS = JS.replace(
    "(function(){\n  /* ---------- 揭示按钮（单个 / 全部） ---------- */",
    "var CK_PREFIX = /*@CKPREFIX@*/'cw-ck-';\n"
    "function setScore(t){\n"
    "    var el = document.getElementById('score');\n"
    "    if (el) el.textContent = t;\n"
    "  }\n"
    "(function(){\n  /* ---------- 揭示按钮（单个 / 全部） ---------- */")

# 小测判分容错：缺 .opts 时跳过该题，不让整个脚本挂掉
JS = JS.replace(
    "    var answer = item.querySelector('.opts').dataset.answer;\n"
    "    var fb = item.querySelector('.fb');",
    "    var optsEl = item.querySelector('.opts');\n"
    "    if (!optsEl) return;\n"
    "    var answer = optsEl.dataset.answer;\n"
    "    var fb = item.querySelector('.fb');\n"
    "    if (!fb) return;")

# 挖空容错：缺 input / .kans 时跳过该空
JS = JS.replace(
    "    var input = b.querySelector('input');\n"
    "    var kans = b.querySelector('.kans');",
    "    var input = b.querySelector('input');\n"
    "    var kans = b.querySelector('.kans');\n"
    "    if (!input || !kans) return;")
JS = JS.replace(
    "      var v = nrm(b.querySelector('input').value), "
    "a = nrm(b.dataset.ans);",
    "      var inp = b.querySelector('input');\n"
    "      if (!inp) return;\n"
    "      var v = nrm(inp.value), a = nrm(b.dataset.ans);")
JS = JS.replace(
    "b.classList.remove('show','ok','no'); b.querySelector('input').value = '';",
    "b.classList.remove('show','ok','no');\n"
    "      var bi = b.querySelector('input');\n"
    "      if (bi) bi.value = '';")
JS = JS.replace(
    "var sp = document.getElementById('sentPanel');",
    "var sp = document.getElementById('sentPanel');\n"
    "  if (sp) {")
JS = JS.replace(
    "      sp.classList.add('show');\n    });\n  });",
    "      sp.classList.add('show');\n    });\n  });\n  }")

# 自查清单容错：缺 input 时跳过该条
JS = JS.replace(
    "    var cb = lab.querySelector('input'), key = CK_PREFIX + lab.dataset.ck;",
    "    var cb = lab.querySelector('input');\n"
    "    if (!cb) return;\n"
    "    var key = CK_PREFIX + lab.dataset.ck;")

# tab / pane 容错：data-tab 指向不存在的 pane 时不抛错
JS = JS.replace(
    "      document.getElementById(t.dataset.tab).classList.add('show');",
    "      var pane = document.getElementById(t.dataset.tab);\n"
    "      if (pane) pane.classList.add('show');")
JS = JS.replace(
    "      document.getElementById(t.dataset.mp).classList.add('show');",
    "      var mp = document.getElementById(t.dataset.mp);\n"
    "      if (mp) mp.classList.add('show');")
JS = JS.replace(
    "/* ===== 一题两写 · 积木块升级范文 ===== */\n(function(){",
    "/* ===== 一题两写 · 积木块升级范文 ===== */\n"
    "if (document.getElementById('bspanel')) (function(){")

JS = JS.replace(
    "    ab.textContent = on ? '隐藏溯源标签' : '显示全部溯源';\n  });\n})();",
    "    ab.textContent = on ? '隐藏溯源标签' : '显示全部溯源';\n  });\n})();")

# 顶栏工具按钮容错（没做逐幕 / 字号时不该抛错）
JS = JS.replace("var allBtn = document.getElementById('allBtn');\n  allBtn.addEventListener",
                "var allBtn = document.getElementById('allBtn');\n"
                "  if (allBtn) allBtn.addEventListener")
JS = JS.replace("var clueBtn = document.getElementById('clueBtn');\n  clueBtn.addEventListener",
                "var clueBtn = document.getElementById('clueBtn');\n"
                "  if (clueBtn) clueBtn.addEventListener")
JS = JS.replace("var walkBtn = document.getElementById('walkBtn');\n  walkBtn.addEventListener",
                "var walkBtn = document.getElementById('walkBtn');\n"
                "  if (walkBtn) walkBtn.addEventListener")
JS = JS.replace("document.getElementById('fsUp').addEventListener",
                "var fsUp = document.getElementById('fsUp');\n"
                "  if (fsUp) fsUp.addEventListener")
JS = JS.replace("document.getElementById('fsDn').addEventListener",
                "var fsDn = document.getElementById('fsDn');\n"
                "  if (fsDn) fsDn.addEventListener")
JS = JS.replace("document.getElementById('gradeBtn').addEventListener",
                "var gradeBtn = document.getElementById('gradeBtn');\n"
                "  if (gradeBtn) gradeBtn.addEventListener")
JS = JS.replace("document.getElementById('quizAllBtn').addEventListener",
                "var quizAllBtn = document.getElementById('quizAllBtn');\n"
                "  if (quizAllBtn) quizAllBtn.addEventListener")
JS = JS.replace("document.getElementById('quizResetBtn').addEventListener",
                "var quizResetBtn = document.getElementById('quizResetBtn');\n"
                "  if (quizResetBtn) quizResetBtn.addEventListener")
# 判分显示统一走 setScore() helper（缺 #score 元素时不抛错）
JS = re.sub(r"document\.getElementById\('score'\)\.textContent = (.+?);",
            r"setScore(\1);", JS)

# ---------------------------------------------------------------- 骨架

BODY = r"""
<!-- ============ 顶栏（常驻） ============ -->
<div class="bar">
  <span class="brand"><b><!-- 填写：讲评页短名，如「读后续写精讲」 --></b> · <!-- 填写：卷别/来源，如「B卷」 --></span>
  <nav class="nav" id="nav">
    <a href="#s1">① 原题</a>
    <a href="#s2">② CTTPP读文</a>
    <a href="#s3">③ 主题探索</a>
    <a href="#s4">④ 故事弧线·IDEA</a>
    <a href="#s5">⑤ 五关键位置</a>
    <a href="#s6">⑥ 结尾策略</a>
    <a href="#s7">⑦ 范文&amp;自查</a>
    <a href="#quiz">✎检测</a>
  </nav>
  <div class="tools">
    <button class="btn primary" id="walkBtn" title="按顺序逐幕揭示，方便上课讲解">▶ 逐幕讲解</button>
    <button class="btn green" id="allBtn">显示全部答案</button>
    <button class="btn" id="fsUp" title="放大正文字号">A+</button>
    <button class="btn" id="fsDn" title="缩小正文字号">A−</button>
  </div>
</div>

<!-- ============ 标题区 ============ -->
<div class="wrap titlebar">
  <h1><!-- 填写：英文题目名，如 Continuation Writing · Benjamin &amp; Grandma --></h1>
  <div class="sub"><!-- 填写：一句话副题，说明这份材料来自哪套题 --></div>
</div>

<!-- ============ 做题流程条 ============ -->
<div class="flow">
  <span>① 读原文</span><i>→</i>
  <span>② CTTPP 拆解</span><i>→</i>
  <span class="hot">③ IDEA 构思</span><i>→</i>
  <span class="hot">④ 动笔写</span><i>→</i>
  <span>⑤ 逐句精讲</span><i>→</i>
  <span>⑥ 结尾升格</span>
</div>

<!-- ================= ① 原题呈现 ================= -->
<section id="s1">
  <div class="sec-head"><span class="sec-num">1</span><h2>原题呈现 · The Task</h2><span class="hint">先让学生自己读原文 3–4 分钟，再点开线索</span></div>
  <div class="lead"><!-- 填写：题目要求（中文原文照录，含词数要求） --></div>

  <div class="passage">
    <!-- 填写：原文每个自然段一个 para-row。段内关键处用 <mark> 标出。
         每段下面挂一个 .clue（默认隐藏），写这一段埋的线索。
         段数按材料实际，不固定。 -->
    <div class="para-row">
      <div class="para-no">1</div>
      <div class="para-txt">
        <!-- 填写：第 1 段原文，关键处 <mark>…</mark> -->
        <div class="clue"><!-- 填写：<b>线索：</b>这一段埋了什么 --></div>
      </div>
    </div>
  </div>

  <div style="margin-top:12px">
    <button class="btn" id="clueBtn">显示原文线索标注</button>
  </div>

  <div class="opener">
    <div class="oc">
      <div class="lab">Paragraph 1 · 给定段首句</div>
      <div class="en"><!-- 填写：P1 段首句原文照录 --></div>
      <small><!-- 填写：<b>段首句要求：</b>这一句要求后文写什么 --></small>
    </div>
    <div class="oc p2">
      <div class="lab">Paragraph 2 · 给定段首句</div>
      <div class="en"><!-- 填写：P2 段首句原文照录 --></div>
      <small><!-- 填写：<b>段首句要求：</b>这一句要求后文写什么 --></small>
    </div>
  </div>
</section>

<!-- ================= ② CTTPP 深度解读 ================= -->
<section id="s2">
  <div class="sec-head"><span class="sec-num">2</span><h2>CTTPP 深度解读原文 · 读，不是泛读故事</h2><span class="hint">每张卡片先让学生说，再点「显示拆解」</span></div>
  <div class="lead"><!-- 填写：为什么先拆解再构思（见 references/cttpp.md 开头） --></div>

  <div class="grid5">
    <!-- 填写：五张卡，顺序固定 C / T / T / P / P。配色依次 --c1 --c2 --c3 --c4 --c5。
         每张卡：一个真问题 + 「显示拆解」按钮 + .ans（含「要点：」行）。
         写法见 references/cttpp.md。 -->
  </div>

  <div class="card" style="--accent:var(--c4); margin-top:18px">
    <div class="card-head">✎ 随堂小测 · 三秒判断</div>
    <div class="card-body">
      <!-- 填写：3–4 个 quiz-item，只考「续写能不能这么写」，不考语言。
           干扰项要踩学生真会犯的错。 -->
    </div>
  </div>
</section>

<!-- ================= ③ 主题探索 & 核心情节 ================= -->
<section id="s3">
  <div class="sec-head"><span class="sec-num">3</span><h2>主题探索 &amp; 核心情节 · 半节课学案</h2><span class="hint">默认隐藏，课堂揭示</span></div>
  <div class="grid2">
    <!-- 填写：卡 1「待推翻的命题 & 主题」；卡 2「两段核心情节（一句话）」。
         卡 2 要挂「显示分解情节」，并预告五个关键位置。
         写法见 references/idea.md 第 ③ 节。 -->
  </div>
</section>

<!-- ================= ④ 故事弧线六幕 ================= -->
<section id="s4">
  <div class="sec-head"><span class="sec-num">4</span><h2>故事弧线六幕 · IDEA 分解情节</h2><span class="hint">点击每幕「展开 IDEA 拆解」，再用「显示成句」看草稿如何升级</span></div>
  <div class="lead"><!-- 填写：IDEA 四字母释义 + Interaction 是核心 + 每段最多一处关键对话 --></div>

  <div class="legend">
    <h3>📘 How to read this story-arc legend（故事弧线图例）</h3>
    <!-- 填写：一条弧线 SVG + ul 说明怎么读这张图 -->
  </div>

  <div class="grid2" id="acts">
    <!-- 填写：六幕，每幕一个 article.card，id 依次 act1..act6，
         accent 依次 --c1..--c6。
         每幕结构（照抄，不要改）：
           card-head（英文幕名 + 中文位置标签 .para）
           .scene（SVG 场景 + 一个 .bubble 气泡）
           .panel-foot（.tag + .quote + .note + 展开按钮 + .ans）
         .ans 内含：.chips 四色（i/d/a/e）+ .draft 草稿句
                   + mini-reveal 按钮 + .ans 成句 + .analysis 分析
         SVG 用 scripts/scene.py 渲染，见 references/scene-svg.md。 -->
  </div>
</section>

<!-- ================= ⑤ 五个关键位置 & 逐句精讲 ================= -->
<section id="s5">
  <div class="sec-head"><span class="sec-num">5</span><h2>五个关键位置 &amp; 范文逐句精讲</h2><span class="hint">点任意一句 → 下方显示讲解，适合一段一段过</span></div>
  <div class="lead"><!-- 填写：五个关键位置分别是什么、来自哪套教学要点 --></div>

  <table class="keytab">
    <thead><tr><th>位置</th><th>范文对应句</th><th>作用</th></tr></thead>
    <tbody>
      <!-- 填写：五行，①–⑤。② 必须写「自然引渡 P2 段首」，⑤ 必须写「回扣主题」。 -->
    </tbody>
  </table>

  <div class="sentbox">
    <!-- 填写：P1 / P2 两块，每块：
           .para-label（Paragraph 1 / Paragraph 2）+ 段首句 .sent（不带 badge）
           + 范文逐句 .sent（关键句带 <span class="badge">①</span>）
           每句内部挂一个 .sent-tip（默认隐藏），写这句的讲解。 -->
    <div class="sent-panel" id="sentPanel"><div class="sp-en" id="spEn"></div><div id="spTip"></div></div>
  </div>

  <!-- 挖空检测 -->
  <div id="quiz" style="margin-top:26px; scroll-margin-top:60px">
    <div class="sec-head"><span class="sec-num">✎</span><h2>填空检测 · 重难点句回放</h2><span class="hint">点空格看答案；也可直接输入后点「判分」</span></div>
    <div class="card" style="--accent:var(--c3)">
      <div class="card-body">
        <!-- 填写：5–8 个 qline，每行从范文里挑重难点挖空。
             每个空：<span class="blank" data-ans="答案" style="--w:8ch"><input autocomplete="off"><span class="kans">答案</span></span>
             --w 按答案字母数估：约 0.62 × 字母数 + 2，单位 ch。 -->
        <div style="display:flex; gap:8px; flex-wrap:wrap; align-items:center">
          <button class="btn green" id="gradeBtn">判分</button>
          <button class="btn" id="quizAllBtn">显示全部答案</button>
          <button class="btn" id="quizResetBtn">清空重做</button>
          <span id="score" style="font-weight:800; font-size:15px; color:var(--c5)"></span>
        </div>
      </div>
    </div>
  </div>
</section>

<!-- ================= ⑥ 三大结尾策略 ================= -->
<section id="s6">
  <div class="sec-head"><span class="sec-num">6</span><h2>三大结尾策略 · 一题三结尾</h2><span class="hint">先让学生自己写一句，再点开对答案</span></div>
  <div class="lead"><!-- 填写：三招出处 + 三招都回扣原文但落点不同 --></div>

  <div class="tabs">
    <div class="tab active" data-tab="t1">① 顿悟独白法</div>
    <div class="tab" data-tab="t2">② 象征意象法</div>
    <div class="tab" data-tab="t3">③ 薪火相传法</div>
  </div>

  <!-- 填写：三个 tabpane（id 依次 t1 / t2 / t3），每个 pane 里一个 grid2：
       左卡「定义 & 适用」+ 右卡「高质量例句」。
       写法见 references/ending.md。 -->
  <div class="tabpane show" id="t1"></div>
  <div class="tabpane" id="t2"></div>
  <div class="tabpane" id="t3"></div>

  <!-- 填写：三种冲突补充卡（人与人 / 人与自我 / 人与情境） -->
</section>

<!-- ================= ⑦ 参考范文 & 动笔自查 ================= -->
<section id="s7">
  <div class="sec-head"><span class="sec-num">7</span><h2>参考范文 &amp; 动笔自查</h2><span class="hint">一题两写 · 同一情节，两种语言密度</span></div>
  <div class="lead"><!-- 填写：两份范文分别是什么、语料来源 --></div>

  <div class="mtabs">
    <div class="mtab active" data-mp="mA">① 参考答案范文 · 动作链（简）</div>
    <div class="mtab" data-mp="mB">② 积木块升级范文 · 情绪 + 句式（繁）</div>
  </div>
  <div class="mhint">点任意彩色句子 → 下方显示它用了第几天的哪个句式、配什么情绪词、语料原句是什么</div>

  <div class="mpane show" id="mA">
    <div class="model">
      <!-- 填写：参考答案范文两段，段首句照录题干给的。 -->
      <h4>Paragraph 1</h4><p><!-- 填写 --></p>
      <h4>Paragraph 2</h4><p><!-- 填写 --></p>
    </div>
  </div>

  <div class="mpane" id="mB">
    <div class="model">
      <!-- 填写：积木块升级范文两段。
           每句包一个 <span class="bs" data-bs="b1">…</span>，
           data-bs 与下面 BLOCKS 数据的键一一对应。 -->
      <h4>Paragraph 1</h4><p><!-- 填写 --></p>
      <h4>Paragraph 2</h4><p><!-- 填写 --></p>
    </div>
    <div style="margin-top:10px">
      <button class="bs-all-btn" id="bsAll">显示全部溯源</button>
    </div>
    <div class="bspanel" id="bspanel"><span class="bt">点上方任意彩色句子，这里会显示它的积木块出处（第几天 · 句式 · 情绪词 · 语料原句 · 本题用法）。</span></div>
    <details class="bsrc">
      <summary>📋 展开：本篇积木块清单</summary>
      <table class="bslist">
        <thead><tr><th>#</th><th>第 N 天</th><th>句式</th><th>情绪词</th></tr></thead>
        <tbody><!-- 填写：每句一行，与 BLOCKS 顺序一致 --></tbody>
      </table>
    </details>
    <div class="cmp"><!-- 填写：<b>🔍 两版差在哪？</b> 情节骨架一样、只差语言密度；并提醒「不是每句都要华丽」 --></div>

    <div class="grid2" style="margin-top:16px">
      <div class="card" style="--accent:var(--c2)">
        <div class="card-head">✅ 积木块版 · 动笔自查</div>
        <div class="card-body">
          <!-- 填写：3 条 check（data-ck 唯一），针对「能说出句式/保留段首句/没加原文没有的设定」 -->
        </div>
      </div>
      <div class="card" style="--accent:var(--c4)">
        <div class="card-head">🎯 迁移公式（可直接套到别的题）</div>
        <div class="card-body"><!-- 填写：先定情绪 → 再挑句式 → 换主语与物象 → 检查是否服务情节；配一个本题实例 --></div>
      </div>
    </div>
  </div>

  <div class="grid2" style="margin-top:18px">
    <div class="card" style="--accent:var(--c5)">
      <div class="card-head">✅ 写完自查 3 条</div>
      <div class="card-body">
        <!-- 填写：3 条 check（data-ck 唯一）：情节不脱离前文 / P1 末能接 P2 首 / 结尾回扣原文主题 -->
        <p style="font-size:13px; color:#666; margin:6px 0 0">勾选状态会保存在本机，讲评时可当堂核对。</p>
      </div>
    </div>
    <div class="card" style="--accent:var(--c3)">
      <div class="card-head">🧭 做题顺序（禁止跳步）</div>
      <div class="card-body"><!-- 填写：三步（CTTPP 拆解 → IDEA 构思 → 调用词句写作）+ 教师小贴士 --></div>
    </div>
  </div>
</section>

<div class="footer-note">
  <!-- 填写：材料出处、语料出处、生成日期 -->
</div>
"""

TEMPLATE = """<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title><!-- 填写：页面标题 --></title>
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Fredoka:wght@400;500;600;700&family=Nunito:wght@400;600;700;800&display=swap" rel="stylesheet">
<style>
%(CSS)s
</style>
</head>
<body>
%(BODY)s
<script>
%(JS)s
</script>
</body>
</html>
"""


def main():
    out = TEMPLATE % {"CSS": CSS.strip(), "BODY": BODY.strip(), "JS": JS.strip()}
    path = os.path.join(SKILL, "assets", "template.html")
    os.makedirs(os.path.dirname(path), exist_ok=True)
    io.open(path, "w", encoding="utf-8").write(out)
    print("写入", path)
    print("总长度", len(out))
    print("CSS", len(CSS), "| BODY", len(BODY), "| JS", len(JS))
    for ph in ("/*@BLOCKS@*/", "/*@ACTCOUNT@*/", "/*@CKPREFIX@*/"):
        assert ph in out, ph
    print("三个占位符就位")


if __name__ == "__main__":
    main()
