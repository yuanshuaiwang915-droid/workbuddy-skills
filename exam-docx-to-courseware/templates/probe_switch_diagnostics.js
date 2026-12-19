// 平板课堂操作模拟：真实触屏 tap，记录内容是否真的跟着变
const path = require('path');
const { chromium } = require('playwright-core');
const HTML = process.argv[2];
const OUTDIR = process.argv[3];
const fs = require('fs');
const R = [];
const rec = (n, ok, d) => R.push({ check: n, result: ok === null ? 'INFO' : (ok ? 'PASS' : 'FAIL'), detail: String(d == null ? '' : d).slice(0, 560) });

const STATE = () => {
  const vis = () => [...document.querySelectorAll('[id^=section-]')].filter(e => !e.hidden && e.getBoundingClientRect().width > 0);
  const v = vis()[0];
  const cur = v ? v.querySelector('.qcard.current-q') : null;
  const stem = cur ? (cur.querySelector('.qstem,.stem')?.textContent || '').replace(/\s+/g, ' ').trim().slice(0, 40) : '';
  const ansLine = cur ? (cur.querySelector('.answer,.answerline')?.textContent || '').replace(/\s+/g, ' ').trim().slice(0, 40) : '';
  return {
    visSec: vis().map(e => e.id).join(','),
    curQ: cur ? cur.id.replace(/^q-/, '') : null,
    stem, ansLine,
    navOpen: document.querySelector('#nav').classList.contains('mobile-open'),
    railSecW: Math.round(document.querySelector('#railSection').getBoundingClientRect().width),
    fqSelVisible: (() => { const s = v && v.querySelector('.fusion-question-select'); if (!s) return null; const r = s.getBoundingClientRect(); return r.width > 0 && r.height > 0 && r.top < innerHeight && r.bottom > 0; })(),
    qnumVisible: (() => { const s = v && v.querySelector('.question-numbers'); if (!s) return null; const r = s.getBoundingClientRect(); return r.width > 0 && r.height > 0; })(),
    modeVisible: (() => { const v2 = vis()[0]; if (!v2) return null; const boxes = ['deep-structure', 'deep-writing'].map(c => { const e = v2.querySelector('.' + c); return e ? !e.hidden : null; }); return JSON.stringify(boxes); })()
  };
};
const S = page => page.evaluate(STATE);

async function tapSel(page, sel, nth = 0) {
  const info = await page.evaluate(([s, n]) => {
    const els = [...document.querySelectorAll(s)];
    const e = els[n]; if (!e) return { ok: false, why: 'notfound', total: els.length };
    e.scrollIntoView({ block: 'center', behavior: 'instant' });
    return { ok: true, total: els.length };
  }, [sel, nth]);
  if (!info.ok) return info;
  await page.waitForTimeout(250);
  const box = await page.evaluate(([s, n]) => {
    const e = [...document.querySelectorAll(s)][n]; if (!e) return null;
    const r = e.getBoundingClientRect();
    const cx = Math.min(Math.max(r.x + r.width / 2, 2), innerWidth - 2), cy = Math.min(Math.max(r.y + r.height / 2, 2), innerHeight - 2);
    const t = document.elementFromPoint(cx, cy);
    return { cx, cy, w: r.width, h: r.height, hit: (t === e || e.contains(t) || (t && t.closest && t.closest(s) === e)) ? 'ok' : 'covered-by:' + t.tagName + '.' + String(t.className).slice(0, 40) };
  }, [sel, nth]);
  if (!box) return { ok: false, why: 'nobox' };
  await page.touchscreen.tap(box.cx, box.cy);
  await page.waitForTimeout(650);
  return { ok: true, ...box, ...info };
}

async function run(browser, label, w, h) {
  const page = await browser.newPage({ viewport: { width: w, height: h }, hasTouch: true, isMobile: true, deviceScaleFactor: 2 });
  page.setDefaultTimeout(9000);
  const errors = [];
  page.on('console', m => { if (m.type() === 'error') errors.push(m.text().slice(0, 150)); });
  page.on('pageerror', e => errors.push('PAGEERROR ' + String(e).slice(0, 150)));
  const url = 'file:///' + HTML.replace(/\\/g, '/');
  const rec2 = (n, ok, d) => rec('[' + label + ' ' + w + 'px] ' + n, ok, d);
  const shot = n => page.screenshot({ path: path.join(OUTDIR, 'shots_drawer', label + '-' + n + '.png') }).catch(() => { });
  const goto = async () => { await page.goto(url, { waitUntil: 'load' }); await page.waitForTimeout(2400); };

  await goto();
  let s = await S(page);
  rec2('首屏：仅一节可见 + 当前题 21', s.visSec === 'section-A' && s.curQ === '21', JSON.stringify(s));
  rec2('首屏：节内「题目」下拉可见', s.fqSelVisible === true, JSON.stringify({ fq: s.fqSelVisible, qnum: s.qnumVisible }));

  // ---- 1. 节内「题目」下拉切题（不需要抽屉）----
  const selInfo = await page.evaluate(() => { const e = document.querySelector('#section-A .fusion-question-select select'); const r = e.getBoundingClientRect(); return { w: Math.round(r.width), h: Math.round(r.height), y: Math.round(r.y), opts: [...e.options].map(o => o.value) }; });
  rec2('节内题目下拉几何', selInfo.h > 0 && selInfo.y + selInfo.h <= h, JSON.stringify(selInfo));
  await page.selectOption('#section-A .fusion-question-select select', '23').catch(() => { });
  await page.waitForTimeout(700);
  let s1 = await S(page);
  rec2('★节内下拉切到 23：题目与题干跟着变', s1.curQ === '23' && s1.stem.length > 5, JSON.stringify({ curQ: s1.curQ, stem: s1.stem }));
  await shot('01-q23');

  // ---- 2. 题号按钮 tap ----
  await goto();
  const t1 = await tapSel(page, '#section-A .question-numbers button[data-qid="22"]');
  let s2 = await S(page);
  rec2('★tap 题号按钮 22：切题成功', s2.curQ === '22', JSON.stringify({ tap: t1, st: { curQ: s2.curQ, stem: s2.stem } }));

  // ---- 3. 阅读模式页签（题目讲评 / 篇章精读 / 写作迁移）----
  await goto();
  const tabs = await page.evaluate(() => [...document.querySelectorAll('[data-action=readingMode]')].map(e => ({ t: e.textContent.trim(), sid: e.dataset.sid, mode: e.dataset.mode })).slice(0, 6));
  rec2('阅读模式页签存在', tabs.length > 0, JSON.stringify(tabs));
  const before = await S(page);
  const t2 = await tapSel(page, '[data-action=readingMode]', 1);
  let s3 = await S(page);
  rec2('★tap「篇章精读」页签：内容面板切换', s3.modeVisible !== before.modeVisible, JSON.stringify({ before: before.modeVisible, after: s3.modeVisible, tap: t2 }));
  await shot('02-deep');
  const t3 = await tapSel(page, '[data-action=readingMode]', 0);
  let s4 = await S(page);
  rec2('★tap 回「题目讲评」页签', s4.modeVisible !== s3.modeVisible, JSON.stringify({ s3: s3.modeVisible, s4: s4.modeVisible }));
  await shot('03-back');

  // ---- 4. 抽屉内切板块 / 篇目 / 跳题（含关闭行为）----
  await goto();
  const opened = await tapSel(page, '#chapterMenu');
  let d1 = await S(page);
  rec2('tap「章节」按钮：抽屉打开', d1.navOpen === true && d1.railSecW > 0, JSON.stringify({ tap: opened, navOpen: d1.navOpen, railSecW: d1.railSecW }));

  // 抽屉内切篇目（真实 selectOption）
  await page.selectOption('#railSection', 'D').catch(() => { });
  await page.waitForTimeout(800);
  let d2 = await S(page);
  rec2('★抽屉内切篇目 D 篇：内容切换成功', d2.visSec === 'section-D', JSON.stringify({ visSec: d2.visSec, curQ: d2.curQ, stem: d2.stem }));
  rec2('切换后抽屉是否自动关闭（关闭=须重开才能继续切）', d2.navOpen === false, 'navOpen=' + d2.navOpen);
  await shot('04-after-d');

  // 若自动关闭，统计「连续切两篇」需要几次开抽屉
  const reopen = await tapSel(page, '#chapterMenu');
  const d3 = await S(page);
  await page.selectOption('#railSection', 'C').catch(() => { });
  await page.waitForTimeout(800);
  let d4 = await S(page);
  rec2('重开抽屉后再切 C 篇成功', d4.visSec === 'section-C', JSON.stringify({ reopen: reopen, visSec: d4.visSec, navOpen: d4.navOpen }));

  // 抽屉内切板块
  const reopened2 = await tapSel(page, '#chapterMenu');
  const t4 = await tapSel(page, '.rail-group[data-fusion-kind="cloze"]');
  await page.waitForTimeout(400);
  let d5 = await S(page);
  rec2('★抽屉内 tap 切板块（完形）：切到 E 节', d5.visSec && d5.visSec.indexOf('section-E') >= 0, JSON.stringify({ tap: t4, visSec: d5.visSec, curQ: d5.curQ, navOpen: d5.navOpen }));
  await shot('05-cloze');

  // 抽屉内跳题
  const reopened3 = await tapSel(page, '#chapterMenu');
  await page.selectOption('#railQuestion', '45').catch(() => { });
  await page.waitForTimeout(800);
  let d6 = await S(page);
  rec2('★抽屉内跳到第 45 题', d6.curQ === '45', JSON.stringify({ visSec: d6.visSec, curQ: d6.curQ, navOpen: d6.navOpen }));

  // ---- 5. 速对答案入口在平板上是否可达 ----
  await goto();
  const fast = await page.evaluate(() => { const e = [...document.querySelectorAll('button')].find(b => /速对答案/.test(b.textContent)); if (!e) return null; const r = e.getBoundingClientRect(); return { text: e.textContent.trim().slice(0, 10), x: Math.round(r.x), y: Math.round(r.y), w: Math.round(r.width), h: Math.round(r.height), inView: r.width > 0 && r.bottom > 0 && r.top < innerHeight }; });
  rec2('速对答案入口在首屏可达', !!fast && fast.inView, JSON.stringify(fast));

  rec2('控制台错误', errors.length === 0, JSON.stringify(errors.slice(0, 3)));
  await page.close();
}

(async () => {
  const browser = await chromium.launch({ headless: true, ...(process.env.PW_CHANNEL ? { channel: process.env.PW_CHANNEL } : {}) });
  fs.mkdirSync(path.join(OUTDIR, 'shots_drawer'), { recursive: true });
  await run(browser, 'iPad768', 768, 1024);
  await run(browser, 'iPad820', 820, 1180);
  await browser.close();
  fs.writeFileSync(path.join(OUTDIR, 'probe_session.json'), JSON.stringify({ total: R.length, fail: R.filter(r => r.result === 'FAIL').length, all: R }, null, 1), 'utf8');
  R.forEach(r => console.log(r.result, '|', r.check, '|', r.detail));
  console.log('DONE');
})();
