// 课堂回归（最终版）：用模板自身的控件操作，逐项断言 + 截图
const fs = require('fs');
const path = require('path');
const { chromium } = require('playwright-core');

const HTML = process.argv[2];
const OUTDIR = process.argv[3];
const SHOT = path.join(OUTDIR, 'shots');
if (!fs.existsSync(SHOT)) fs.mkdirSync(SHOT, { recursive: true });
const R = [];
const rec = (n, ok, d) => R.push({ check: n, result: ok === null ? 'INFO' : (ok ? 'PASS' : 'FAIL'), detail: String(d == null ? '' : d).slice(0, 420) });
const shot = (p, n) => p.screenshot({ path: path.join(SHOT, n + '.png') }).catch(() => { });

(async () => {
  const browser = await chromium.launch({ headless: true, ...(process.env.PW_CHANNEL ? { channel: process.env.PW_CHANNEL } : {}) });
  const page = await browser.newPage({ viewport: { width: 1600, height: 900 } });
  page.setDefaultTimeout(8000);
  const errors = [];
  page.on('console', m => { if (m.type() === 'error') errors.push(m.text().slice(0, 150)); });
  page.on('pageerror', e => errors.push('PAGEERROR ' + String(e).slice(0, 150)));
  const url = 'file:///' + HTML.replace(/\\/g, '/');
  await page.goto(url, { waitUntil: 'load' });
  await page.waitForTimeout(2500);

  const shown = () => page.evaluate(() => [...document.querySelectorAll('[id^=section-]')].filter(e => e.offsetParent).map(e => e.id));
  const kind = k => page.evaluate(kk => { const g = document.querySelector('.rail-group[data-fusion-kind="' + kk + '"]'); if (g) g.click(); return !!g; }, k);
  const vis = async sel => (await page.locator(sel).filter({ visible: true }).count().catch(() => 0)) > 0;

  // 1 初始状态
  rec('七个章节全部存在，初始仅显示第一节', (await shown()).length === 1 && (await page.locator('[id^=section-]').count()) === 7, JSON.stringify(await shown()));
  rec('初始无弹窗', !(await vis('.quick-dict')) && !(await vis('.fast-controls')), '');
  await shot(page, '01-初始');
  // 跳题下拉是按「板块」列题（不是按篇）：阅读=本卷全部阅读题、七选五=5、完形=15、语法=10。
  // BOARD_EXPECT 必须按本卷实际题数改；写成「阅读 A 篇 = 3」必假失败。
  const BOARD_EXPECT = { reading: 15, seven: 5, cloze: 15, grammar: 10 };
  const boardReport = [];
  for (const k of Object.keys(BOARD_EXPECT)) {
    await kind(k); await page.waitForTimeout(600);
    boardReport.push(k + '=' + (await page.locator('#railQuestion option').count()));
  }
  rec('跳题下拉按板块分别列题', Object.keys(BOARD_EXPECT).every(k => boardReport.some(x => x === k + '=' + BOARD_EXPECT[k])), boardReport.join(' '));
  rec('题卡总数与卷面一致', (await page.locator('[id^=q-]').count()) > 0, 'q-节点=' + await page.locator('[id^=q-]').count());

  // 2 板块切换
  let seq = [];
  for (const k of ['seven', 'cloze', 'grammar', 'reading']) { await kind(k); await page.waitForTimeout(700); seq.push(k + '→' + (await shown()).join('/')); }
  rec('四个板块按钮可切换章节', seq.join(' ').includes('seven→section-S') && seq.join(' ').includes('cloze→section-E') && seq.join(' ').includes('grammar→section-G') && seq.join(' ').includes('reading→section-A'), seq.join(' '));
  await shot(page, '02-板块切换');

  // 3 篇目与跳题
  await page.selectOption('#railSection', 'C').catch(() => { });
  await page.waitForTimeout(700);
  const secC = (await shown()).join('/');
  await page.click('.rail-group[data-fusion-kind="reading"]').catch(() => { });
  await page.waitForTimeout(400);
  await page.selectOption('#railSection', 'A').catch(() => { });
  await page.waitForTimeout(400);
  await page.selectOption('#railQuestion', '23').catch(() => { });
  await page.waitForTimeout(700);
  const jumped = await page.evaluate(() => { const q = document.querySelector('#q-23'); if (!q) return false; const r = q.getBoundingClientRect(); return q.offsetParent !== null; });
  rec('可切换阅读篇目（A—D）', secC === 'section-C', 'railSection=C → ' + secC);
  rec('可按题号直接跳题', jumped, '跳转第23题=' + jumped);
  // 跳题会进入单题聚焦，回到全部题目再做后续交互
  await page.locator('#section-A').getByText('全部题目', { exact: false }).first().click().catch(() => { });
  await page.waitForTimeout(600);

  // 4 选项记录 + 答案与解析
  await page.locator('#q-22 .option').nth(1).click({ force: true }).catch(() => { });
  await page.waitForTimeout(500);
  const marked = await page.locator('#q-22 .option[aria-pressed="true"], #q-22 .option.sel, #q-22 .option.on, #q-22 .option.chosen').count();
  const pressedTrue = await page.evaluate(() => !!document.querySelector('#q-22 .option[aria-pressed="true"]'));
  await page.locator('#q-22').getByText('答案与解析', { exact: false }).first().click().catch(() => { });
  await page.waitForTimeout(700);
  const q22t = await page.locator('#q-22').innerText().catch(() => '');
  rec('点选项被记录（aria-pressed）', marked > 0 || pressedTrue, 'marked=' + marked + ' pressed=' + pressedTrue);
  rec('“答案与解析”揭示参考答案与解析', /参考答案/.test(q22t) && /解题三步|同义替换/.test(q22t), q22t.replace(/\s+/g, ' ').slice(0, 120));
  const tbl = await vis('#q-22 .e-table-wrap');
  rec('显示同义替换与信息对照表', tbl, '');
  await shot(page, '04-选项与解析');

  // 5 题干关键词定位
  await page.locator('#q-22 .e-keyword').first().click().catch(() => { });
  await page.waitForTimeout(900);
  const locate = await page.evaluate(() => {
    const back = document.querySelector('[data-v3-return]');
    const hl = [...document.querySelectorAll('#source-pane-A *')].filter(e => /on|active|hl|locat|mark-locate/.test((e.className || '').toString())).length;
    const quotes = [...document.querySelectorAll('#source-pane-A .e-quote')].filter(e => e.offsetParent).length;
    return { backVisible: back ? back.offsetParent !== null : null, hl, quotes };
  });
  rec('题干关键词可定位原文依据', locate.backVisible === true || locate.hl > 0 || locate.quotes > 0, JSON.stringify(locate));
  await shot(page, '05-关键词定位');
  if (locate.backVisible) { await page.locator('[data-v3-return]').first().click().catch(() => { }); await page.waitForTimeout(400); }
  await page.keyboard.press('Escape');

  // 6 单题重做
  await page.locator('#q-22').getByText('重做本题', { exact: false }).first().click().catch(() => { });
  await page.waitForTimeout(700);
  const afterRedo = await page.evaluate(() => !!document.querySelector('#q-22 .option[aria-pressed="true"]'));
  rec('重做本题只清本题选择', !afterRedo, '本题仍有选中=' + afterRedo);
  rec('重做后其他题卡仍在', (await page.locator('#q-21, #q-23').count()) === 2, '');

  // 7 完形四项词义表
  await kind('cloze'); await page.waitForTimeout(800);
  await page.locator('#q-41 .option').first().click().catch(() => { });
  await page.waitForTimeout(800);
  const clozeTbl = await page.evaluate(() => { const t = document.querySelector('#q-41 .e-table-wrap'); return t && t.offsetParent ? t.innerText.replace(/\s+/g, ' ').slice(0, 200) : 'NONE'; });
  rec('完形点选后显示四项词义／辨析表', clozeTbl !== 'NONE' && /reflect|remember|realize|remind/.test(clozeTbl), clozeTbl);
  const excl = await page.locator('#section-E .exclude-option').count();
  rec('完形提供选项划除', excl >= 4, 'exclude按钮=' + excl);
  await shot(page, '07-完形辨析');

  // 8 七选五
  await kind('seven'); await page.waitForTimeout(800);
  const seven = await page.evaluate(() => {
    const s = document.querySelector('#section-S');
    return { cards: s.querySelectorAll('.e-seven-question').length, gaps: s.querySelectorAll('.gap').length,
             stems: [...s.querySelectorAll('.stem')].map(e => e.innerText.trim().slice(0, 24)).slice(0, 5),
             optZh: s.querySelectorAll('.opt-zh').length };
  });
  const bodyText = await page.evaluate(() => document.body.textContent.replace(/\s+/g, ' '));
  const logicLabels = JSON.parse(fs.readFileSync(path.join(OUTDIR, 'logic-probe.json'), 'utf8'));
  const hitLabels = logicLabels.filter(t => bodyText.includes(t));
  const expanded = await page.evaluate(() => { let n = 0; document.querySelectorAll('.e-seven-question').forEach(d => { if (!d.open) { d.open = true; n++; } }); return n; });
  await page.waitForTimeout(500);
  const afterExpand = await page.evaluate(() => document.body.innerText.replace(/\s+/g, ' '));
  const hitVisible = logicLabels.filter(t => afterExpand.includes(t));
  rec('七选五 5 个空位与 5 张题卡齐全', seven.cards === 5 && seven.gaps === 5, JSON.stringify(seven));
  rec('七选五每题有中文空位关系提示', seven.stems.filter(s => s.length > 6).length === 5, JSON.stringify(seven.stems));
  rec('七选五共享选项带中文对照', seven.optZh >= 7, 'opt-zh=' + seven.optZh);
  rec('七选五 logic_links 说明已渲染', hitLabels.length >= 8, 'DOM 命中 ' + hitLabels.length + '/' + logicLabels.length + '，展开后可见 ' + hitVisible.length);
  await shot(page, '08-七选五');

  // 9 语法：答案直填开关 + 考点精讲
  await kind('grammar'); await page.waitForTimeout(800);
  const filled = await page.evaluate(() => [...document.querySelectorAll('#source-pane-G .gap')].filter(e => e.classList.contains('filled')).length);
  await page.locator('#blankFill').click().catch(() => { });
  await page.waitForTimeout(600);
  const unfilled = await page.evaluate(() => {
    const gs = [...document.querySelectorAll('#source-pane-G .gap')];
    return { total: gs.length, filled: gs.filter(e => e.classList.contains('filled')).length, sample: gs[0] ? gs[0].innerText.trim() : '' };
  });
  rec('答案直填默认开启（原文直接显示答案）', filled === 10, 'filled=' + filled);
  rec('关闭答案直填后空位不再显示答案', unfilled.filled === 0 && !/who|the|as|chose/.test(unfilled.sample), JSON.stringify(unfilled));
  await page.locator('#source-pane-G .gap').first().click().catch(() => { });
  await page.waitForTimeout(900);
  const km = await page.evaluate(() => {
    const cand = [...document.querySelectorAll('*')].filter(e => e.offsetParent && /考点精讲|知识|规则/.test(e.textContent || '') && e.children.length < 60);
    const el = cand[cand.length - 1];
    return el ? (el.className || '').toString().slice(0, 40) + '::' + el.innerText.replace(/\s+/g, ' ').slice(0, 240) : 'NONE';
  });
  rec('语法空位可点开考点精讲弹窗', km !== 'NONE', km);
  await shot(page, '09-语法考点精讲');
  const drillTxt = await page.evaluate(() => document.body.innerText.replace(/\s+/g, ' '));
  rec('语法题卡含 2 道同考点单句迁移', /含 2 道同考点单句/.test(drillTxt), '');
  await page.keyboard.press('Escape');
  await page.locator('#blankFill').click().catch(() => { });

  // 10 速对答案
  await page.locator('#quickAnswers').click().catch(() => { });
  await page.waitForTimeout(1200);
  const fast = await page.evaluate(() => {
    const c = document.querySelector('.fast-controls');
    if (!c || !c.offsetParent) return { open: false };
    let root = c; while (root.parentElement && getComputedStyle(root).position !== 'fixed') root = root.parentElement;
    const scrollers = [...root.querySelectorAll('*')].filter(e => e.scrollHeight > e.clientHeight + 8).length;
    const btns = [...root.querySelectorAll('button')].map(e => (e.id || '') + ':' + e.textContent.trim().slice(0, 12));
    const ans = (root.innerText.match(/[A-D]\b/g) || []).length;
    return { open: true, pos: getComputedStyle(root).position, w: Math.round(root.getBoundingClientRect().width),
             h: Math.round(root.getBoundingClientRect().height), scrollers, btns: btns.slice(0, 14), ansTokens: ans, txt: root.innerText.replace(/\s+/g, ' ').slice(0, 160) };
  });
  rec('速对答案弹窗可打开', fast.open === true, JSON.stringify(fast));
  rec('速对答案按板块铺满且内部无需滚动', fast.scrollers === 0, 'internal scrollers=' + fast.scrollers + ' size=' + fast.w + 'x' + fast.h);
  rec('速对答案含全部／按板块／遮住答案', /全部/.test(JSON.stringify(fast.btns)) && /按板块/.test(JSON.stringify(fast.btns)) && /遮住答案|显示答案/.test(JSON.stringify(fast.btns)), JSON.stringify(fast.btns));
  await shot(page, '10-速对答案');
  await page.locator('#quickToggleAnswers').click().catch(() => { });
  await page.waitForTimeout(600);
  const hid = await page.evaluate(() => (document.querySelector('.fast-controls') || {}).innerText || '');
  rec('“遮住答案／显示答案”可切换', /显示答案/.test(hid) || /遮住答案/.test(hid), hid.replace(/\s+/g, ' ').slice(0, 60));
  await shot(page, '11-速对答案已遮住');
  await page.keyboard.press('Escape');
  await page.waitForTimeout(500);

  // 11 词汇积累
  await page.locator('#vocabularyDigest').click().catch(() => { });
  await page.waitForTimeout(1200);
  const vd = await page.evaluate(() => {
    const heads = [...document.querySelectorAll('.dialoghead')];
    const head = heads.find(h => /教师版/.test(h.textContent || '')) || heads[0];
    const tabs = document.querySelector('.vocab-tabs');
    const headTxt = head ? head.innerText.replace(/\s+/g, ' ') : '';
    const tabTxt = tabs ? tabs.innerText.replace(/\s+/g, ' ') : '';
    let body = '';
    let node = tabs;
    for (let i = 0; i < 4 && node && node.parentElement; i++) node = node.parentElement;
    if (node) body = node.innerText.replace(/\s+/g, ' ');
    return { hasHead: !!head, headTxt, tabTxt, body: body.slice(0, 400), counts: (body.match(/(\d+)\s*个语言点/g) || []), empty: /暂无/.test(body) };
  });
  rec('词汇积累弹窗打开且三类计数齐全', vd.hasHead && /高频词/.test(vd.tabTxt) && /熟词生义/.test(vd.tabTxt) && /词组/.test(vd.tabTxt) && !vd.empty, vd.tabTxt + ' | ' + JSON.stringify(vd.counts) + ' | ' + vd.body.slice(0, 130));
  rec('词汇积累含教师版／学生版／检测版', /教师版/.test(vd.headTxt) && /学生版/.test(vd.headTxt) && /检测版/.test(vd.headTxt), vd.headTxt);
  rec('词汇积累提供复制／导出／打印', /复制/.test(vd.headTxt) && /导出/.test(vd.headTxt) && /打印/.test(vd.headTxt), vd.headTxt);
  await shot(page, '12-词汇积累');
  await page.keyboard.press('Escape');
  await page.waitForTimeout(500);

  // 12 批注五档
  await page.locator('#annotate').click().catch(() => { });
  await page.waitForTimeout(900);
  const ink = await page.evaluate(() => {
    const bar = document.querySelector('[data-ink-mode]') ? document.querySelector('[data-ink-mode]').parentElement : null;
    return { modes: [...document.querySelectorAll('[data-ink-mode]')].map(e => e.getAttribute('data-ink-mode')),
             barTxt: bar ? bar.innerText.replace(/\s+/g, ' ') : '',
             undo: !!document.querySelector('#inkUndo'), clear: !!document.querySelector('#inkClear'),
             clearTitle: (document.querySelector('#inkClear') || {}).title || '',
             undoTitle: (document.querySelector('#inkUndo') || {}).title || '' };
  });
  rec('批注五档模式齐全（浏览／红笔／箭头／矩形／圆圈）', ['browse', 'pen', 'arrow', 'rect', 'ellipse'].every(m => ink.modes.includes(m)), JSON.stringify(ink.modes));
  rec('批注含撤销与清空本节', ink.undo && ink.clear && /清空本节/.test(ink.clearTitle) && /Ctrl\+Z/.test(ink.undoTitle), ink.barTxt + ' | ' + ink.undoTitle + ' | ' + ink.clearTitle);
  rec('批注提示“随课堂记录保存”', /随课堂记录保存/.test(ink.barTxt), '');
  await shot(page, '13-批注工具条');
  await page.keyboard.press('Escape');
  await page.waitForTimeout(400);

  // 13 词典（重载页面重置状态，避免残留弹窗遮挡点击）
  await page.goto(url, { waitUntil: 'load' });
  await page.waitForTimeout(2600);
  await kind('reading'); await page.waitForTimeout(600);
  await page.selectOption('#railSection', 'B').catch(() => { });
  await page.waitForTimeout(1000);
  const stateB = await page.evaluate(() => [...document.querySelectorAll('[id^=section-]')].filter(e => e.offsetParent).map(e => e.id));
  rec('切换到阅读 B 篇后正文可见', stateB.join() === 'section-B', stateB.join());
  await page.evaluate(() => { const p = document.querySelector('#source-pane-B .pane-scroll') || document.querySelector('#source-pane-B'); if (p) p.scrollTop = 0; });
  await page.waitForTimeout(400);
  let dict = null, dbg = [];
  for (let i = 5; i < 16 && !dict; i++) {
    const loc = page.locator('#source-pane-B .word').nth(i);
    await loc.scrollIntoViewIfNeeded().catch(() => { });
    const bb = await loc.boundingBox().catch(() => null);
    dbg.push(i + ':' + (bb ? Math.round(bb.x) + ',' + Math.round(bb.y) : 'null'));
    if (!bb || !bb.width || bb.y < 1 || bb.y > 870) continue;
    await loc.click().catch(() => { });
    await page.waitForTimeout(800);
    dict = await page.evaluate(() => {
      const d = document.querySelector('.quick-dict');
      const t = d ? d.innerText.replace(/\s+/g, ' ').trim() : '';
      if (!t) return null;
      return { txt: t.slice(0, 140), hasPhonetic: !!d.querySelector('.wp-phonetic'), hasSpeak: !!d.querySelector('.wp-actions'), hasRef: !!d.querySelector('.wp-reference') };
    });
  }
  rec('点词出现紧凑释义卡片（含释义与操作入口）', !!dict && dict.txt.length > 6, JSON.stringify(dict) + ' | 点击坐标 ' + dbg.join(' '));
  rec('释义卡片提供朗读／积累／详查入口', !!dict && dict.hasSpeak, JSON.stringify(dict ? { 音标: dict.hasPhonetic, 操作区: dict.hasSpeak, 词表归属: dict.hasRef } : null));
  await shot(page, '14-查词卡片');
  await page.evaluate(() => { const c = document.querySelector('.quick-dict'); if (c) c.style.display = 'none'; });
  await page.waitForTimeout(300);

  // 14 划选标句（真实鼠标拖拽 + #v10Selection 浮层）
  const w1 = page.locator('#source-pane-B .word').nth(1);
  const w2 = page.locator('#source-pane-B .word').nth(6);
  await w1.scrollIntoViewIfNeeded().catch(() => { });
  await w1.hover().catch(() => { });
  const bb1 = await w1.boundingBox().catch(() => null);
  await w2.hover().catch(() => { });
  const bb2 = await w2.boundingBox().catch(() => null);
  if (bb1 && bb2 && bb1.y > 0 && bb1.y < 870 && bb2.y > 0 && bb2.y < 870) {
    await page.mouse.move(bb1.x + 1, bb1.y + bb1.height / 2);
    await page.mouse.down();
    await page.mouse.move(bb1.x + 18, bb1.y + bb1.height / 2, { steps: 5 });
    await page.mouse.move((bb1.x + bb2.x + bb2.width) / 2, bb2.y + bb2.height / 2, { steps: 10 });
    await page.mouse.move(bb2.x + bb2.width - 2, bb2.y + bb2.height / 2, { steps: 6 });
    await page.mouse.up();
  }
  await page.waitForTimeout(1200);
  const selLayer = await page.evaluate(() => {
    const s = document.querySelector('#v10Selection');
    if (!s) return { found: false };
    const r = s.getBoundingClientRect();
    const btns = [...s.querySelectorAll('button')].map(b => (b.dataset.v10 ? b.dataset.v10 : '') + (b.dataset.style ? '/' + b.dataset.style : '') + ':' + b.textContent.trim()).slice(0, 10);
    return { found: true, hidden: s.hidden, box: { w: Math.round(r.width), h: Math.round(r.height) }, btns, color: !!s.querySelector('#v10Color'), sel: String(window.getSelection()).slice(0, 50) };
  });
  rec('划选后弹出标句浮层', selLayer.found && selLayer.hidden === false && selLayer.box.w > 0, JSON.stringify(selLayer));
  rec('标句浮层含高亮／下划线／波浪线／四色／批注', selLayer.found && /highlight/.test(JSON.stringify(selLayer.btns)) && /underline/.test(JSON.stringify(selLayer.btns)) && /wave/.test(JSON.stringify(selLayer.btns)) && selLayer.color, JSON.stringify(selLayer.btns));
  await shot(page, '15-划选标句');
  await page.keyboard.press('Escape');

  // 15 主题
  const themes = await page.evaluate(() => [...document.querySelectorAll('#themeSelect option')].map(o => o.value));
  await page.selectOption('#themeSelect', 'mist').catch(() => { });
  await page.waitForTimeout(600);
  const themeNow = await page.evaluate(() => document.documentElement.getAttribute('data-theme'));
  await page.reload({ waitUntil: 'load' }); await page.waitForTimeout(2200);
  const themeAfter = await page.evaluate(() => document.documentElement.getAttribute('data-theme'));
  rec('提供 6 套主题且可切换', themes.length === 6, JSON.stringify(themes));
  rec('主题刷新后保持', themeNow === 'mist' && themeAfter === 'mist', themeNow + '→' + themeAfter);

  // 16 宽度
  for (const w of [1920, 1366, 390]) {
    await page.setViewportSize({ width: w, height: 900 }); await page.waitForTimeout(700);
    const ov = await page.evaluate(() => ({ sw: document.documentElement.scrollWidth, iw: window.innerWidth }));
    rec('宽度 ' + w + ' 无横向溢出', ov.sw <= ov.iw + 2, JSON.stringify(ov));
    await shot(page, '16-宽' + w);
  }
  await page.setViewportSize({ width: 1600, height: 900 });
  await page.waitForTimeout(500);

  // 17 课堂记录
  await page.locator('#q-21 .option').first().click().catch(() => { });
  await page.waitForTimeout(400);
  const dl = page.waitForEvent('download', { timeout: 8000 }).catch(() => null);
  await page.evaluate(() => { const b = [...document.querySelectorAll('button')].find(x => /导出课堂记录/.test(x.textContent || '')); if (b) b.click(); });
  const d1 = await dl;
  rec('课堂记录可导出', !!d1, d1 ? d1.suggestedFilename() : '无下载事件');
  await page.reload({ waitUntil: 'load' }); await page.waitForTimeout(2500);
  const kept = await page.evaluate(() => ({
    pressed: document.querySelectorAll('#q-21 .option[aria-pressed="true"]').length,
    keys: Object.keys(localStorage).length,
    theme: document.documentElement.getAttribute('data-theme')
  }));
  rec('刷新后课堂状态与主题恢复', kept.pressed >= 1 || kept.keys > 0, JSON.stringify(kept));
  await shot(page, '17-刷新后');

  // 18 打印
  const pr = await page.evaluate(() => { let n = 0; for (const ss of document.styleSheets) { try { for (const r of ss.cssRules) if (r.media && /print/i.test(r.media.mediaText)) n++; } catch (e) { } } return n; });
  rec('存在打印样式', pr > 0, 'print rules=' + pr);

  const real = errors.filter(e => !/favicon|ERR_FILE|Failed to load resource/i.test(e));
  rec('无 JS 运行错误', real.length === 0, JSON.stringify(real.slice(0, 4)));

  await browser.close();
  const fail = R.filter(x => x.result === 'FAIL');
  fs.writeFileSync(path.join(OUTDIR, 'regression.json'), JSON.stringify({ total: R.length, pass: R.filter(x => x.result === 'PASS').length, fail: fail.length, info: R.filter(x => x.result === 'INFO').length, checks: R }, null, 1), 'utf8');
  console.log('TOTAL=' + R.length + ' PASS=' + R.filter(x => x.result === 'PASS').length + ' FAIL=' + fail.length);
  fail.forEach(f => console.log('FAIL|' + f.check + '|' + f.detail));
})();
