// 单文件版隔离验证：HTML 放在没有任何 audio_w 的空目录里，仍应能正常朗读
const path = require('path');
const { chromium } = require('playwright');

const DIR = process.argv[2] || '/tmp/single_test';
const fs = require('fs');
const htmlName = fs.readdirSync(DIR).find(f => f.endsWith('.html'));
const HTML = 'file://' + path.join(DIR, htmlName);
let fail = 0, warn = 0;
const ok = (c, m) => { console.log((c ? '  ✓ ' : '  ✗ ') + m); if (!c) fail++; };
const wn = (c, m) => { if (!c) { console.log('  ⚠ ' + m); warn++; } };

(async () => {
  const b = await chromium.launch({ channel: 'msedge', args: ['--autoplay-policy=no-user-gesture-required'] });
  const p = await b.newPage({ viewport: { width: 1440, height: 900 } });
  // 领读页用 new Audio()，不挂 DOM → 拦构造记录实例
  await p.addInitScript(() => {
    const O = window.Audio;
    window.__auds = [];
    window.Audio = function (src) { const a = new O(src); window.__auds.push(a); return a; };
    window.Audio.prototype = O.prototype;
  });

  const errs = [];
  p.on('pageerror', e => errs.push(String(e)));
  p.on('requestfailed', r => console.log('  ✗ 资源加载失败:', r.url().slice(0, 160)));
  p.on('console', m => { if (m.type() === 'error') errs.push('console: ' + m.text()); });

  await p.goto(HTML);
  await p.waitForTimeout(1500);
  ok(await p.locator('#home').isVisible(), '封面显示（无外部依赖也能打开）');

  await p.click('#home .enter');
  await p.waitForTimeout(200);
  await p.click('#modeBox .modebtn:nth-child(1)');   // 单词领读
  await p.waitForTimeout(500);

  ok(await p.locator('.rleft').isVisible(), '领读页打开');
  ok(await p.locator('#wList .wi').count() === 20, '右栏一页 20 个词条');

  // 开始朗读
  await p.click('#rStart');
  await p.waitForTimeout(2500);

  const st = await p.evaluate(() => {
    const a = (window.__auds || [])[window.__auds.length - 1];
    return {
      src: (a && a.currentSrc || '').slice(0, 30),
      t: a ? +a.currentTime.toFixed(2) : -1,
      dur: a ? +(a.duration || 0).toFixed(2) : -1,
      word: document.querySelector('#bigWord').textContent,
      on: (document.querySelector('.wi.on') || {}).textContent || ''
    };
  });
  ok(st.src.startsWith('data:audio/mpeg'), '音频走内嵌 data URI（' + st.src + '…）');
  ok(st.t > 0, '朗读推进中（currentTime=' + st.t + 's / 时长 ' + st.dur + 's）');
  ok(st.word && st.on.includes(st.word), '左栏大字与右栏高亮同步（' + st.word + '）');

  await p.screenshot({ path: path.join(DIR, '单文件版-朗读中.png') });

  // 翻页 + 自动连读
  await p.click('#rNext');
  await p.waitForTimeout(400);
  const pg = await p.evaluate(() => document.querySelector('#rPageInfo').textContent);
  ok(/第\s*\d+\s*\/\s*\d+/.test(pg), '下一页可用（' + pg.trim() + '）');
  await p.click('#rAuto');
  const on = await p.evaluate(() => document.querySelector('#rAuto').classList.contains('on'));
  ok(on, '自动连读可开启');

  ok(errs.length === 0, '无 JS 报错' + (errs.length ? '：' + errs.slice(0, 3).join(' | ') : ''));
  await b.close();
  console.log('\nFAIL ' + fail + '  WARN ' + warn);
})();
