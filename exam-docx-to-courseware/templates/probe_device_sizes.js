// 三星 SM-P200 等真实平板尺寸下的「切篇目/切板块」可达性实测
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
  const r = el => { if (!el) return null; const b = el.getBoundingClientRect(); return { x: Math.round(b.x), y: Math.round(b.y), w: Math.round(b.width), h: Math.round(b.height), inView: b.width > 0 && b.height > 0 && b.bottom > 0 && b.top < innerHeight && b.right > 0 && b.left < innerWidth }; };
  return {
    vw: innerWidth, vh: innerHeight, dpr: devicePixelRatio,
    sec: v ? v.id : null,
    navCls: document.querySelector('#nav').className,
    navGeo: r(document.querySelector('#nav')),
    railSecGeo: r(document.querySelector('#railSection')),
    railSecOpts: (() => { const s = document.querySelector('#railSection'); return s ? [...s.options].map(o => o.value).join(',') : null; })(),
    groups: [...document.querySelectorAll('.rail-group')].map(g => ({ kind: g.dataset.fusionKind, geo: r(g), text: g.textContent.replace(/\s+/g, ' ').trim().slice(0, 22) })),
    menuGeo: r(document.querySelector('#chapterMenu')),
    backdropHidden: document.querySelector('#navBackdrop') ? document.querySelector('#navBackdrop').hidden : null,
    qnCount: v ? v.querySelectorAll('.question-numbers button').length : 0,
    qnVisible: v ? [...v.querySelectorAll('.question-numbers button')].filter(b => b.getBoundingClientRect().width > 0).length : 0
  };
};
const S = p => p.evaluate(ST);

async function tapSel(page, sel, nth = 0) {
  const info = await page.evaluate(([s, n]) => {
    const e = [...document.querySelectorAll(s)][n]; if (!e) return null;
    e.scrollIntoView({ block: 'center', behavior: 'instant' });
    const b = e.getBoundingClientRect();
    const cx = Math.min(Math.max(b.x + b.width / 2, 2), innerWidth - 2), cy = Math.min(Math.max(b.y + b.height / 2, 2), innerHeight - 2);
    const t = document.elementFromPoint(cx, cy);
    return { cx, cy, w: Math.round(b.width), h: Math.round(b.height), hit: (t === e || e.contains(t)) ? 'ok' : 'covered-by:' + t.tagName + '.' + String(t.className).slice(0, 46) };
  }, [sel, nth]);
  if (!info) return { ok: false };
  await page.waitForTimeout(200);
  try { await page.touchscreen.tap(info.cx, info.cy); } catch { await page.mouse.click(info.cx, info.cy); }
  await page.waitForTimeout(800);
  return { ok: true, ...info };
}

async function run(browser, label, w, h, opts = {}) {
  const page = await browser.newPage({ viewport: { width: w, height: h }, hasTouch: true, isMobile: true, deviceScaleFactor: opts.dpr || 2, ...opts });
  page.setDefaultTimeout(9000);
  const errors = [];
  page.on('console', m => { if (m.type() === 'error') errors.push(m.text().slice(0, 140)); });
  page.on('pageerror', e => errors.push('PAGEERROR ' + String(e).slice(0, 140)));
  const rec2 = (n, ok, d) => rec('[' + label + ' ' + w + 'x' + h + '] ' + n, ok, d);
  const url = 'file:///' + HTML.replace(/\\/g, '/');
  const goto = async () => { await page.goto(url, { waitUntil: 'load' }); await page.waitForTimeout(2400); };
  await goto();

  let s0 = await S(page);
  rec2('初始状态', s0.sec === 'section-A', JSON.stringify({ vw: s0.vw, vh: s0.vh, dpr: s0.dpr, nav: s0.navGeo, rail: s0.railSecGeo, menu: s0.menuGeo, qn: s0.qnCount + '/' + s0.qnVisible }));

  // 判断这一宽度下「切篇目/切板块」走哪条路：抽屉 or 常驻右栏
  const railReachable = s0.railSecGeo && s0.railSecGeo.inView;
  rec2('左栏篇目下拉【无需操作即可见】（常驻右栏）', !!railReachable, JSON.stringify(s0.railSecGeo));
  rec2('存在可点的目录/章节按钮', !!(s0.menuGeo && s0.menuGeo.inView), JSON.stringify(s0.menuGeo));

  // 若不可见，尝试用章节按钮打开抽屉
  if (!railReachable) {
    const t = await tapSel(page, '#chapterMenu');
    let s1 = await S(page);
    rec2('tap 章节按钮后左栏可见', !!(s1.railSecGeo && s1.railSecGeo.inView) && s1.navCls.includes('mobile-open'), JSON.stringify({ tap: t, nav: s1.navGeo, rail: s1.railSecGeo, cls: s1.navCls }));
  }

  // 现在尝试切篇目（B/C/D）
  let s2 = await S(page);
  if (s2.railSecGeo && s2.railSecGeo.inView) {
    rec2('篇目下拉列出全部阅读篇目', s2.railSecOpts === 'A,B,C,D', s2.railSecOpts);
    const before = s2.sec;
    await page.selectOption('#railSection', 'C').catch(() => { });
    await page.waitForTimeout(800);
    let s3 = await S(page);
    rec2('★切到阅读 C 篇', s3.sec === 'section-C', JSON.stringify({ from: before, to: s3.sec }));
  } else {
    rec2('★切到阅读 C 篇', false, '左栏不可达，无法切换篇目');
  }

  // 切板块：七选五 / 完形 / 语法
  await goto();
  if (!(await S(page)).railSecGeo?.inView) { await tapSel(page, '#chapterMenu'); }
  const groups = await page.evaluate(() => [...document.querySelectorAll('.rail-group')].map(g => g.dataset.fusionKind));
  rec2('板块按钮清单', groups.length >= 4, JSON.stringify(groups));
  for (const k of ['seven', 'cloze', 'grammar']) {
    await goto();
    if (!(await S(page)).railSecGeo?.inView) { await tapSel(page, '#chapterMenu'); }
    // 先把该板块按钮滚进可视区
    const t = await tapSel(page, '.rail-group[data-fusion-kind="' + k + '"]');
    let s = await S(page);
    rec2('★切板块到 ' + k, s.sec && s.sec.indexOf('section-' + ({ seven: 'S', cloze: 'E', grammar: 'G' }[k])) >= 0, JSON.stringify({ tap: t, sec: s.sec, nav: s.navGeo }));
  }

  // 长按/多次尝试：确认不是“第一次点没反应”
  await goto();
  let attempts = [];
  for (let i = 0; i < 3; i++) {
    const s = await S(page);
    if (s.railSecGeo && s.railSecGeo.inView) break;
    const t = await tapSel(page, '#chapterMenu');
    const s2b = await S(page);
    attempts.push({ i, tap: t, railW: s2b.railSecGeo ? s2b.railSecGeo.w : null });
  }
  rec2('连点章节按钮可达左栏（记录尝试次数）', null, JSON.stringify(attempts));

  rec2('控制台错误', errors.length === 0, JSON.stringify(errors.slice(0, 3)));
  await page.close();
}

(async () => {
  const browser = await chromium.launch({ headless: true, ...(process.env.PW_CHANNEL ? { channel: process.env.PW_CHANNEL } : {}) });
  fs.mkdirSync(OUTDIR, { recursive: true });
  // 三星 SM-P200：1920x1200 / DPR 2.4 → CSS 800x500（横屏）、500x800（竖屏）
  await run(browser, 'P200横屏', 800, 500, { dpr: 2.4 });
  await run(browser, 'P200竖屏', 500, 800, { dpr: 2.4 });
  await run(browser, '临界801', 801, 500, { dpr: 2.4 });
  await browser.close();
  const fails = R.filter(r => r.result === 'FAIL');
  fs.writeFileSync(path.join(OUTDIR, 'probe_samsung.json'), JSON.stringify({ total: R.length, fail: fails.length, all: R }, null, 1), 'utf8');
  R.forEach(r => console.log(r.result, '|', r.check, '|', r.detail));
  console.log('TOTAL', R.length, 'FAIL', fails.length);
})();
