// 旧内核模拟：删掉新 API 后加载页面，看「题目切换」是否失效
const path = require('path');
const { chromium } = require('playwright-core');
const HTML = process.argv[2];
const OUTDIR = process.argv[3];
const fs = require('fs');
const R = [];
const rec = (n, ok, d) => R.push({ check: n, result: ok === null ? 'INFO' : (ok ? 'PASS' : 'FAIL'), detail: String(d == null ? '' : d).slice(0, 520) });

const ST = () => {
  const v = [...document.querySelectorAll('[id^=section-]')].filter(e => !e.hidden && e.getBoundingClientRect().width > 0)[0];
  const c = v && v.querySelector('.qcard.current-q');
  return {
    sec: v ? v.id : null, cur: c ? c.id.replace(/^q-/, '') : null,
    railExists: !!document.querySelector('#railSection'),
    railOpts: document.querySelector('#railSection') ? document.querySelector('#railSection').options.length : 0,
    fqExists: !!(v && v.querySelector('.fusion-question-select')),
    fqOpts: (() => { const s = v && v.querySelector('.fusion-question-select select'); return s ? s.options.length : 0; })(),
    lessonReady: !!window.__lessonReady,
    fns: { activateSection: typeof window.activateSection, fusionRail: typeof window.fusionRail, selectQuestion: typeof window.selectQuestion }
  };
};
const S = p => p.evaluate(ST);

async function run(browser, label, init) {
  const page = await browser.newPage({ viewport: { width: 1024, height: 768 }, hasTouch: true, isMobile: true });
  page.setDefaultTimeout(9000);
  const errors = [];
  page.on('console', m => { if (m.type() === 'error') errors.push(m.text().slice(0, 200)); });
  page.on('pageerror', e => errors.push('PAGEERROR ' + String(e).slice(0, 300)));
  if (init) await page.addInitScript(init);
  await page.goto('file:///' + HTML.replace(/\\/g, '/'), { waitUntil: 'load' });
  await page.waitForTimeout(2600);
  const rec2 = (n, ok, d) => rec('[' + label + '] ' + n, ok, d);

  let s = await S(page);
  rec2('页面初始化完成（栏目/下拉存在）', s.railExists && s.railOpts > 0 && s.fqExists, JSON.stringify(s));
  rec2('JS 致命错误', errors.filter(e => /PAGEERROR/.test(e)).length === 0, JSON.stringify(errors.slice(0, 3)));

  // 题目下拉切换
  let ok1 = false;
  try { await page.selectOption('#section-A .fusion-question-select select', '23'); ok1 = true; } catch (e) { ok1 = false; }
  await page.waitForTimeout(700);
  let s2 = await S(page);
  rec2('★题目下拉切到 23', ok1 && s2.cur === '23', JSON.stringify({ ok1, cur: s2.cur }));

  // 上一题/下一题
  const okN = await page.evaluate(() => { const b = document.querySelector('#section-A [data-action=nextQ]'); if (!b) return false; b.click(); return true; });
  await page.waitForTimeout(600);
  const s3 = await S(page);
  rec2('★「下一题」按钮', okN && s3.cur === '24', JSON.stringify(s3));

  // 切篇目
  await page.selectOption('#railSection', 'C').catch(() => { });
  await page.waitForTimeout(700);
  const s4 = await S(page);
  rec2('★切篇目到 C', s4.sec === 'section-C', JSON.stringify({ sec: s4.sec, cur: s4.cur }));

  await page.close();
}

(async () => {
  const browser = await chromium.launch({ headless: true, ...(process.env.PW_CHANNEL ? { channel: process.env.PW_CHANNEL } : {}) });
  fs.mkdirSync(OUTDIR, { recursive: true });
  // 基线（现代内核）
  await run(browser, '基线-现代内核', null);
  // 模拟 X5/旧 WebView：删掉 Chrome 92+ / 85+ 的方法
  await run(browser, '模拟-删at()等', () => {
    try { delete Array.prototype.at; } catch (e) { }
    try { delete String.prototype.replaceAll; } catch (e) { }
    try { delete Object.hasOwn; } catch (e) { }
    try { delete Array.prototype.findLast; } catch (e) { }
    try { delete Array.prototype.findLastIndex; } catch (e) { }
    try { delete Object.fromEntries; } catch (e) { }
  });
  // 只删 at()
  await run(browser, '模拟-仅删at()', () => { try { delete Array.prototype.at; } catch (e) { } });
  await browser.close();
  fs.writeFileSync(path.join(OUTDIR, 'probe_legacy.json'), JSON.stringify({ total: R.length, all: R }, null, 1), 'utf8');
  R.forEach(r => console.log(r.result, '|', r.check, '|', r.detail));
  console.log('DONE');
})();
