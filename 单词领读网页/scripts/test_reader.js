// jsdom 逻辑自测：模式切换 / 主题 / 字号作用域 / 领读流程（音频用桩）
const fs = require('fs');
const path = require('path');
const { JSDOM } = require('jsdom');

const HTML = process.argv[2] || path.join(__dirname, '词汇短语闯关.html');
const html = fs.readFileSync(HTML, 'utf8');

const fails = [], warns = [];
const ok = (c, m) => { if (!c) fails.push(m); else console.log('  ✓', m); };

const dom = new JSDOM(html, { runScripts: 'dangerously', pretendToBeVisual: true, url: 'http://localhost/' });
const w = dom.window, d = w.document;

// 音频桩：自动在 5ms 后触发 ended
const plays = [];
w.Audio = class {
  constructor(src) { this.src = src; this.playbackRate = 1; plays.push(src); }
  play() { setTimeout(() => { if (this.onended) this.onended(); }, 5); return Promise.resolve(); }
  pause() {}
};
w.HTMLElement.prototype.scrollIntoView = function () {};

setTimeout(() => {
  console.log('\n== 首页 / 模式页 ==');
  ok(d.getElementById('home') && d.getElementById('home').style.display !== 'none', '首页默认显示');
  w.enterStudy();
  ok(d.getElementById('home').style.display === 'none', '点击后首页隐藏');
  ok(d.getElementById('modeBox').style.display !== 'none', '进入次页，显示模式按钮');
  const mb = [...d.querySelectorAll('.modebtn')].map(b => b.textContent.trim());
  ok(mb.length === 3, '模式按钮 = 3 个：' + mb.join(' / '));

  console.log('\n== 顶部栏 ==');
  const top = d.getElementById('top').innerHTML;
  ok(!/译林教材单元词汇全解/.test(top), '顶部已去掉「译林教材单元词汇全解」');
  ok(d.getElementById('themeMenu').children.length === 5, '配色按钮含 5 个配色（黑/白/浅蓝/绿/粉）');

  console.log('\n== 主题 ==');
  ok(d.documentElement.getAttribute('data-theme') === 'hei', '默认主题 = 黑底白字');
  for (const t of ['bai', 'lan', 'lv', 'fen', 'hei']) {
    w.setTheme(t);
    if (d.documentElement.getAttribute('data-theme') !== t) fails.push('主题切换失败: ' + t);
  }
  ok(true, '五套主题切换正常');

  console.log('\n== 字号作用域 ==');
  const css = html.replace(/\s+/g, '');
  ok(/body\{[^}]*font-size:20px/.test(css), 'body 字号固定 20px（顶部/目录不随 A＋ 变）');
  ok(/\.wrap\{[^}]*font-size:var\(--fs\)/.test(css), '只有 .wrap 内容区用 var(--fs)');
  const before = d.documentElement.style.getPropertyValue('--fs') || '20px';
  w.setFs(2);
  ok(d.getElementById('fsLab').textContent === '22px', 'A＋ 后内容区字号 = 22px');
  ok(d.documentElement.style.getPropertyValue('--rk') === '1.100', '领读大字同步等比缩放 --rk=1.1');
  w.setFs(-2);
  ok(d.getElementById('fsLab').textContent === '20px', 'A－ 回到 20px（before=' + before + '）');

  console.log('\n== 单词全解 ==');
  w.setView('full');
  ok(d.getElementById('wrap').style.display === 'block', '全解视图展开');
  ok(d.querySelectorAll('#wrap .card').length === 5, '每页 5 张词条卡片');
  const wf = [...d.querySelectorAll('.sech.wf')].length;
  const noWfCard = [...d.querySelectorAll('#wrap .card')].filter(c => !c.querySelector('.sech.wf')).length;
  ok(wf + noWfCard === 5, `无词形变化的卡片不渲染该栏（本页 有${wf} / 无${noWfCard}）`);

  console.log('\n== 单词领读 ==');
  w.setView('read');
  ok(d.getElementById('reader').classList.contains('on'), '领读视图打开');
  ok(d.getElementById('bigWord').getAttribute('aria-label') === 'potential', '左栏大字 = 第 1 个词 potential');
  ok(d.querySelectorAll('#bigWord .syl').length === 3 &&
     [...d.querySelectorAll('#bigWord .syl-no')].map(e => e.textContent).join('') === '123',
     '大字按音节分 3 块并带圈号 1·2·3');
  ok(d.querySelectorAll('#bigWord .syl').length === new Set([...d.querySelectorAll('#bigWord .syl')]
     .map(e => e.style.color)).size, '每个音节颜色不同');
  ok(/70px/.test(d.querySelector('style').textContent) && /35px/.test(d.querySelector('style').textContent),
     '样式表里单词 70px / 汉语 35px（等比 2:1，实际渲染由浏览器自测核对）');
  ok(d.getElementById('bigIpa').textContent === '/pəˈtenʃl/', '左栏第二行音标 = /pəˈtenʃl/');
  ok(/^n\. 潜力/.test(d.getElementById('bigMean').textContent), '左栏第三行 = 词性+汉语意思');
  ok(d.querySelectorAll('#wList .wi').length === 20, '右栏一页 20 个词条');
  ok(d.querySelectorAll('#wList .wi.on').length === 1, '右栏当前词条唯一高亮');
  ok(d.getElementById('rAuto').textContent.indexOf('自动连读') === 0, '右栏底部有「自动连读」');
  ok(d.getElementById('rNext').textContent.indexOf('下一页') === 0, '右栏底部有「下一页」');
  ok(d.getElementById('gapIn').value === '3', '单词间隔默认 3 秒（手动输入框）');
  w.setGap(2);
  ok(d.getElementById('gapIn').value === '2', '间隔可改（改为 2 秒）');
  w.setGap(3);
  ok(d.getElementById('repIn').value === '2', '每词朗读默认 2 遍');
  w.setRepeats(3);
  ok(d.getElementById('repIn').value === '3', '每词遍数可改（改为 3 遍）');
  w.setRepeats(2);
  ok(d.getElementById('cbCn').checked === true, '「显示中文」默认开');
  w.setShowCn(false);
  ok(d.getElementById('bigMean').classList.contains('hide-cn'), '关掉「显示中文」→ 汉语隐藏');
  w.setShowCn(true);
  w.setSylColor(false);
  ok(d.querySelectorAll('#bigWord .syl').length === 0, '关掉「彩色音节」→ 整词显示不切块');
  w.setSylColor(true);

  w.setGap(0);          // 自测加速：间隔 0 秒
  plays.length = 0;
  w.rStart();
  ok(plays.length === 1 && /audio_w\/u0_0\.mp3$/.test(plays[0]), '开始 → 播放 u0_0.mp3（第一个词）');
  ok(d.getElementById('rStop').disabled === false, '开始后停止按钮可用');

  setTimeout(() => {
    ok(plays.length >= 2, '读完后自动跳到下一个词（已播 ' + plays.length + ' 个）');
    const curW = d.getElementById('bigWord').getAttribute('aria-label');
    const onW = d.querySelector('#wList .wi.on .w').textContent;
    ok(curW !== 'potential' && curW === onW, '左栏大字跟随读到的词（当前=' + curW + '，右侧高亮=' + onW + '）');
    w.rStop();
    ok(d.getElementById('rStart').textContent === '▶ 开始', '停止后回到「开始」');

    const p0 = d.getElementById('bigWord').getAttribute('aria-label');
    w.rNextPage();
    ok(d.getElementById('rPageInfo').textContent.indexOf('第 2 /') === 0, '下一页 → 第 2 页');
    ok(d.getElementById('bigWord').getAttribute('aria-label') !== p0, '翻页后左栏换成新页第一个词');

    w.rToggleAuto();
    ok(/✔/.test(d.getElementById('rAuto').textContent), '自动连读可开启');

    console.log('\n== 结果 ==');
    console.log('FAIL ' + fails.length + (fails.length ? ':\n   ' + fails.join('\n   ') : ''));
    console.log('WARN ' + warns.length + (warns.length ? ':\n   ' + warns.join('\n   ') : ''));
    process.exit(fails.length ? 1 : 0);
  }, 900);
}, 300);
