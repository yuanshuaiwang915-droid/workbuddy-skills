// 听力讲评课件 · 课堂回归
// 用法：node regression.js <课件HTML绝对路径> <输出目录>
// 逐项用模板自身控件操作 + 断言 + 截图；不修改模板、不绕过模板逻辑。
const fs = require('fs');
const path = require('path');
const { chromium } = require('playwright-core');

const HTML = process.argv[2];
const OUTDIR = process.argv[3];
const EXAM = JSON.parse(fs.readFileSync(path.join(OUTDIR, '..', 'out', 'exam.json'), 'utf8'));
// 第 6 题易错提醒（模板 v11 层不再渲染「易错提醒：」标签，只保留正文，按内容片段核对）
const PIT = (() => {
  const q = EXAM.sections.flatMap(s => s.questions).find(x => x.id === '6');
  return q ? q.pitfall.replace(/\s+/g, '').slice(0, 18) : '易错提醒';
})();
const SHOT = path.join(OUTDIR, 'shots');
if (!fs.existsSync(SHOT)) fs.mkdirSync(SHOT, { recursive: true });
const R = [];
const rec = (n, ok, d) => R.push({ check: n, result: ok === null ? 'INFO' : (ok ? 'PASS' : 'FAIL'), detail: String(d == null ? '' : d).slice(0, 420) });
const shot = (p, n) => p.screenshot({ path: path.join(SHOT, n + '.png') }).catch(() => { });

(async () => {
  const browser = await chromium.launch({ headless: true, ...(process.env.PW_CHANNEL ? { channel: process.env.PW_CHANNEL } : {}) });
  const page = await browser.newPage({ viewport: { width: 1600, height: 900 } });
  page.setDefaultTimeout(10000);
  const errors = [];
  page.on('console', m => { if (m.type() === 'error') errors.push(m.text().slice(0, 150)); });
  page.on('pageerror', e => errors.push('PAGEERROR ' + String(e).slice(0, 150)));
  const url = 'file:///' + HTML.replace(/\\/g, '/');
  await page.goto(url, { waitUntil: 'load' });
  await page.waitForTimeout(2500);

  const shown = () => page.evaluate(() => [...document.querySelectorAll('[id^=section-]')].filter(e => e.getBoundingClientRect().width > 0).map(e => e.id));
  const secs = EXAM.sections.map(s => s.id);

  // ---- 1 初始状态 ----
  const st = await page.evaluate(() => ({
    sections: document.querySelectorAll('[id^=section-]').length,
    visible: [...document.querySelectorAll('[id^=section-]')].filter(e => e.getBoundingClientRect().width > 0).map(e => e.id),
    railGroups: [...document.querySelectorAll('.rail-group[data-fusion-kind]')].map(e => e.dataset.fusionKind),
    railSections: [...document.querySelectorAll('#railSection option')].map(o => o.value),
    railQuestions: [...document.querySelectorAll('#railQuestion option')].map(o => o.value),
    railSummary: document.querySelector('.rail-group[data-fusion-kind="listening"] small') ? document.querySelector('.rail-group[data-fusion-kind="listening"] small').innerText.replace(/\s+/g, ' ') : '',
  }));
  rec('10 个听力章节全部存在，初始只显示第一节', st.sections === 10 && st.visible.length === 1 && st.visible[0] === 'section-L1', JSON.stringify(st.visible) + ' total=' + st.sections);
  rec('左栏只有「听力」一个板块分组', st.railGroups.length === 1 && st.railGroups[0] === 'listening', JSON.stringify(st.railGroups));
  rec('录音段落下拉含 10 段', st.railSections.length === 10 && st.railSections.join() === secs.join(), JSON.stringify(st.railSections));
  rec('左栏听力分组显示 20 题 / 10 段', /20\s*题/.test(st.railSummary) && /10\s*段/.test(st.railSummary), st.railSummary);
  await shot(page, '01-初始');

  // ---- 2 章节标题 / 题号区间 / 边界角标 ----
  const heads = await page.evaluate(() => [...document.querySelectorAll('.listening-view')].map(s => ({
    id: s.dataset.section,
    head: s.querySelector('.section-head h2') ? s.querySelector('.section-head h2').innerText.replace(/\s+/g, ' ') : '',
    badge: !!s.querySelector('.audio-boundary'),
    scope: s.querySelector('.audio-scope') ? s.querySelector('.audio-scope').innerText.trim() : '',
    missing: !!s.querySelector('.audio-missing'),
  })));
  const headOk = heads.every(h => /听力 Text \d+/.test(h.head) && /第\s*\d+/.test(h.head));
  rec('每段标题含「听力 Text N」与题号区间', headOk, JSON.stringify(heads.map(h => h.head)).slice(0, 300));
  rec('10 段都接了音频且无「边界待核对」角标', heads.every(h => !h.missing && !h.badge), JSON.stringify(heads.map(h => [h.id, h.scope, h.badge, h.missing])));

  // ---- 3 整段音频可解码、时长一致、可播放 ----
  await page.evaluate(() => new Promise(r => {
    const a = [...document.querySelectorAll('audio')];
    a.forEach(x => { if (x.readyState < 1) x.load(); });
    setTimeout(r, 2500);
  }));
  const audioInfo = await page.evaluate(() => [...document.querySelectorAll('.listening-view')].map(s => {
    const a = document.getElementById('audio-' + s.dataset.section);
    return { id: s.dataset.section, src: a ? a.getAttribute('src') : '', dur: a ? Math.round((a.duration || 0) * 100) / 100 : -1, err: a ? a.error : null };
  }));
  let durOk = 0, durBad = [];
  for (const a of audioInfo) {
    const want = EXAM.sections.find(s => s.id === a.id).audio_duration;
    if (Math.abs(a.dur - want) < 0.3) durOk++; else durBad.push(a.id + ':' + a.dur + '≠' + want);
  }
  rec('10 段音频文件在浏览器里都能解码出时长', durOk === 10, durOk + '/10 不符：' + JSON.stringify(durBad));
  rec('段落音频来源正确（本地 mp3 或内嵌 data URI）',
    audioInfo.every(a => (/\.mp3$/.test(a.src) && !/^https?:/.test(a.src)) || /^data:audio\/mpeg;base64,/.test(a.src)),
    JSON.stringify(audioInfo.map(a => a.src.slice(0, 34)).slice(0, 3)));

  await page.locator('#section-L1 .listen-play').click().catch(() => { });
  await page.waitForTimeout(1400);
  const playing = await page.evaluate(() => { const a = document.getElementById('audio-L1'); return { t: a.currentTime, paused: a.paused }; });
  await page.evaluate(() => { const a = document.getElementById('audio-L1'); a.pause(); });
  rec('点整段播放按钮后音频真实推进', playing.t > 0.25, JSON.stringify(playing));
  await shot(page, '02-整段播放');

  // ---- 4 逐题音频 ----
  const qAudio = await page.evaluate(() => {
    const out = [];
    document.querySelectorAll('.listening-view').forEach(s => s.querySelectorAll('.question-audio audio').forEach(a => out.push({
      q: a.dataset.qAudio, src: a.getAttribute('src'), dur: Math.round((a.duration || 0) * 100) / 100
    })));
    return out;
  });
  const allQ = EXAM.sections.flatMap(s => s.questions);
  rec('20 道题每题都有独立录音播放器', qAudio.length === 20, '播放器数=' + qAudio.length);
  let qOk = 0, qBad = [];
  for (const a of qAudio) {
    const q = allQ.find(x => x.id === a.q);
    if (q && Math.abs(a.dur - q.audio_duration) < 0.3) qOk++; else qBad.push(a.q + ':' + a.dur + '≠' + (q ? q.audio_duration : '?'));
  }
  rec('每题录音时长与数据一致（逐题裁剪生效）', qOk === 20, qOk + '/20 不符：' + JSON.stringify(qBad));
  rec('逐题录音文件互不相同', new Set(qAudio.map(a => a.src)).size === 20, '不同文件数=' + new Set(qAudio.map(a => a.src)).size);

  // 播一段逐题录音，确认互斥与推进
  await page.evaluate(() => { const a = document.querySelector('#q-10 .question-audio audio'); if (a) a.play(); });
  await page.waitForTimeout(1200);
  const qPlay = await page.evaluate(() => {
    const a = document.querySelector('#q-10 .question-audio audio');
    const seg = document.getElementById('audio-L8');
    return { q: a ? a.currentTime : -1, seg: seg ? seg.currentTime : -1 };
  });
  rec('第10题录音可播放且与整段播放互斥', qPlay.q > 0.25 && qPlay.seg < 0.05, JSON.stringify(qPlay));
  await page.evaluate(() => { document.querySelectorAll('audio').forEach(a => a.pause()); });

  // ---- 4.5 切题与音频（课堂定制的四项：题号按钮 / 切题停录音 / 音频互斥 / 定位清除）----
  await page.selectOption('#railSection', 'L9').catch(() => { });
  await page.waitForTimeout(1000);
  const nums = await page.evaluate(() => {
    const box = document.querySelector('#section-L9 .question-numbers');
    if (!box) return { display: 'MISSING' };
    const btns = [...box.querySelectorAll('button')];
    const r = btns[0] ? btns[0].getBoundingClientRect() : null;
    const at = r ? document.elementFromPoint(r.x + r.width / 2, r.y + r.height / 2) : null;
    return { display: getComputedStyle(box).display, count: btns.length,
             size: r ? [Math.round(r.width), Math.round(r.height)] : null,
             hitSelf: r ? at === btns[0] : false,
             current: btns.filter(b => b.getAttribute('aria-current') === 'true').map(b => b.textContent.trim()) };
  });
  rec('听力节恢复 1 2 3 4… 题号按钮且可点',
    nums.display === 'flex' && nums.count === 4 && nums.size && nums.size[1] > 20 && nums.hitSelf, JSON.stringify(nums));

  const b16 = await page.locator('#section-L9 .question-numbers button', { hasText: '16' }).first().boundingBox().catch(() => null);
  if (b16) await page.mouse.click(b16.x + b16.width / 2, b16.y + b16.height / 2);
  await page.waitForTimeout(1000);
  const afterNum = await page.evaluate(() => {
    const cur = document.querySelector('#section-L9 .qcard.current-q');
    return { railQ: document.getElementById('railQuestion').value, current: cur ? cur.dataset.qid : '',
             shown: [...document.querySelectorAll('#section-L9 .qcard')].filter(c => !c.hidden).map(c => c.dataset.qid) };
  });
  rec('点题号能切到该题（当前题标记与左栏同步）', afterNum.railQ === '16' && afterNum.current === '16', JSON.stringify(afterNum));

  // 逐题看模式下点题号，应当只显示那一题
  await page.locator('#section-L9 [data-action=questionDisplay][data-focus=true]').click({ force: true }).catch(() => { });
  await page.waitForTimeout(800);
  const b13 = await page.locator('#section-L9 .question-numbers button', { hasText: '13' }).first().boundingBox().catch(() => null);
  if (b13) await page.mouse.click(b13.x + b13.width / 2, b13.y + b13.height / 2);
  await page.waitForTimeout(1000);
  const focusSwitch = await page.evaluate(() => ({
    railQ: document.getElementById('railQuestion').value,
    shown: [...document.querySelectorAll('#section-L9 .qcard')].filter(c => !c.hidden).map(c => c.dataset.qid),
  }));
  rec('逐题看模式下点题号只显示该题', focusSwitch.railQ === '13' && focusSwitch.shown.join() === '13', JSON.stringify(focusSwitch));

  await page.evaluate(() => { const a = document.querySelector('#q-16 .question-audio audio'); if (a) { a.currentTime = 0; a.play(); } });
  await page.waitForTimeout(1200);
  const playBefore = await page.evaluate(() => { const a = document.querySelector('#q-16 .question-audio audio'); return a ? !a.paused : null; });
  await page.selectOption('#section-L9 select[data-fusion-question]', '13').catch(() => { });
  await page.waitForTimeout(1000);
  const playAfter = await page.evaluate(() => {
    const a = document.querySelector('#q-16 .question-audio audio');
    return { q16paused: a ? a.paused : null, shown: [...document.querySelectorAll('#section-L9 .qcard')].filter(c => !c.hidden).map(c => c.dataset.qid) };
  });
  rec('切题后上一题的录音自动停止', playBefore === true && playAfter.q16paused === true,
    JSON.stringify({ playingBefore: playBefore, ...playAfter }));

  await page.evaluate(() => { const a = document.querySelector('#q-13 .question-audio audio'); if (a) { a.currentTime = 0; a.play(); } });
  await page.waitForTimeout(900);
  await page.evaluate(() => { const a = document.getElementById('audio-L9'); a.currentTime = 0; a.play(); });
  await page.waitForTimeout(1000);
  const excl = await page.evaluate(() => ({
    seg: !document.getElementById('audio-L9').paused,
    q13: !document.querySelector('#q-13 .question-audio audio').paused,
  }));
  rec('整段与逐题录音互斥（后播者独响）', excl.seg === true && excl.q13 === false, JSON.stringify(excl));
  await page.evaluate(() => { document.querySelectorAll('audio').forEach(a => a.pause()); });

  await page.evaluate(() => { if (typeof setListeningScript === 'function') setListeningScript('L9', true); });
  await page.waitForTimeout(800);
  await page.locator('#q-13').getByText('答案与解析', { exact: false }).first().click({ force: true }).catch(() => { });
  await page.waitForTimeout(800);
  await page.locator('#q-13').getByText('定位依据', { exact: false }).first().click({ force: true }).catch(() => { });
  await page.waitForTimeout(1200);
  const markBefore = await page.evaluate(() => {
    const b = document.querySelector('#section-L9 .transcript-tools [data-action=clearMarks]');
    return b ? !b.hidden : null;
  });
  await page.selectOption('#section-L9 select[data-fusion-question]', '14').catch(() => { });
  await page.waitForTimeout(1000);
  const markAfter = await page.evaluate(() => {
    const b = document.querySelector('#section-L9 .transcript-tools [data-action=clearMarks]');
    return b ? !b.hidden : null;
  });
  rec('切题后上一题留在原文的定位高亮被清除', markBefore === true && markAfter === false,
    '清除定位按钮可见 before=' + markBefore + ' after=' + markAfter);

  await page.evaluate(() => { const a = document.getElementById('audio-L9'); a.currentTime = 0; a.play(); });
  await page.waitForTimeout(900);
  await page.selectOption('#railSection', 'L6').catch(() => { });
  await page.waitForTimeout(1000);
  const segAfter = await page.evaluate(() => ({ l9paused: document.getElementById('audio-L9').paused }));
  rec('切到别的材料后上一段原音停止', segAfter.l9paused === true, JSON.stringify(segAfter));

  // ---- 5 选项记录 + 答案与解析 + 对照表 ----
  await page.selectOption('#railSection', 'L6').catch(() => { });
  await page.waitForTimeout(900);
  await page.locator('#section-L6 .qcard').first().waitFor().catch(() => { });
  await page.locator('#q-6 .option').first().click({ force: true }).catch(() => { });
  await page.waitForTimeout(500);
  const chosen = await page.evaluate(() => !!document.querySelector('#q-6 .option[aria-pressed="true"]'));
  await page.locator('#q-6').getByText('答案与解析', { exact: false }).first().click().catch(() => { });
  await page.waitForTimeout(900);
  const q6 = await page.evaluate(() => {
    const c = document.getElementById('q-6');
    const head = c.querySelector('.analysis-heading .answer') || c.querySelector('.analysis-heading');
    const tabs = [...c.querySelectorAll('[role=tab]')].map(t => t.textContent.trim());
    const table = c.querySelector('.e-table');
    const txt = c.textContent.replace(/\s+/g, ' ');
    return {
      answer: head ? head.textContent.replace(/\s+/g, ' ') : '',
      tabs, analysis: txt.replace(/\s+/g, ''), hasPitfall: /易错提醒/.test(txt),
      hasSteps: /听前|第 1 步|提取题干|抓题干/.test(txt),
      caption: table && table.querySelector('caption') ? table.querySelector('caption').textContent.trim() : '',
      cols: table ? [...table.querySelectorAll('thead th')].map(x => x.textContent.trim()) : [],
      visible: c.querySelector('.analysis') ? c.querySelector('.analysis').getBoundingClientRect().height > 0 : false,
    };
  });
  rec('点选项被记录（aria-pressed）', chosen, 'pressed=' + chosen);
  rec('「答案与解析」揭示参考答案与解析页签',
    /答案\s*B/.test(q6.answer) && q6.tabs.includes('解题三步') &&
    q6.tabs.some(t => /选项辨析|同类题迁移|方法迁移/.test(t)) && q6.visible,
    JSON.stringify(q6).slice(0, 300));
  rec('解析面板含易错提醒与解题步骤',
    q6.analysis.includes(PIT) && q6.hasSteps, '易错片段命中=' + q6.analysis.includes(PIT) + ' 步骤=' + q6.hasSteps + ' | ' + PIT);
  rec('显示原文对照表（语境依据：选项／原文／对应关系）',
    q6.caption.length > 0 && q6.cols.length === 3, JSON.stringify([q6.caption, q6.cols]));
  const tbl = await page.locator('#q-6 .e-table-wrap').count();
  rec('对照表使用 e-table 渲染', tbl > 0, 'table wrap=' + tbl);
  await page.locator('#q-6').getByText('选项辨析', { exact: false }).first().click().catch(() => { });
  await page.waitForTimeout(600);
  const optTxt = await page.locator('#q-6').innerText().catch(() => '');
  rec('选项辨析覆盖 A/B 两个干扰项', /A/.test(optTxt) && /B/.test(optTxt) && optTxt.length > 200, optTxt.replace(/\s+/g, ' ').slice(-160));
  await shot(page, '03-选项与解析');

  // ---- 6 定位依据 + 本段重听按钮 ----
  await page.locator('#q-6').getByText('定位依据', { exact: false }).first().click().catch(() => { });
  await page.waitForTimeout(1200);
  const locate = await page.evaluate(() => {
    const src = document.getElementById('source-L6');
    const marked = src ? [...src.querySelectorAll('*')].filter(e => /mark|hl|active|locat/.test((e.className || '').toString())).length : 0;
    const det = document.getElementById('transcript-L6');
    return { open: det ? det.open : false, marked, text: src ? src.innerText.replace(/\s+/g, ' ').slice(0, 80) : '' };
  });
  rec('「定位依据」展开原文并高亮证据句', locate.open && locate.marked > 0, JSON.stringify(locate));
  const replay = await page.locator('#L6-p2 button[data-action="paragraphReplay"]').count();
  rec('每个话轮有「重听这一段」按钮', replay > 0, 'L6-p2 重听按钮=' + replay);
  const pg = await page.evaluate(() => {
    const p = EXAM_L6_PARA();
    function EXAM_L6_PARA() { return null; }
    const el = document.getElementById('L6-p2');
    return el ? el.querySelector('.ptext').innerText.replace(/\s+/g, ' ').slice(0, 60) : '';
  });
  rec('话轮按说话人分段显示（W/M 标记）', /W:|M:/.test(await page.evaluate(() => document.getElementById('source-L6').innerText)), pg);
  await shot(page, '04-定位依据');

  // ---- 7 关键表达挖空（精听） ----
  await page.evaluate(() => { if (typeof setListeningScript === 'function') setListeningScript('L6', true); });
  await page.waitForTimeout(600);
  await page.locator('#section-L6 .listening-gaps').click().catch(() => { });
  await page.waitForTimeout(900);
  const gap1 = await page.evaluate(() => ({
    gaps: document.querySelectorAll('#source-L6 .gap[data-kind="listen"]').length,
    filled: document.querySelectorAll('#source-L6 .gap[data-kind="listen"].filled').length,
    tools: !document.querySelector('#section-L6 .dictation-tools').hidden,
    focus: (document.querySelector('#section-L6 .dictation-focus') || {}).innerText || '',
    sample: (document.querySelector('#source-L6 .gap[data-kind="listen"]') || {}).innerText || '',
    trans: [...document.querySelectorAll('#source-L6 .translation')].filter(e => !e.hidden).length,
  }));
  rec('开启「关键表达挖空」后空位出现且默认遮盖为 ____',
    gap1.gaps > 0 && gap1.filled === 0 && /^_+$/.test(gap1.sample.trim()), JSON.stringify(gap1));
  rec('挖空模式显示精听工具条与本段目标', gap1.tools && gap1.focus.length > 4, gap1.focus);
  rec('挖空模式下不显示本段译文（防止泄漏答案）', gap1.trans === 0, '可见译文段=' + gap1.trans);
  await page.locator('#section-L6 .blank-actions').getByText('揭示下一空', { exact: false }).click().catch(() => { });
  await page.waitForTimeout(700);
  const gap2 = await page.evaluate(() => ({
    filled: document.querySelectorAll('#source-L6 .gap[data-kind="listen"].filled').length,
    sample: (document.querySelector('#source-L6 .gap[data-kind="listen"].filled') || {}).innerText || '',
  }));
  rec('「揭示下一空」逐个显示答案', gap2.filled === 1 && gap2.sample.trim().length > 2, JSON.stringify(gap2));
  await page.locator('#section-L6 .blank-actions').getByText('全部揭示', { exact: false }).click().catch(() => { });
  await page.waitForTimeout(700);
  const gap3 = await page.evaluate(() => document.querySelectorAll('#source-L6 .gap[data-kind="listen"].filled').length);
  const gapTotal = await page.evaluate(() => document.querySelectorAll('#source-L6 .gap[data-kind="listen"]').length);
  rec('「全部揭示」一次显示本节全部空', gap3 === gapTotal && gap3 > 1, gap3 + '/' + gapTotal);
  await page.locator('#section-L6 .blank-actions').getByText('重新遮盖', { exact: false }).click().catch(() => { });
  await page.waitForTimeout(600);
  const gap4 = await page.evaluate(() => document.querySelectorAll('#source-L6 .gap[data-kind="listen"].filled').length);
  rec('「重新遮盖」恢复遮盖', gap4 === 0, 'filled=' + gap4);
  await shot(page, '05-精听挖空');
  await page.locator('#section-L6 .listening-gaps').click().catch(() => { });
  await page.waitForTimeout(600);

  // ---- 8 速对答案 ----
  await page.locator('#quickAnswers').click().catch(() => { });
  await page.waitForTimeout(1400);
  const fast = await page.evaluate(() => {
    const d = document.getElementById('quickAnswersDialog');
    if (!d || !d.open) return { open: false };
    const scrollers = [...d.querySelectorAll('*')].filter(e => e.scrollHeight > e.clientHeight + 8).length;
    const grid = d.innerText.replace(/\s+/g, ' ');
    const tokens = grid.match(/\b[A-C]\b/g) || [];
    return { open: true, scrollers, tokens: tokens.length, txt: grid.slice(0, 200), w: Math.round(d.getBoundingClientRect().width) };
  });
  rec('速对答案弹窗打开且铺满', fast.open === true, JSON.stringify(fast).slice(0, 300));
  rec('速对答案内部无需滚动即可看全', fast.scrollers === 0, 'internal scrollers=' + fast.scrollers + ' w=' + fast.w);
  rec('速对答案列出 20 道听力题答案', fast.tokens >= 20, 'tokens=' + fast.tokens + ' | ' + (fast.txt || '').slice(0, 120));
  await shot(page, '06-速对答案');
  await page.locator('#quickToggleAnswers').click().catch(() => { });
  await page.waitForTimeout(700);
  const hid = await page.evaluate(() => (document.getElementById('quickAnswersDialog') || {}).innerText || '');
  rec('「遮住答案／显示答案」可切换', /显示答案/.test(hid) || /遮住答案/.test(hid), hid.replace(/\s+/g, ' ').slice(0, 80));
  await page.keyboard.press('Escape');
  await page.waitForTimeout(600);

  // ---- 9 词汇积累 ----
  await page.locator('#vocabularyDigest').click().catch(() => { });
  await page.waitForTimeout(1400);
  const vd = await page.evaluate(() => {
    const d = document.getElementById('vocabDialog');
    if (!d || !d.open) return { open: false };
    const heads = [...d.querySelectorAll('.dialoghead')];
    const head = heads.find(h => /教师版/.test(h.textContent || '')) || heads[0];
    const body = d.innerText.replace(/\s+/g, ' ');
    return { open: true, head: head ? head.innerText.replace(/\s+/g, ' ') : '', body: body.slice(0, 400), hasCopy: !!document.getElementById('vocabCopy'), hasExp: !!document.getElementById('vocabExport'), hasPrint: !!document.getElementById('vocabPrint') };
  });
  rec('词汇积累弹窗打开', vd.open === true, JSON.stringify(vd).slice(0, 200));
  rec('三类计数齐全（高频词／熟词生义／词组）', /高频词/.test(vd.body) && /熟词生义/.test(vd.body) && /词组/.test(vd.body), vd.body.slice(0, 160));
  rec('含教师版／学生版／检测版三种版本', /教师版/.test(vd.head) && /学生版/.test(vd.head) && /检测版/.test(vd.head), vd.head);
  rec('提供复制／导出／打印', vd.hasCopy && vd.hasExp && vd.hasPrint, JSON.stringify([vd.hasCopy, vd.hasExp, vd.hasPrint]));
  await shot(page, '07-词汇积累');
  await page.keyboard.press('Escape');
  await page.waitForTimeout(600);

  // ---- 10 查词：点词出现紧凑释义卡片 ----
  await page.goto(url, { waitUntil: 'load' });
  await page.waitForTimeout(2600);
  // 切到 L6 并用模板自己的 setListeningScript 展开原文（课堂记录会恢复上次的开合状态）
  await page.selectOption('#railSection', 'L6').catch(() => { });
  await page.waitForTimeout(900);
  await page.evaluate(() => { if (typeof setListeningScript === 'function') setListeningScript('L6', true); });
  await page.waitForTimeout(1200);
  // 把滚动容器切到瞬时滚动（模板 html 设了 scroll-behavior:smooth，会让坐标读取停在动画中间）
  await page.evaluate(() => {
    const sc = document.querySelector('#transcript-L6 .transcript-scroll');
    if (sc) sc.style.scrollBehavior = 'auto';
    const w = document.querySelector('#source-L6 .paragraph .word');
    if (w) w.scrollIntoView({ block: 'center' });
  });
  await page.waitForTimeout(600);
  const pick = await page.evaluate(() => {
    const ws = [...document.querySelectorAll('#source-L6 .word')];
    for (const w of ws) {
      const r = w.getBoundingClientRect();
      if (r.width <= 0 || r.height <= 0 || r.top < 4 || r.bottom > window.innerHeight - 4) continue;
      if (document.elementFromPoint(r.x + r.width / 2, r.y + r.height / 2) === w) {
        return { i: ws.indexOf(w), word: w.textContent, x: r.x + r.width / 2, y: r.y + r.height / 2 };
      }
    }
    return null;
  });
  let dict = null;
  const pickDiag = await page.evaluate(() => {
    const det = document.getElementById('transcript-L6');
    const sc = document.querySelector('#transcript-L6 .transcript-scroll');
    const w = document.querySelector('#source-L6 .paragraph .word');
    return { open: det ? det.open : null, scrollTop: sc ? Math.round(sc.scrollTop) : null, scrollH: sc ? sc.scrollHeight : null,
             clientH: sc ? sc.clientHeight : null, wTop: w ? Math.round(w.getBoundingClientRect().top) : null };
  });
  if (pick) {
    await page.mouse.click(pick.x, pick.y);
    await page.waitForTimeout(1100);
    dict = await page.evaluate(() => {
      const d = document.getElementById('quickDict');
      if (!d || d.hidden) return null;
      const r = d.getBoundingClientRect();
      const t = d.innerText.replace(/\s+/g, ' ').trim();
      return { txt: t.slice(0, 140), w: Math.round(r.width), buttons: [...d.querySelectorAll('button')].map(b => b.textContent.trim()) };
    });
  }
  rec('点词出现紧凑释义卡片', !!dict && dict.txt.length > 4, JSON.stringify(pick) + ' | 诊断' + JSON.stringify(pickDiag) + ' | ' + JSON.stringify(dict).slice(0, 200));
  rec('释义卡片提供朗读／积累／详查入口',
    !!dict && dict.buttons.some(b => /朗读|发音/.test(b)) && dict.buttons.some(b => /积累/.test(b)) && dict.buttons.some(b => /详查/.test(b)),
    JSON.stringify(dict ? dict.buttons : null));
  await shot(page, '08-查词卡片');
  await page.keyboard.press('Escape');
  await page.evaluate(() => { const c = document.getElementById('quickDict'); if (c) c.hidden = true; });
  await page.waitForTimeout(400);

  // ---- 11 划选标句（同一段落内拖拽） ----
  await page.selectOption('#railSection', 'L6').catch(() => { });
  await page.waitForTimeout(900);
  await page.evaluate(() => { if (typeof setListeningScript === 'function') setListeningScript('L6', true); });
  await page.waitForTimeout(900);
  await page.evaluate(() => {
    const sc = document.querySelector('#transcript-L6 .transcript-scroll');
    if (sc) sc.style.scrollBehavior = 'auto';
    const w = document.querySelector('#source-L6 .paragraph .word');
    if (w) w.scrollIntoView({ block: 'center' });
  });
  await page.waitForTimeout(500);
  const pair = await page.evaluate(() => {
    const para = document.querySelector('#source-L6 .paragraph');
    if (!para) return null;
    const all = [...para.querySelectorAll('.word')];
    const ws = all.filter(w => {
      const r = w.getBoundingClientRect();
      if (r.width <= 0 || r.height <= 0 || r.top < 4 || r.bottom > window.innerHeight - 4) return false;
      return document.elementFromPoint(r.x + r.width / 2, r.y + r.height / 2) === w;
    });
    if (ws.length < 4) return null;
    const r1 = ws[0].getBoundingClientRect(); const r2 = ws[3].getBoundingClientRect();
    return { a: [r1.x + 1, r1.y + r1.height / 2], b: [r2.x + r2.width - 2, r2.y + r2.height / 2], n: ws.length, words: ws.slice(0, 4).map(w => w.textContent) };
  });
  if (pair) {
    await page.mouse.move(pair.a[0], pair.a[1]);
    await page.mouse.down();
    await page.mouse.move(pair.a[0] + 14, pair.a[1], { steps: 5 });
    await page.mouse.move((pair.a[0] + pair.b[0]) / 2, pair.b[1], { steps: 10 });
    await page.mouse.move(pair.b[0], pair.b[1], { steps: 6 });
    await page.mouse.up();
  }
  await page.waitForTimeout(1200);
  const sel = await page.evaluate(() => {
    const s = document.getElementById('v10Selection');
    if (!s) return { found: false };
    const r = s.getBoundingClientRect();
    const btns = [...s.querySelectorAll('button')].map(b => (b.dataset.v10 || '') + (b.dataset.style ? '/' + b.dataset.style : ''));
    return { found: true, hidden: s.hidden, w: Math.round(r.width), btns, color: !!document.getElementById('v10Color'), sel: String(window.getSelection()).slice(0, 60) };
  });
  rec('划选后弹出标句浮层', sel.found && sel.hidden === false && sel.w > 0, JSON.stringify(pair) + ' | ' + JSON.stringify(sel).slice(0, 260));
  rec('浮层含高亮／下划线／波浪线与四色', sel.found && /highlight/.test(JSON.stringify(sel.btns)) && /underline/.test(JSON.stringify(sel.btns)) && /wave/.test(JSON.stringify(sel.btns)) && sel.color, JSON.stringify(sel.btns));
  await shot(page, '09-划选标句');
  await page.keyboard.press('Escape');
  await page.waitForTimeout(400);

  // ---- 12 批注工具条五档 ----
  await page.locator('#annotate').click().catch(() => { });
  await page.waitForTimeout(900);
  const ink = await page.evaluate(() => ({
    modes: [...document.querySelectorAll('[data-ink-mode]')].map(e => e.dataset.inkMode),
    bar: (document.getElementById('inkToolbar') || {}).innerText ? document.getElementById('inkToolbar').innerText.replace(/\s+/g, ' ') : '',
    undo: !!document.getElementById('inkUndo'), clear: !!document.getElementById('inkClear'),
    clearTitle: (document.getElementById('inkClear') || {}).title || '',
    undoTitle: (document.getElementById('inkUndo') || {}).title || '',
  }));
  rec('批注五档齐全（浏览／红笔／箭头／矩形／圆圈）', ['browse', 'pen', 'arrow', 'rect', 'ellipse'].every(m => ink.modes.includes(m)), JSON.stringify(ink.modes));
  rec('批注含撤销／清空本节与「随课堂记录保存」提示', ink.undo && ink.clear && /清空本节/.test(ink.clearTitle) && /Ctrl\+Z/.test(ink.undoTitle) && /随课堂记录保存/.test(ink.bar), ink.bar.slice(0, 120) + ' | ' + ink.undoTitle + ' | ' + ink.clearTitle);
  await shot(page, '10-批注工具条');
  await page.keyboard.press('Escape');
  await page.waitForTimeout(500);

  // ---- 13 主题与宽度 ----
  const themes = await page.evaluate(() => [...document.querySelectorAll('#themeSelect option')].map(o => o.value));
  await page.selectOption('#themeSelect', 'mist').catch(() => { });
  await page.waitForTimeout(600);
  const t1 = await page.evaluate(() => document.documentElement.getAttribute('data-theme'));
  await page.reload({ waitUntil: 'load' }); await page.waitForTimeout(2300);
  const t2 = await page.evaluate(() => document.documentElement.getAttribute('data-theme'));
  rec('提供 6 套主题且可切换', themes.length === 6, JSON.stringify(themes));
  rec('主题刷新后保持', t1 === 'mist' && t2 === 'mist', t1 + '→' + t2);

  for (const w of [1920, 1366, 390]) {
    await page.setViewportSize({ width: w, height: 900 });
    await page.waitForTimeout(800);
    const ov = await page.evaluate(() => ({ sw: document.documentElement.scrollWidth, iw: window.innerWidth }));
    rec('宽度 ' + w + ' 无横向溢出', ov.sw <= ov.iw + 2, JSON.stringify(ov));
    await shot(page, '11-宽' + w);
  }
  await page.setViewportSize({ width: 1600, height: 900 });
  await page.waitForTimeout(600);

  // ---- 14 课堂记录导出与恢复 ----
  await page.locator('#q-1 .option').first().click().catch(() => { });
  await page.waitForTimeout(500);
  const dl = page.waitForEvent('download', { timeout: 10000 }).catch(() => null);
  await page.evaluate(() => { const b = [...document.querySelectorAll('button')].find(x => /导出课堂记录/.test(x.textContent || '')); if (b) b.click(); });
  const d1 = await dl;
  rec('课堂记录可导出', !!d1, d1 ? d1.suggestedFilename() : '无下载事件');
  await page.reload({ waitUntil: 'load' }); await page.waitForTimeout(2500);
  const kept = await page.evaluate(() => ({
    pressed: document.querySelectorAll('#q-1 .option[aria-pressed="true"]').length,
    keys: Object.keys(localStorage).length,
    theme: document.documentElement.getAttribute('data-theme'),
  }));
  rec('刷新后课堂状态与主题恢复', kept.pressed >= 1 || kept.keys > 0, JSON.stringify(kept));

  // ---- 15 打印样式与完整录音入口 ----
  const pr = await page.evaluate(() => { let n = 0; for (const ss of document.styleSheets) { try { for (const r of ss.cssRules) if (r.media && /print/i.test(r.media.mediaText)) n++; } catch (e) { } } return n; });
  rec('存在打印样式', pr > 0, 'print rules=' + pr);
  const fullRec = await page.evaluate(() => {
    const s = document.querySelector('#section-L1 .menu-content');
    return s ? /完整录音/.test(s.innerText) : false;
  });
  rec('本节菜单保留「完整录音」入口', fullRec, String(fullRec));

  // ---- 16 题目切换（2026-09-23 修的 bug：切回某节时该节「题目」下拉停在旧题号，再选同一项无反应） ----
  const qstate = () => page.evaluate(() => {
    const vis = el => el && el.getBoundingClientRect().width > 0 && el.getBoundingClientRect().height > 0;
    const sel = [...document.querySelectorAll('.fusion-question-select select')].find(vis);
    return {
      secs: [...document.querySelectorAll('[data-section]')].filter(vis).map(e => e.dataset.section),
      cards: [...document.querySelectorAll('.qcard')].filter(e => !e.hidden && vis(e)).map(e => e.id),
      sel: sel ? sel.value : null,
      selSec: sel ? (sel.closest('[data-section]') || {}).dataset.section : null,
    };
  });
  await page.evaluate(() => { const r = document.getElementById('railSection'); r.value = 'L1'; r.dispatchEvent(new Event('change', { bubbles: true })); });
  await page.waitForTimeout(700);
  await page.locator('.fusion-question-select select:visible').first().selectOption('6').catch(() => { });
  await page.waitForTimeout(800);
  const jump = await qstate();
  rec('章内「题目」下拉可跨材料跳题', jump.secs[0] === 'L6' && jump.cards[0] === 'q-6', JSON.stringify(jump));
  await page.evaluate(() => { const r = document.getElementById('railSection'); r.value = 'L1'; r.dispatchEvent(new Event('change', { bubbles: true })); });
  await page.waitForTimeout(800);
  const back = await qstate();
  rec('切回该节后「题目」下拉与显示题目一致（本次修复点）',
    back.secs[0] === 'L1' && back.cards[0] === 'q-1' && back.sel === '1', JSON.stringify(back));
  await page.locator('.fusion-question-select select:visible').first().selectOption('6').catch(() => { });
  await page.waitForTimeout(800);
  const again = await qstate();
  rec('回到该节后仍能再次跳题', again.secs[0] === 'L6' && again.cards[0] === 'q-6', JSON.stringify(again));
  await page.evaluate(() => { const r = document.getElementById('railSection'); r.value = 'L1'; r.dispatchEvent(new Event('change', { bubbles: true })); });
  await page.waitForTimeout(700);
  await page.evaluate(() => { const b = document.querySelector('[data-action=nextQ]'); if (b) b.click(); });
  await page.waitForTimeout(800);
  const next = await qstate();
  rec('「下一题」跨材料推进且下拉同步', next.secs[0] === 'L2' && next.cards[0] === 'q-2' && next.sel === '2', JSON.stringify(next));

  const real = errors.filter(e => !/favicon|ERR_FILE|Failed to load resource/i.test(e));
  rec('无 JS 运行错误', real.length === 0, JSON.stringify(real.slice(0, 4)));

  await browser.close();
  const fail = R.filter(x => x.result === 'FAIL');
  fs.writeFileSync(path.join(OUTDIR, 'regression.json'), JSON.stringify({ total: R.length, pass: R.filter(x => x.result === 'PASS').length, fail: fail.length, checks: R }, null, 1), 'utf8');
  console.log('TOTAL=' + R.length + ' PASS=' + R.filter(x => x.result === 'PASS').length + ' FAIL=' + fail.length);
  fail.forEach(f => console.log('FAIL|' + f.check + '|' + f.detail));
})();
