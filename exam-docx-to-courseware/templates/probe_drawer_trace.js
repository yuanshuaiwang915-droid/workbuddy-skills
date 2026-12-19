// 抽屉状态变化打桩：记录 setNav / activateSection 调用与调用栈
const path = require('path');
const { chromium } = require('playwright-core');
const HTML = process.argv[2];
const OUTDIR = process.argv[3];
const fs = require('fs');

(async () => {
  const browser = await chromium.launch({ headless: true, ...(process.env.PW_CHANNEL ? { channel: process.env.PW_CHANNEL } : {}) });
  const page = await browser.newPage({ viewport: { width: 768, height: 1024 }, hasTouch: true, isMobile: true, deviceScaleFactor: 2 });
  page.setDefaultTimeout(8000);
  await page.goto('file:///' + HTML.replace(/\\/g, '/'), { waitUntil: 'load' });
  await page.waitForTimeout(2400);

  // 打桩
  await page.evaluate(() => {
    window.__trace = [];
    const now = () => Math.round(performance.now());
    const note = (kind, detail, stack) => window.__trace.push({ t: now(), kind, detail, stack: (stack || '').split('\n').slice(1, 5).join(' <- ').slice(0, 300) });
    const origSetNav = window.setNav;
    window.setNav = function (open) { note('setNav', String(open), new Error().stack); return origSetNav.apply(this, arguments); };
    const origAct = window.activateSection;
    window.activateSection = function (sid, sc) { note('activateSection', String(sid), new Error().stack); return origAct.apply(this, arguments); };
    const origRail = window.fusionRail;
    if (typeof origRail === 'function') window.fusionRail = function () { note('fusionRail', '', new Error().stack); return origRail.apply(this, arguments); };
    // MutationObserver 记录 #nav class 变化
    const nav = document.querySelector('#nav');
    new MutationObserver(muts => muts.forEach(m => { if (m.attributeName === 'class') note('nav.class', nav.className, ''); })).observe(nav, { attributes: true });
    note('hook-installed', 'setNav=' + typeof window.setNav, '');
  });

  const step = async (name, fn) => {
    await page.evaluate(() => { window.__trace.push({ t: Math.round(performance.now()), kind: '=== STEP ===', detail: '', stack: '' }); });
    await fn();
    await page.waitForTimeout(700);
    const st = await page.evaluate(() => ({ navCls: document.querySelector('#nav').className, railW: Math.round(document.querySelector('#railSection').getBoundingClientRect().width), sec: [...document.querySelectorAll('[id^=section-]')].filter(e => !e.hidden && e.getBoundingClientRect().width > 0).map(e => e.id).join(','), cur: (() => { const v = [...document.querySelectorAll('[id^=section-]')].filter(e => !e.hidden && e.getBoundingClientRect().width > 0)[0]; const c = v && v.querySelector('.qcard.current-q'); return c ? c.id : null; })() }));
    trace.push({ step: name, ...st });
  };
  const trace = [];

  await step('01-初始', async () => { });
  await step('02-tap 目录按钮', async () => {
    const b = await page.evaluate(() => { const r = document.querySelector('#chapterMenu').getBoundingClientRect(); return { x: r.x + r.width / 2, y: r.y + r.height / 2 }; });
    await page.touchscreen.tap(b.x, b.y);
  });
  await step('03-抽屉内 selectOption 篇目C', async () => {
    await page.selectOption('#railSection', 'C').catch(() => page.evaluate(() => { const e = document.querySelector('#railSection'); e.value = 'C'; e.dispatchEvent(new Event('change', { bubbles: true })); }));
  });
  await step('04-再去 tap 目录按钮', async () => {
    const b = await page.evaluate(() => { const e = document.querySelector('#chapterMenu'); const r = e.getBoundingClientRect(); return { x: r.x + r.width / 2, y: r.y + r.height / 2, w: r.width }; });
    if (b.w > 0) await page.touchscreen.tap(b.x, b.y);
  });
  await step('05-再用原生 change 切篇目B（抽屉若开）', async () => {
    await page.evaluate(() => { const e = document.querySelector('#railSection'); e.value = 'B'; e.dispatchEvent(new Event('change', { bubbles: true })); });
  });

  const jsTrace = await page.evaluate(() => window.__trace);
  fs.writeFileSync(path.join(OUTDIR, 'drawer_trace.json'), JSON.stringify({ steps: trace, jsTrace }, null, 1), 'utf8');
  console.log('--- STEPS ---');
  trace.forEach(t => console.log(JSON.stringify(t)));
  console.log('--- JS TRACE ---');
  jsTrace.forEach(t => console.log(t.kind, '|', t.detail, '|', t.stack));
  await browser.close();
})();
