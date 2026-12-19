// 「章节条 / 切换条」验收（所有宽度都必须可见可点；重点：三星 P200 的 800px 与 960px）
const path = require('path');
const { chromium } = require('playwright-core');
const HTML = process.argv[2];
const OUTDIR = process.argv[3];
const fs = require('fs');
const R = [];
const rec = (n, ok, d) => R.push({ check: n, result: ok === null ? 'INFO' : (ok ? 'PASS' : 'FAIL'), detail: String(d == null ? '' : d).slice(0, 560) });

const ST = () => {
  const vis = () => [...document.querySelectorAll('[id^=section-]')].filter(e => !e.hidden && e.getBoundingClientRect().width > 0);
  const v = vis()[0];
  const r = el => { if (!el) return null; const b = el.getBoundingClientRect(); return { x: Math.round(b.x), y: Math.round(b.y), w: Math.round(b.width), h: Math.round(b.height), inView: b.width > 0 && b.height > 0 && b.top >= -1 && b.bottom <= innerHeight + 1 && b.left >= -1 && b.right <= innerWidth + 1 }; };
  const strip = document.getElementById('tfixQuickSwitch');
  const bar = document.querySelector('#bar');
  const pick = (root, attr) => root ? [...root.querySelectorAll('button[' + attr + ']')].map(b => ({ k: b.getAttribute(attr), t: b.textContent.trim(), cur: b.getAttribute('aria-current') === 'true', geo: r(b), hit: (() => { const q = b.getBoundingClientRect(); if (q.width === 0) return 'zerobox'; const cx = Math.min(Math.max(q.x + q.width / 2, 2), innerWidth - 2), cy = Math.min(Math.max(q.y + q.height / 2, 2), innerHeight - 2); const t = document.elementFromPoint(cx, cy); return (t === b || b.contains(t)) ? 'ok' : 'covered-by:' + t.tagName + '.' + String(t.className).slice(0, 40); })() })) : [];
  return {
    vw: innerWidth, vh: innerHeight,
    sec: v ? v.id : null,
    curQ: (() => { if (!v) return null; const c = v.querySelector('.qcard.current-q'); return c ? c.id.replace(/^q-/, '') : null; })(),
    stripExists: !!strip,
    stripParent: strip && strip.parentNode ? (strip.parentNode.id || strip.parentNode.tagName) : null,
    stripGeo: r(strip),
    stripBoard: pick(strip, 'data-tfix-kind'), stripSec: pick(strip, 'data-tfix-sid'),
    barH: bar ? Math.round(bar.getBoundingClientRect().height) : 0,
    railW: getComputedStyle(document.documentElement).getPropertyValue('--rail-width').trim(),
    hOverflow: document.documentElement.scrollWidth > document.documentElement.clientWidth + 2,
    barCovered: (() => { const q = bar && bar.getBoundingClientRect(); if (!q || q.width === 0) return null; const cx = Math.round(q.x + Math.min(q.width / 2, 120)), cy = Math.round(q.y + q.height / 2); const t = document.elementFromPoint(cx, cy); return t && bar.contains(t) ? 'ok' : 'covered-by:' + (t ? t.tagName + '.' + String(t.className).slice(0, 30) : 'null'); })(),
    railSecBtns: pick(document.querySelector('.tfix-railsecs'), 'data-tfix-sid')
  };
};
const S = p => p.evaluate(ST);

async function tapBtn(page, sel) {
  const info = await page.evaluate(s => {
    const e = document.querySelector(s); if (!e) return null;
    e.scrollIntoView({ block: 'center', behavior: 'instant' });
    const b = e.getBoundingClientRect();
    const cx = Math.min(Math.max(b.x + b.width / 2, 2), innerWidth - 2), cy = Math.min(Math.max(b.y + b.height / 2, 2), innerHeight - 2);
    const t = document.elementFromPoint(cx, cy);
    return { cx, cy, w: Math.round(b.width), h: Math.round(b.height), hit: (t === e || e.contains(t)) ? 'ok' : 'covered-by:' + t.tagName + '.' + String(t.className).slice(0, 46) };
  }, sel);
  if (!info) return { ok: false };
  await page.waitForTimeout(200);
  try { await page.touchscreen.tap(info.cx, info.cy); } catch { await page.mouse.click(info.cx, info.cy); }
  await page.waitForTimeout(900);
  return { ok: true, ...info };
}

async function run(browser, label, w, h, dpr) {
  const page = await browser.newPage({ viewport: { width: w, height: h }, hasTouch: true, isMobile: true, deviceScaleFactor: dpr });
  page.setDefaultTimeout(9000);
  const errors = [];
  page.on('console', m => { if (m.type() === 'error') errors.push(m.text().slice(0, 140)); });
  page.on('pageerror', e => errors.push('PAGEERROR ' + String(e).slice(0, 140)));
  const rec2 = (n, ok, d) => rec('[' + label + ' ' + w + 'x' + h + '] ' + n, ok, d);
  const url = 'file:///' + HTML.replace(/\\/g, '/');
  await page.goto(url, { waitUntil: 'load' });
  await page.waitForTimeout(2500);
  const S_ = () => S(page);

  let s = await S_();
  rec2('切换条已注入', s.stripExists, JSON.stringify({ parent: s.stripParent, geo: s.stripGeo }));
  rec2('★切换条在当前宽度可见且在视口内', s.stripGeo && s.stripGeo.inView, JSON.stringify(s.stripGeo));
  rec2('★板块按钮 4 个 + 篇目按钮 4 个', s.stripBoard.length === 4 && s.stripSec.length === 4, JSON.stringify({ b: s.stripBoard.map(x => x.t), s: s.stripSec.map(x => x.k) }));
  rec2('★全部切换条按钮可点（未被遮挡）', s.stripBoard.every(b => b.hit === 'ok') && s.stripSec.every(b => b.hit === 'ok'), JSON.stringify({ b: s.stripBoard.map(x => x.hit), s: s.stripSec.map(x => x.hit) }));
  rec2('按钮高度 >= 34px', s.stripBoard.every(b => b.geo.h >= 34) && s.stripSec.every(b => b.geo.h >= 34), JSON.stringify({ b: s.stripBoard.map(x => x.geo.h), s: s.stripSec.map(x => x.geo.h) }));
  rec2('当前态高亮（阅读 / A 篇）', (s.stripBoard.find(b => b.cur) || {}).t === '阅读' && (s.stripSec.find(b => b.cur) || {}).k === 'A', JSON.stringify({ b: (s.stripBoard.find(b => b.cur) || {}).t, s: (s.stripSec.find(b => b.cur) || {}).k }));
  rec2('无横向溢出', !s.hOverflow, 'scrollW=' + s.vw + ' barH=' + s.barH + ' railW=' + s.railW);
  rec2('工具栏未被切换条遮挡', s.barCovered === 'ok', 'barCovered=' + s.barCovered);
  if (w <= 800) rec2('放置正确：<=800px 时在 #bar 内部', s.stripParent === 'bar', 'parent=' + s.stripParent);
  else rec2('放置正确：>800px 时在 #bar 之后的独立一行', s.stripParent !== 'bar', 'parent=' + s.stripParent);

  const t1 = await tapBtn(page, '#tfixQuickSwitch button[data-tfix-sid="C"]');
  let s1 = await S_();
  rec2('★★ 点「C 篇」切到阅读 C', t1.ok && s1.sec === 'section-C' && t1.hit === 'ok', JSON.stringify({ tap: t1, sec: s1.sec, curQ: s1.curQ }));
  await tapBtn(page, '#tfixQuickSwitch button[data-tfix-sid="D"]');
  rec2('点「D 篇」切到阅读 D', (await S_()).sec === 'section-D', JSON.stringify({ sec: (await S_()).sec }));
  const t3 = await tapBtn(page, '#tfixQuickSwitch button[data-tfix-kind="seven"]');
  let s3 = await S_();
  rec2('★★ 点「七选五」切到七选五节', t3.ok && s3.sec === 'section-S', JSON.stringify({ tap: t3, sec: s3.sec }));
  rec2('切板块后篇目行同步（只剩 S）', s3.stripSec.length >= 1 && s3.stripSec[0].k === 'S', JSON.stringify(s3.stripSec.map(x => x.k)));
  await tapBtn(page, '#tfixQuickSwitch button[data-tfix-kind="cloze"]');
  rec2('点「完形」切到完形节', (await S_()).sec === 'section-E', '');
  await tapBtn(page, '#tfixQuickSwitch button[data-tfix-kind="grammar"]');
  rec2('点「语法」切到语法节', (await S_()).sec === 'section-G', '');
  await tapBtn(page, '#tfixQuickSwitch button[data-tfix-kind="reading"]');
  let s6 = await S_();
  rec2('点「阅读」回到 A 篇（篇目行同步 A—D）', s6.sec === 'section-A' && s6.stripSec.map(b => b.k).join(',') === 'A,B,C,D', JSON.stringify({ sec: s6.sec, s: s6.stripSec.map(b => b.k) }));

  await page.evaluate(() => window.scrollTo(0, 1500));
  await page.waitForTimeout(500);
  let s7 = await S_();
  rec2(w <= 800 ? '滚动后切换条仍可见（在 sticky 顶栏内）' : '滚动后切换条位置（静态行，允许滚出）', w <= 800 ? !!(s7.stripGeo && s7.stripGeo.inView) : null, JSON.stringify(s7.stripGeo));
  await page.evaluate(() => window.scrollTo(0, 0));

  rec2('题号按钮行仍在（v1 功能保留）', await page.evaluate(() => { const v = [...document.querySelectorAll('[id^=section-]')].filter(e => !e.hidden)[0]; return v ? [...v.querySelectorAll('.question-numbers button')].filter(b => b.getBoundingClientRect().width > 0).length : 0; }) > 0, '');
  rec2('控制台错误', errors.length === 0, JSON.stringify(errors.slice(0, 3)));
  await page.close();
}

(async () => {
  const browser = await chromium.launch({ headless: true, ...(process.env.PW_CHANNEL ? { channel: process.env.PW_CHANNEL } : {}) });
  await run(browser, 'P200横屏800', 800, 500, 2.4);
  await run(browser, 'P200@dpr2-960', 960, 600, 2);
  await run(browser, 'P200竖屏500', 500, 800, 2.4);
  await run(browser, '临界1100', 1100, 700, 2);
  await run(browser, '常用1024', 1024, 768, 2);
  await run(browser, '桌面1600', 1600, 900, 1);
  await browser.close();
  const fails = R.filter(r => r.result === 'FAIL');
  fs.writeFileSync(path.join(OUTDIR, 'verify_quick_switch.json'), JSON.stringify({ total: R.length, fail: fails.length, all: R }, null, 1), 'utf8');
  R.forEach(r => console.log(r.result, '|', r.check, '|', r.detail));
  console.log('TOTAL', R.length, 'FAIL', fails.length);
})();
