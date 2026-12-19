/*
 * 课件自检：先 node --check 语法，再用 jsdom 跑一遍交互与结构。
 *   用法： NODE_PATH=/Users/sunsanwu/.workbuddy/binaries/node/workspace/node_modules \
 *          node check_courseware.js 课件.html
 *
 * 检查项：
 *   1. E 数组字段齐整（og / h1 / h2 / th / p×2 / 每段 d×1-5 / 每条含 《》高亮）
 *   2. 每篇可揭晓层数 == 2(主题) + 2(核心·路标图) + 场景数 + 场景数×4(细节) + 3(结尾) + 1(六·全文)
 *      —— 细节分析每条只有 4 层：Interaction / 要点 / 草稿句 / 成句（无“分析”层）
 *   3. 默认全部隐藏、逐层揭晓、全部显示、切换篇目状态独立
 *   4. 成句层带「★ 突出扩展」按钮；Interaction 行的“向外/向内”渲染成圆圈
 *   5. 二卡路标图（①提示句→②时空→③走向→④核心）；要点行 Action/Emotion 圆圈
 *   6. 六、全文：书信卡×2，含译文/好词好句；window.AUD 存在时朗读按钮键值齐全
 */
const fs = require("fs");
const { JSDOM, VirtualConsole } = require("jsdom");

const file = process.argv[2];
if (!file) { console.error("用法: node check_courseware.js <课件.html>"); process.exit(1); }
const html = fs.readFileSync(file, "utf8");

const dom = new JSDOM(html, { runScripts: "dangerously", virtualConsole: new VirtualConsole() });
const w = dom.window, d = w.document;
const E = w.eval("E");
let err = [];

// ---- 1. 数据 ----
if (!Array.isArray(E) || !E.length) err.push("E 为空");
E.forEach((e, i) => {
  const p = "篇" + (i + 1);
  if (!e.t) err.push(p + " 缺 t");
  if (!Array.isArray(e.og) || !e.og.length) err.push(p + " 缺题目原文 og");
  if (!e.h1 || !e.h2) err.push(p + " 缺提示句");
  if (!Array.isArray(e.th) || e.th.length < 2) err.push(p + " 主题探索少于2条");
  if (!Array.isArray(e.p) || e.p.length !== 2) err.push(p + " 段落数 != 2");
  if (!Array.isArray(e.end) || e.end.length !== 3) err.push(p + " 结尾项 != 3");
  (e.p || []).forEach((pp, j) => {
    if (!pp.sp || !pp.core) err.push(p + " P" + (j + 1) + " 缺时空/核心情节");
    if (!Array.isArray(pp.d) || pp.d.length < 1 || pp.d.length > 5)
      err.push(p + " P" + (j + 1) + " 分解情节数越界(1-5)");
    (pp.d || []).forEach((s, k) => {
      ["i", "a", "d", "s", "c"].forEach(f => { if (!s[f]) err.push(p + " P" + (j + 1) + " 情节" + (k + 1) + " 缺 " + f); });
      if ("z" in (s || {})) err.push(p + " P" + (j + 1) + " 情节" + (k + 1) + " 仍带分析 z（已取消）");
      if (s.i && !/^(向外|向内)/.test(s.i)) err.push(p + " P" + (j + 1) + " 情节" + (k + 1) + " Interaction 行未以向外/向内开头");
      if (s.i && /Interaction/.test(s.i)) err.push(p + " P" + (j + 1) + " 情节" + (k + 1) + " 重复写 Interaction 前缀");
      if (s.s && !s.s.includes("《")) err.push(p + " P" + (j + 1) + " 情节" + (k + 1) + " 成句无《》高亮");
      if (s.d && s.d.split(/\s+/).length > 20) err.push(p + " P" + (j + 1) + " 情节" + (k + 1) + " 草稿句过长(>20词)");
    });
  });
});

// ---- 2. 渲染 ----
w.enter();
w.go(0);
const per = d.querySelectorAll(".lay").length;
const scenes0 = E[0].p.reduce((x, p) => x + p.d.length, 0);
const want0 = 2 + 2 + scenes0 + scenes0 * 4 + 3 + 1;
if (per !== want0) err.push("第1篇层数 " + per + " != " + want0);
if (d.querySelectorAll(".ct > .ph").length !== per) err.push("默认未全部隐藏");
const cards = [...d.querySelectorAll("#main .card h2")].map(x => x.textContent);
const want = ["题目原文", "主题探索", "情节推测", "分解情节", "细节分析", "主题句的表现方式", "全文"];
want.forEach(k => { if (!cards.some(c => c.includes(k))) err.push("缺卡片：" + k); });

// ---- 3. 交互 ----
for (let i = 0; i < per; i++) w.step(1);
const prog = d.getElementById("prog").textContent;
if (!prog.includes(per + " / " + per)) err.push("逐层揭晓未到底：" + prog);
w.allshow(0);
if (!d.getElementById("prog").textContent.startsWith("已显示 0")) err.push("全部收起失败");
w.allshow(1);
const mini = [...d.querySelectorAll(".mini")].filter(b => b.textContent.includes("突出")).length;
if (mini !== scenes0) err.push("突出按钮 " + mini + " != 第1篇分解情节数 " + scenes0);
if (d.querySelectorAll("mark").length < scenes0) err.push("高亮数少于第1篇分解情节数");
const dirs = d.querySelectorAll(".dir").length;
if (dirs !== scenes0 * 2) err.push("向外/向内圆圈 " + dirs + " != " + scenes0 * 2 + "（分解情节 + 细节分析各一处）");

// ---- 3.5 新功能：路标图 / 圆圈标签 / 六·全文翻转卡 / 竖排侧栏 / 手写 / 音频 ----
const road = d.querySelectorAll(".road").length, rs = d.querySelectorAll(".rs").length;
if (road !== 2) err.push("路标图 " + road + " != 2（每段一张）");
if (rs !== 8) err.push("路标站 " + rs + " != 8（每图 4 站）");
["提示句", "时空推进", "主题走向", "核心情节"].forEach(k => {
  if (![...d.querySelectorAll(".rk")].some(x => x.textContent.includes(k))) err.push("路标缺站：" + k);
});
// 六·全文：一张翻转卡，正面英文全文 / 背面中文逐句（好词好句已取消）
const flips = d.querySelectorAll(".flip").length;
if (flips !== 1) err.push("翻转卡 " + flips + " != 1（全文不再分两张）");
if (d.querySelectorAll(".face.front").length !== 1 || d.querySelectorAll(".face.back").length !== 1)
  err.push("翻转卡缺正/反面");
if (d.body.textContent.includes("★ 好词好句") || d.querySelectorAll(".lgood").length)
  err.push("六·全文仍留有“好词好句”");
if (d.body.textContent.includes("提示句：") && d.querySelector(".ltip")) err.push("全文仍显示“提示句”字样");
const cnl = d.querySelectorAll(".cnline").length, cnno = d.querySelectorAll(".cnno").length;
if (cnl !== scenes0) err.push("中文句行 " + cnl + " != 全篇分解情节数 " + scenes0);
if (cnno !== scenes0) err.push("句号圆圈 " + cnno + " != " + scenes0);
if (d.querySelectorAll(".vb").length < scenes0) err.push("译文未突出动词（.vb 少于句数）");
if (d.querySelectorAll(".vt").length < scenes0) err.push("译文动词缺英文提示（.vt 少于句数）");
if (!d.querySelector(".face.back .lbody")) err.push("翻转背面无中文");
const tgs = d.querySelectorAll(".tg").length;
if (tgs < scenes0) err.push("要点圆圈标签 " + tgs + " < 分解情节数 " + scenes0);
if (![...d.querySelectorAll(".tg")].some(x => /Action|Emotion/.test(x.textContent) && x.classList.contains("r")))
  err.push("Action/Emotion 未用红色圆圈");
// 顶部瘦身：字号/背景/手写移出顶栏，改右侧竖排侧栏
if (d.querySelectorAll("header .tbtn").length) err.push("顶栏仍留有背景色块按钮");
if (d.querySelectorAll("header .fbtn").length > 2) err.push("顶栏按钮仍多于 2 个（只留首页/隐藏顶栏）");
const sbits = d.querySelectorAll("#sbar .sbit").length;
if (sbits !== 3) err.push("右侧竖排条 " + sbits + " != 3（手写/字号/背景）");
if (d.querySelectorAll("#sbar .sbit .sdd").length !== 3) err.push("竖排条缺下拉面板");
const penbtn = [...d.querySelectorAll("#sbit-pen .sd")].map(b => b.textContent);
["铅笔", "直线", "矩形", "撤销", "清除"].forEach(k => { if (!penbtn.includes(k)) err.push("手写工具缺：" + k); });
if (!d.getElementById("drawn")) err.push("缺手写画布 #drawn");
// 字体统一：body 应以 Times New Roman 打头
const cssTxt = d.querySelector("style").textContent;
if (!/body\{[^}]*Times New Roman/.test(cssTxt)) err.push("body 字体未以 Times New Roman 打头");
if (/Georgia/.test(cssTxt)) err.push("仍有 Georgia 字体残留（英文应统一 Times New Roman）");
const audKeys = Object.keys(w.AUD || {});
if (audKeys.length) {
  const need = E.map((e, i) => "p" + String(i + 1).padStart(2, "0"));
  need.forEach(k => { if (!w.AUD[k]) err.push("缺音频键：" + k); });
  const pbs = [...d.querySelectorAll(".lbar .btn[data-k]")];
  if (pbs.length !== 1) err.push("朗读按钮 " + pbs.length + " != 1（全文合并为一段）");
}
// 破折号残留：向外/向内圆圈后不应再接 ——
if (/dir (out|in)">[^<]*<\/span>——/.test(d.body.innerHTML)) err.push("向内/向外圆圈后仍有破折号");

// ---- 4. 多篇切换 ----
if (E.length > 1) {
  const last = E.length - 1;
  const sc = E[last].p.reduce((x, p) => x + p.d.length, 0);
  const wantL = 2 + 2 + sc + sc * 4 + 3 + 1;
  w.go(last);
  if (d.querySelectorAll(".lay").length !== wantL)
    err.push("第" + (last + 1) + "篇层数 " + d.querySelectorAll(".lay").length + " != " + wantL);
  if (!d.getElementById("prog").textContent.startsWith("已显示 0")) err.push("篇目状态未独立");
}

// ---- 5. 顶栏/底栏 ----
w.hdTog();
const hid = d.body.classList.contains("hidehd");
w.hdTog();
if (!hid) err.push("隐藏顶栏失效");
if (!/body\.hidehd \.nextbar\{display:none !important;\}/.test(d.querySelector("style").textContent))
  err.push("底栏未随顶栏隐藏");

const scenes = E.reduce((a, e) => a + e.p.reduce((x, p) => x + p.d.length, 0), 0);
console.log("篇数 %d | 分解情节 %d | 第1篇 %d 层 | 卡片 %d 张", E.length, scenes, per, cards.length);
console.log("卡片顺序：", cards.map(c => c.replace("收起原文", "")).join(" → "));
if (err.length) { console.log("❌ 问题 %d 项：", err.length); err.slice(0, 20).forEach(x => console.log("   -", x)); process.exit(1); }
console.log("✅ 全部通过");
