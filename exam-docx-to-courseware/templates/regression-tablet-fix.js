// 平板适配补丁验收回归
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
  const qn = v && v.querySelector('.question-numbers');
  const btns = qn ? [...qn.querySelectorAll('button')] : [];
  return {
    sec: v ? v.id : null, cur: c ? c.id.replace(/^q-/, '') : null,
    qnDisplay: qn ? getComputedStyle(qn).display : null,
    qnCount: btns.length,
    qnFirstGeo: btns[0] ? (() => { const r = btns[0].getBoundingClientRect(); return { w: Math.round(r.width), h: Math.round(r.height) }; })() : null,
    qnVisible: btns.filter(b => b.getBoundingClientRect().width > 0).length,
    navOpen: document.querySelector('#nav').classList.contains('mobile-open'),
    backdropHidden: document.querySelector('#navBackdrop') ? document.querySelector('#navBackdrop').hidden : null,
    fixApplied: !!window.__tabletFixApplied,
    dlg: [...document.querySelectorAll('dialog')].filter(d => d.open).map(d => d.id)
  };
};
const S = p => p.evaluate(ST);

async function tapBox(page, sel, nth = 0) {
  const b = await page.evaluate(([s, n]) => {
    const e = [...document.querySelectorAll(s)][n]; if (!e) return null;
    e.scrollIntoView({ block: 'center', behavior: 'instant' });
    const r = e.getBoundingClientRect();
    const cx = Math.min(Math.max(r.x + r.width / 2, 2), innerWidth - 2), cy = Math.min(Math.max(r.y + r.height / 2, 2), innerHeight - 2);
    const t = document.elementFromPoint(cx, cy);
    return { cx, cy, w: r.width, h: r.height, hit: (t === e || e.contains(t)) ? 'ok' : 'covered-by:' + t.tagName + '.' + String(t.className).slice(0, 40) };
  }, [sel, nth]);
  if (!b) return { ok: false };
  await page.waitForTimeout(200);
  try { await page.touchscreen.tap(b.cx, b.cy); }
  catch (e) { await page.mouse.click(b.cx, b.cy); }
  await page.waitForTimeout(700);
  return { ok: true, ...b };
}

async function run(browser, label, w, h) {
  const page = await browser.newPage({ viewport: { width: w, height: h }, hasTouch: w < 1200, isMobile: w < 1200 });
  page.setDefaultTimeout(9000);
  const errors = [];
  page.on('console', m => { if (m.type() === 'error') errors.push(m.text().slice(0, 150)); });
  page.on('pageerror', e => errors.push('PAGEERROR ' + String(e).slice(0, 150)));
  const url = 'file:///' + HTML.replace(/\\/g, '/');
  const rec2 = (n, ok, d) => rec('[' + label + ' ' + w + 'px] ' + n, ok, d);
  const goto = async () => { await page.goto(url, { waitUntil: 'load' }); await page.waitForTimeout(2400); };

  await goto();
  let s = await S(page);
  rec2('补丁已生效', s.fixApplied === true, JSON.stringify({ fix: s.fixApplied }));
  rec2('★题号按钮行已恢复显示', s.qnDisplay !== 'none' && s.qnVisible === s.qnCount && s.qnCount > 0, JSON.stringify({ display: s.qnDisplay, count: s.qnCount, visible: s.qnVisible }));
  rec2('★题号按钮触控尺寸达标（>=40px）', s.qnFirstGeo && s.qnFirstGeo.w >= 40 && s.qnFirstGeo.h >= 40, JSON.stringify(s.qnFirstGeo));

  // 触屏点击题号按钮切题
  const t1 = await tapBox(page, '#section-A .question-numbers button', 1);
  let s2 = await S(page);
  rec2('★触屏 tap 题号按钮切题（A 篇第 2 题）', t1.ok && s2.cur === '22' && t1.hit === 'ok', JSON.stringify({ tap: t1, cur: s2.cur }));
  const t2 = await tapBox(page, '#section-A .question-numbers button', 2);
  let s3 = await S(page);
  rec2('★再 tap 第 3 题', t2.ok && s3.cur === '23', JSON.stringify({ cur: s3.cur }));

  // 节内下拉仍可用
  await page.selectOption('#section-A .fusion-question-select select', '21').catch(() => { });
  await page.waitForTimeout(600);
  let s4 = await S(page);
  rec2('（原功能保留）节内题目下拉仍可用', s4.cur === '21', JSON.stringify({ cur: s4.cur }));

  // 上一题/下一题
  await page.evaluate(() => document.querySelector('#section-A [data-action=nextQ]').click());
  await page.waitForTimeout(600);
  rec2('（原功能保留）下一题按钮', (await S(page)).cur === '22', '');

  // 板块切换后题号按钮数量
  const boardExpect = { seven: 5, cloze: 15, grammar: 10, reading: 3 };
  for (const k of ['seven', 'cloze', 'grammar', 'reading']) {
    await page.evaluate(kk => { document.querySelector('.rail-group[data-fusion-kind="' + kk + '"]').click(); }, k);
    await page.waitForTimeout(700);
    const st = await S(page);
    rec2('（原功能保留）切板块 ' + k + ' 后题号按钮数=' + boardExpect[k], st.qnCount === (k === 'reading' ? 3 : boardExpect[k]) && st.qnVisible === st.qnCount, JSON.stringify({ sec: st.sec, count: st.qnCount, vis: st.qnVisible, cur: st.cur }));
  }

  // 速对答案
  await goto();
  await page.evaluate(() => { const b = [...document.querySelectorAll('button')].find(x => /速对答案/.test(x.textContent)); if (b) b.click(); });
  await page.waitForTimeout(800);
  rec2('（原功能保留）速对答案弹窗', (await S(page)).dlg.includes('quickAnswersDialog'), '');
  await page.evaluate(() => { [...document.querySelectorAll('dialog')].filter(d => d.open).forEach(d => d.close()); });

  // ---- 补丁 B：窄屏抽屉保持 ----
  if (w <= 800) {
    await goto();
    const tOpen = await tapBox(page, '#chapterMenu');
    let d1 = await S(page);
    rec2('tap 目录按钮打开抽屉', d1.navOpen === true, JSON.stringify({ tap: tOpen, navOpen: d1.navOpen }));

    await page.selectOption('#railSection', 'D').catch(() => { });
    await page.waitForTimeout(800);
    let d2 = await S(page);
    rec2('★切篇目后抽屉保持打开（补丁 B）', d2.sec === 'section-D' && d2.navOpen === true && d2.backdropHidden === false, JSON.stringify({ sec: d2.sec, navOpen: d2.navOpen, backdrop: d2.backdropHidden }));

    // 连续再切一次，抽屉仍开
    await page.selectOption('#railSection', 'B').catch(() => { });
    await page.waitForTimeout(800);
    let d3 = await S(page);
    rec2('★连续第二次切篇目：抽屉仍开', d3.sec === 'section-B' && d3.navOpen === true, JSON.stringify({ sec: d3.sec, navOpen: d3.navOpen }));

    // 抽屉内切板块后仍开
    const tG = await tapBox(page, '.rail-group[data-fusion-kind="cloze"]');
    let d4 = await S(page);
    rec2('★抽屉内 tap 切板块后抽屉仍开', d4.sec && d4.sec.includes('section-E') && d4.navOpen === true, JSON.stringify({ sec: d4.sec, navOpen: d4.navOpen, tap: tG }));

    // resize 不关抽屉
    await page.setViewportSize({ width: w, height: h + 40 });   // 真实 resize
    await page.waitForTimeout(700);
    let d5 = await S(page);
    rec2('★resize 后抽屉仍开（补丁 C）', d5.navOpen === true, JSON.stringify({ navOpen: d5.navOpen }));
    await page.evaluate(() => window.dispatchEvent(new Event('resize')));
    await page.waitForTimeout(600);
    let d6 = await S(page);
    rec2('★再派发 resize 事件后抽屉仍开', d6.navOpen === true, JSON.stringify({ navOpen: d6.navOpen }));

    // 用户主动关闭仍然有效
    await page.evaluate(() => { const b = document.querySelector('#nav [data-fusion=close-nav]'); if (b) b.click(); });
    await page.waitForTimeout(500);
    rec2('用户主动点「关闭」仍能收起抽屉', (await S(page)).navOpen === false, '');
  }

  rec2('控制台错误', errors.length === 0, JSON.stringify(errors.slice(0, 3)));
  await page.close();
}

(async () => {
  const browser = await chromium.launch({ headless: true, ...(process.env.PW_CHANNEL ? { channel: process.env.PW_CHANNEL } : {}) });
  await run(browser, 'iPad竖屏', 768, 1024);
  await run(browser, 'iPad10', 810, 1080);
  await run(browser, 'iPadAir', 820, 1180);
  await run(browser, '桌面', 1600, 900);
  await browser.close();
  const fails = R.filter(r => r.result === 'FAIL');
  fs.writeFileSync(path.join(OUTDIR, 'verify_tablet_fix.json'), JSON.stringify({ total: R.length, fail: fails.length, fails, all: R }, null, 1), 'utf8');
  R.forEach(r => console.log(r.result, '|', r.check, '|', r.detail));
  console.log('TOTAL', R.length, 'FAIL', fails.length);
})();
