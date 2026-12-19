// 通用「章节条」验收：适用于任意新版模板讲评页
// 用法: node verify_switch_generic.js <html路径> <输出目录> [宽度列表 如 800,960,1600]
const path = require('path');
const { chromium } = require('playwright-core');
const HTML = process.argv[2];
const OUTDIR = process.argv[3];
const WIDTHS = (process.argv[4] || '800,960,1600').split(',').map(s => parseInt(s.trim(), 10)).filter(Boolean);
const fs = require('fs');
const R = [];
const rec = (n, ok, d) => R.push({ check: n, result: ok === null ? 'INFO' : (ok ? 'PASS' : 'FAIL'), detail: String(d == null ? '' : d).slice(0, 420) });

const ST = () => {
  const vis = [...document.querySelectorAll('[data-section]')].filter(e => !e.hidden && e.getBoundingClientRect().width > 0);
  const active = vis.length === 1 ? vis[0] : null;
  const strip = document.getElementById('tfixQuickSwitch');
  const r = el => { if (!el) return null; const b = el.getBoundingClientRect(); return { w: Math.round(b.width), h: Math.round(b.height), y: Math.round(b.y), inView: b.width > 0 && b.height > 0 && b.top >= -1 && b.bottom <= innerHeight + 1 && b.left >= -1 && b.right <= innerWidth + 1 }; };
  const btn = b => { const q = b.getBoundingClientRect(); if (q.width === 0) return 'zerobox'; const cx = Math.min(Math.max(q.x + q.width / 2, 2), innerWidth - 2), cy = Math.min(Math.max(q.y + q.height / 2, 2), innerHeight - 2); const t = document.elementFromPoint(cx, cy); return (t === b || b.contains(t)) ? 'ok' : 'covered-by:' + t.tagName; };
  const grab = attr => strip ? [...strip.querySelectorAll('button[' + attr + ']')].map(b => ({ k: b.getAttribute(attr), cur: b.getAttribute('aria-current') === 'true', hit: btn(b), h: Math.round(b.getBoundingClientRect().height) })) : [];
  return {
    vw: innerWidth, active: active ? (active.dataset.section || active.id) : ('N=' + vis.length),
    sectionCount: document.querySelectorAll('[data-section]').length,
    strip: !!strip, parent: strip && strip.parentNode ? (strip.parentNode.id || strip.parentNode.tagName) : null,
    stripGeo: r(strip),
    boards: grab('data-tfix-kind'), secs: grab('data-tfix-sid'),
    hOverflow: document.documentElement.scrollWidth > document.documentElement.clientWidth + 2
  };
};
const S = p => p.evaluate(ST);

async function tap(page, sel) {
  const i = await page.evaluate(s => { const e = document.querySelector(s); if (!e) return null; e.scrollIntoView({ block: 'center', behavior: 'instant' }); const b = e.getBoundingClientRect(); const cx = Math.min(Math.max(b.x + b.width / 2, 2), innerWidth - 2), cy = Math.min(Math.max(b.y + b.height / 2, 2), innerHeight - 2); return { cx, cy }; }, sel);
  if (!i) return false;
  await page.waitForTimeout(150);
  try { await page.touchscreen.tap(i.cx, i.cy); } catch { await page.mouse.click(i.cx, i.cy); }
  await page.waitForTimeout(800);
  return true;
}

(async () => {
  const browser = await chromium.launch({ headless: true, ...(process.env.PW_CHANNEL ? { channel: process.env.PW_CHANNEL } : {}) });
  const url = 'file:///' + HTML.replace(/\\/g, '/');
  for (const w of WIDTHS) {
    const page = await browser.newPage({ viewport: { width: w, height: w <= 800 ? 500 : 700 }, hasTouch: true, isMobile: true, deviceScaleFactor: 2 });
    page.setDefaultTimeout(9000);
    const errs = [];
    page.on('console', m => { if (m.type() === 'error') errs.push(m.text().slice(0, 120)); });
    page.on('pageerror', e => errs.push('PAGEERROR ' + String(e).slice(0, 120)));
    await page.goto(url, { waitUntil: 'load' });
    await page.waitForTimeout(2500);
    const rec2 = (n, ok, d) => rec('[' + w + 'px] ' + n, ok, d);

    let s = await S(page);
    rec2('切换条已注入且在视口内', s.strip && s.stripGeo && s.stripGeo.inView, JSON.stringify({ parent: s.parent, geo: s.stripGeo }));
    rec2('板块/篇目按钮均可点（未被遮挡）', s.boards.length > 0 && s.secs.length > 0 && s.boards.every(b => b.hit === 'ok') && s.secs.every(b => b.hit === 'ok'), JSON.stringify({ b: s.boards.map(x => x.hit), s: s.secs.map(x => x.hit) }));
    rec2('按钮高度 >= 34px', s.boards.every(b => b.h >= 34) && s.secs.every(b => b.h >= 34), JSON.stringify({ b: s.boards.map(x => x.h), s: s.secs.map(x => x.h) }));
    rec2('无横向溢出', !s.hOverflow, 'vw=' + s.vw + ' secCount=' + s.sectionCount);

    // 逐个篇目按钮：点击后应显示对应 section
    const secIds = s.secs.map(x => x.k);
    let secOK = 0, secBad = [];
    for (const sid of secIds) {
      await tap(page, '#tfixQuickSwitch button[data-tfix-sid="' + sid + '"]');
      const st = await S(page);
      if (String(st.active) === String(sid)) secOK++; else secBad.push(sid + '->' + st.active);
    }
    rec2('★逐个点篇目按钮都能切到对应章节 (' + secOK + '/' + secIds.length + ')', secOK === secIds.length && secIds.length > 0, JSON.stringify({ bad: secBad }));

    // 逐个板块按钮：点击后篇目行应换成该板块的章节，且当前章节在其中
    const boards = s.boards.map(x => x.k);
    let bOK = 0, bBad = [];
    for (const k of boards) {
      const before = (await S(page)).secs.map(x => x.k).join(',');
      await tap(page, '#tfixQuickSwitch button[data-tfix-kind="' + k + '"]');
      const st = await S(page);
      const after = st.secs.map(x => x.k);
      if (after.includes(String(st.active)) && st.secs.length > 0) bOK++; else bBad.push(k + '|before=' + before + '|after=' + after.join(',') + '|active=' + st.active);
    }
    rec2('★逐个点板块按钮都能切且有对应章节 (' + bOK + '/' + boards.length + ')', bOK === boards.length && boards.length > 0, JSON.stringify({ bad: bBad }));

    rec2('控制台错误', errs.length === 0, JSON.stringify(errs.slice(0, 3)));
    await page.close();
  }
  await browser.close();
  const fails = R.filter(r => r.result === 'FAIL');
  fs.writeFileSync(path.join(OUTDIR, 'verify_generic_' + path.basename(HTML, '.html').slice(0, 20) + '.json'), JSON.stringify({ file: HTML, total: R.length, fail: fails.length, fails, all: R }, null, 1), 'utf8');
  console.log('==== ' + path.basename(HTML) + ' ====  TOTAL ' + R.length + ' FAIL ' + fails.length);
  R.forEach(r => console.log(r.result, '|', r.check, '|', r.detail));
})();
