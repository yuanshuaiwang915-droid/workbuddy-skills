/* 单词默写页自测（Edge 真实渲染）
   覆盖：工具条三组按钮、抽题顺序与数量、每页条数（含自由）、听写间隔条、
         作答记录、批改（✓/✗+纠正）、得分、答案全部显示、翻页。 */
const path = require('path');
const { chromium } = require('playwright');

const DIR = process.argv[2] || __dirname;
const HTML = 'file://' + path.join(DIR, '词汇短语闯关.html');
const OUT = path.join(DIR, 'shots');
const fails = [], warns = [];
const ok = (c, m) => { console.log((c ? '  ✓ ' : '  ✗ ') + m); if (!c) fails.push(m); };
const warn = m => { console.log('  ⚠ ' + m); warns.push(m); };

(async () => {
  const b = await chromium.launch({ channel: 'msedge',
    args: ['--autoplay-policy=no-user-gesture-required'] });
  const page = await b.newPage({ viewport: { width: 1440, height: 900 } });
  const errs = [];
  page.on('pageerror', e => errs.push(String(e)));
  page.on('requestfailed', r => console.log('  ✗ 资源加载失败:', r.url().slice(0, 140)));
  await page.goto(HTML);
  await page.waitForTimeout(500);
  await page.click('#home .enter');
  await page.waitForTimeout(400);

  console.log('\n【一】进入默写页');
  ok(await page.locator('#modeBox .modebtn').count() === 3, '模式页有 3 个模式按钮');
  await page.click('#modeBox .modebtn:nth-child(3)');
  await page.waitForTimeout(600);
  ok(await page.locator('#dict.on').count() === 1, '默写页已打开');
  ok(await page.locator('#dN button').count() === 4, '默写词数：4 个按钮（10/15/20/25）');
  ok(await page.locator('#dPer button').count() === 6, '每页显示：6 个按钮（5/10/15/20/25/自由）');
  ok(await page.locator('#dListenBtn').count() === 1 && await page.locator('#dC2EBtn').count() === 1,
     '顶部有「听写」「汉翻英」两个按钮');
  ok(await page.locator('#dMarkBtn').count() === 1 && await page.locator('#dScoreBtn').count() === 1,
     '底部有「批改」「得分」两个按钮');
  ok(await page.locator('#dShowAllBtn').count() === 1 && await page.locator('#dNext').count() === 1,
     '有「答案全部显示」与「下一页」按钮');
  ok(await page.locator('#dGapBar').isHidden(), '汉翻英模式下不显示听写间隔条');
  await page.screenshot({ path: path.join(OUT, '20-默写页.png') });

  console.log('\n【二】汉翻英：抽题数量与顺序');
  const st = await page.evaluate(() => ({
    n: D.items.length, kinds: D.items.map(x => x.kind),
    blanks: D.items.map(x => x.parts.length), nSel: D.n,
    unit: state.unit, pool: (function () {
      const P = D.pools; return { wf: P.wf.length, ph: P.ph.length, v: P.v.length, n: P.n.length, adj: P.adj.length };
    })(),
  }));
  ok(st.n === st.nSel, `抽题数 = 默写词数（${st.n} / ${st.nSel}）`);
  const order = st.kinds.join('');
  ok(/^A*B*C*$/.test(order), '排列顺序 = 词形变化(A) → 短语(B) → 其余词条(C)：' + order);
  const cnt = k => st.kinds.filter(x => x === k).length;
  console.log(`     组数：A=${cnt('A')} B=${cnt('B')} C=${cnt('C')}　每题空数：${st.blanks.join(',')}`);
  console.log(`     词池：词形变化词条 ${st.pool.wf}／短语 ${st.pool.ph}／动词 ${st.pool.v}／名词 ${st.pool.n}／形容词 ${st.pool.adj}`);
  ok(cnt('A') > 0 && cnt('B') > 0, '词形变化词条与短语都被抽到（不是只从一组里取）');

  console.log('\n【二·补】短语必须取自教材词汇表（本单元）');
  const ph = await page.evaluate(() => {
    const key = (u, w) => u + '|' + String(w || '').toLowerCase().replace(/[’‘]/g, "'");
    const book = new Set(PH.map(p => key(p.u, p.w)));          // 教材词汇表里的短语
    const bs   = D.items.filter(x => x.kind === 'B');
    const bad  = bs.filter(x => x.parts.some(p => !book.has(key(x.u, p.a))));
    const dup  = D.items.filter(x => x.kind !== 'B' && x.parts.some(p => book.has(key(x.u, p.a))));
    return { n: bs.length, bad: bad.map(x => x.parts[0].a), dup: dup.map(x => x.parts[0].a),
             rows: bs.map(x => x.parts[0].z + ' → ' + x.parts[0].a),
             total: PH.length, per: PH.reduce((a, p) => (a[p.u] = (a[p.u] || 0) + 1, a), {}),
             noCn: PH.filter(p => !p.cn || !p.cn.trim()).length };
  });
  console.log('     本页短语题：' + (ph.rows.join('　｜　') || '（无）'));
  console.log('     教材短语总数 ' + ph.total + '，每单元 ' + JSON.stringify(ph.per));
  ok(ph.n > 0 && ph.bad.length === 0,
     '短语题答案逐条命中教材词汇表（越界 ' + ph.bad.length + ' 条' + (ph.bad.length ? '：' + ph.bad.join(',') : '') + '）');
  ok(ph.dup.length === 0,
     '教材短语不再作为普通词条重复出题（重复 ' + ph.dup.length + ' 条' + (ph.dup.length ? '：' + ph.dup.join(',') : '') + '）');
  ok(ph.noCn === 0, '每条教材短语都带汉语释义（缺 ' + ph.noCn + ' 条）');
  ok(Object.values(ph.per).join(',') === '10,9,10,8,7,7,4',
     '每单元短语条数 = 教材词汇表原条数 ' + Object.values(ph.per).join('/'));

  const first = await page.evaluate(() => ({
    labs: Array.from(document.querySelectorAll('#dList .ditem:first-child .dlab')).map(x => x.textContent),
    ans: D.items[0].parts.map(p => p.a), kind: D.items[0].kind,
    seps: document.querySelectorAll('#dList .ditem:first-child .dsep').length,
  }));
  console.log('     第 1 题（kind=' + first.kind + '）：' + first.labs.join(' ； ') + '　答案=' + first.ans.join(' / '));
  ok(first.labs.length === first.ans.length, '第一题空数 = 标签数');
  ok(first.seps === Math.max(0, first.labs.length - 1), '多空之间用「；」分隔');

  console.log('\n【三】每页显示条数 + 翻页');
  await page.click('#dPer button[data-p="5"]'); await page.waitForTimeout(250);
  ok(await page.locator('#dList .ditem').count() === Math.min(5, st.n),
     `每页 5 条 → 渲染 ${await page.locator('#dList .ditem').count()} 条`);
  const tp1 = await page.evaluate(() => dPages());
  if (tp1 > 1) {
    const p1 = await page.textContent('#dList .dno');
    await page.click('#dNext'); await page.waitForTimeout(250);
    const p2 = await page.textContent('#dList .dno');
    ok(p1 === '1.' && p2 === '6.', `下一页翻页正确（${p1} → ${p2}）`);
    await page.click('#dPrev'); await page.waitForTimeout(250);
    ok(await page.evaluate(() => D.page) === 0, '上一页可翻回');
  } else warn('题数不足一页，跳过翻页检查');
  await page.click('#dPer button[data-p="25"]'); await page.waitForTimeout(200);
  ok(await page.evaluate(() => D.per) === 25, '每页 25 可切换');
  await page.click('#dPer button[data-p="0"]'); await page.waitForTimeout(200);
  ok(!(await page.locator('#dPerFree').isHidden()), '「自由」露出数字输入框');
  await page.fill('#dPerFree', '7'); await page.waitForTimeout(300);
  ok(await page.evaluate(() => D.per) === 7 && await page.locator('#dList .ditem').count() === Math.min(7, st.n),
     '自由每页 7 条生效');
  await page.click('#dPer button[data-p="5"]'); await page.waitForTimeout(250);

  console.log('\n【四】作答 → 批改 / 得分（不点不起作用）');
  await page.evaluate(() => {
    D.ans[0][0] = D.items[0].parts[0].a;                            // 第 1 空填对
    if (D.items[0].parts.length > 1) D.ans[0][1] = 'zzzwrong';      // 第 2 空填错
    for (let k = 1; k < 5; k++) if (D.items[k]) D.ans[k][0] = 'zzzwrong';
    renderDict();
  });
  await page.waitForTimeout(250);
  ok(await page.locator('#dList .dmk.ok, #dList .dmk.no').count() === 0,
     '未点「批改」时没有任何 ✓/✗（不点不起作用）');
  ok((await page.textContent('#dScoreOut')).trim() === '', '未点「得分」时不显示得分');

  await page.click('#dMarkBtn'); await page.waitForTimeout(500);
  const mk = await page.evaluate(() => ({
    ok: document.querySelectorAll('#dList .dmk.ok').length,
    no: document.querySelectorAll('#dList .dmk.no').length,
    fix: Array.from(document.querySelectorAll('#dList .dfix')).map(x => x.textContent).filter(Boolean),
    detail: document.querySelector('#dDetail').textContent,
  }));
  ok(mk.ok >= 1, `答对的打对号（✓ ×${mk.ok}）`);
  ok(mk.no >= 1, `答错的打叉（✗ ×${mk.no}）`);
  ok(mk.fix.length >= 1 && mk.fix.every(x => x.startsWith('→ ')),
     `错的旁边给出纠正（${mk.fix.slice(0, 3).join(' ｜ ')}）`);
  console.log('     ' + mk.detail);
  await page.screenshot({ path: path.join(OUT, '21-默写批改.png') });

  console.log('\n【四·补】短语批改的可接受写法（拿带括注的教材短语实测）');
  const lax = await page.evaluate(() => {
    const p = PH.find(x => x.acc);                       // 如 see eye to eye with sb (on sth)
    if (!p) return { skip: true };
    const keep = D.items[0], keepAns = D.ans[0], keepMk = D.mark[0];
    const out = [];
    ['orig', 'loose'].forEach(kind => {
      const raw = kind === 'orig' ? p.w : p.acc.split('/').pop();
      const typed = raw.replace(/'/g, '’').replace(/\(/g, '（').replace(/\)/g, '）');  // 弯引号+全角括号
      D.items[0] = { u: p.u, kind: 'B', word: p.w, parts: [{ p: '', z: p.cn, a: p.w, acc: p.acc }] };
      D.ans[0] = [typed]; D.mark[0] = [''];
      dCalc();
      out.push({ kind, typed, ok: D.mark[0][0] === 'ok' });
    });
    D.items[0] = { u: p.u, kind: 'B', word: p.w, parts: [{ p: '', z: p.cn, a: p.w, acc: p.acc }] };
    D.ans[0] = ['totally wrong']; D.mark[0] = [''];
    dCalc();
    const wrong = D.mark[0][0];
    D.items[0] = keep; D.ans[0] = keepAns; D.mark[0] = keepMk;
    return { w: p.w, acc: p.acc, out, wrong };
  });
  if (lax.skip) warn('短语表里没有带括注的短语，跳过可接受写法检查');
  else {
    console.log('     原题：' + lax.w + '　可接受：' + lax.acc.split('/').join(' / '));
    lax.out.forEach(o => console.log(`     输入「${o.typed}」→ ${o.ok ? '判对 ✓' : '判错 ✗'}`));
    ok(lax.out.every(o => o.ok), '课本原形与去括注写法都判对（含弯引号／全角括号）');
    ok(lax.wrong === 'no', '乱写的答案仍然判错');
  }

  await page.click('#dScoreBtn'); await page.waitForTimeout(500);
  const sc = (await page.textContent('#dScoreOut')).trim();
  ok(/^得分 \d+ \/ \d+（\d+%）$/.test(sc), '「得分」按钮给出分数：' + sc);
  ok(await page.locator('#dList .dmk.ok, #dList .dmk.no').count() === 0,
     '「得分」不留下批改痕迹（与「批改」分开）');

  console.log('\n【五】答案全部显示（可还原自己的作答）');
  await page.click('#dShowAllBtn'); await page.waitForTimeout(400);
  const rev = await page.evaluate(() => {
    const ins = Array.from(document.querySelectorAll('#dList .dblank'));
    const p0 = D.items[+ins[0].dataset.i].parts[0];
    return { n: ins.length, filled: ins.filter(x => x.value).length,
             match: ins[0].value === p0.a, ro: ins[0].readOnly, mine: D.ans[+ins[0].dataset.i][0] };
  });
  ok(rev.n === rev.filled && rev.match, `答案全部显示（${rev.filled}/${rev.n} 已填）`);
  ok(rev.ro, '显示答案时输入框只读');
  await page.screenshot({ path: path.join(OUT, '22-默写答案全显.png') });
  await page.click('#dShowAllBtn'); await page.waitForTimeout(300);
  const back = await page.evaluate(() => {
    const inp = document.querySelector('#dList .dblank');
    return { v: inp.value, mine: D.ans[+inp.dataset.i][0], ro: inp.readOnly };
  });
  ok(back.v === back.mine && !back.ro, `收起答案后还原自己写的内容（“${back.v}”）`);

  console.log('\n【六】听写');
  await page.click('#dC2EBtn'); await page.waitForTimeout(200);
  await page.click('#dPer button[data-p="5"]'); await page.waitForTimeout(200);
  await page.click('#dListenBtn'); await page.waitForTimeout(1400);
  const ls = await page.evaluate(() => ({
    mode: D.mode, n: D.items.length, kind: D.items[0].kind, playing: D.playing,
    gap: D.gap, bar: document.querySelector('#dGapBar').style.display,
    snd: document.querySelectorAll('#dList .dsnd').length,
    labs: document.querySelectorAll('#dList .dlab').length,
  }));
  ok(ls.mode === 'listen' && ls.kind === 'L', '点「听写」生成听写题');
  ok(ls.n === st.nSel, `听写题数 = 默写词数（${ls.n}）`);
  ok(ls.snd === Math.min(5, ls.n) && ls.labs === 0, '听写每题只有一个 🔊，不显示汉语提示');
  ok(ls.gap === 10, `单词间隔默认 10 秒（实际 ${ls.gap}）`);
  ok(ls.bar !== 'none', '听写模式下显示间隔调节条');
  ok(ls.playing, '点「听写」后自动开始播放');
  await page.screenshot({ path: path.join(OUT, '23-默写听写.png') });
  await page.evaluate(() => dSetGap(4)); await page.waitForTimeout(200);
  ok(await page.evaluate(() => D.gap) === 4 && (await page.textContent('#dGapVal')) === '4',
     '间隔条可调（改为 4 秒）');
  await page.evaluate(() => dStop()); await page.waitForTimeout(200);
  ok(!(await page.evaluate(() => D.playing)), '可停止听写');

  console.log('\n【七】换单元重抽 + 无报错');
  await page.selectOption('#unitSel', '1'); await page.waitForTimeout(500);
  const u1 = await page.evaluate(() => ({ unit: state.unit, n: D.items.length, all: D.items.every(x => x.u === 1) }));
  ok(u1.all && u1.n === st.nSel, `切到 Unit 2 后整套题都来自该单元（${u1.n} 题）`);
  await page.selectOption('#unitSel', '-1'); await page.waitForTimeout(500);
  ok(await page.evaluate(() => D.items.length) > 0, '切回「全部单元」正常抽题');

  await page.selectOption('#unitSel', '6'); await page.waitForTimeout(500);
  const u7 = await page.evaluate(() => ({
    all: D.items.every(x => x.u === 6), n: D.items.length, unit: state.unit,
    ph: PH.filter(p => p.u === 6).map(p => p.w),
    pool: buildPools().ph.filter(p => p.u === 6).length,
    badB: D.items.filter(x => x.kind === 'B').filter(x => {
      const book = new Set(PH.map(p => p.u + '|' + String(p.w).toLowerCase()));
      return !book.has('6|' + String(x.parts[0].a).toLowerCase());
    }).length,
  }));
  ok(u7.all && u7.n === st.nSel,
     `切到「选择性必修·第一册 Unit 4」后整套题都来自该单元（${u7.n} 题，state.unit=${u7.unit}）`);
  console.log('     Unit 4 教材短语：' + u7.ph.join(' / '));
  ok(u7.pool === 4, 'Unit 4 短语池 = 教材词汇表原 4 条（' + u7.pool + '）');
  ok(u7.badB === 0, 'Unit 4 的短语题答案仍严格取自教材词汇表（越界 ' + u7.badB + ' 条）');
  await page.selectOption('#unitSel', '-1'); await page.waitForTimeout(400);

  console.log('\n【八】教材短语全量回归（逐单元渲染 + 自批）');
  const all = await page.evaluate(() => {
    const keepU = state.unit, keepItems = D.items, keepAns = D.ans, keepPer = D.per;
    const bad = [], fail = [];
    [...new Set(PH.map(p => p.u))].forEach(u => {
      const bs = buildPools().ph.filter(x => x.u === u);
      bs.forEach(b => {
        D.items = [b]; D.ans = [[b.parts[0].a]]; D.per = 1; D.page = 0; D.showAll = false;
        renderDict();
        const inp = document.querySelector('#dList .dblank');
        if (!inp) { bad.push(b.parts[0].a); return; }                 // 没能渲染出空格
        dCalc();
        if (D.mark[0][0] !== 'ok') fail.push(b.parts[0].a);            // 填原形却判错
        if (!String(b.parts[0].z || '').trim()) bad.push(b.parts[0].a + '(无汉语)');
      });
    });
    D.items = keepItems; D.ans = keepAns; D.per = keepPer; D.page = 0; renderDict();
    state.unit = keepU;
    return { total: PH.length, bad, fail };
  });
  console.log(`     共 ${all.total} 条教材短语逐条出题并自批`);
  ok(all.bad.length === 0, '每条短语都能渲染成 1 个空的题目（异常 ' + all.bad.length + ' 条' + (all.bad.length ? '：' + all.bad.join(',') : '') + '）');
  ok(all.fail.length === 0, '按课本原形作答全部判对（误判 ' + all.fail.length + ' 条' + (all.fail.length ? '：' + all.fail.join(',') : '') + '）');

  console.log('\n【九】新增单元（选择性必修·第一册 Unit 4）词条完整性');
  const u4 = await page.evaluate(() => {
    const u = ENTRIES.filter(e => e.u === 6);
    const noSents = u.filter(e => !e.sents.length);
    const noPhs = u.filter(e => !e.phs.length);
    const badHtml = [];
    [...noSents, ...noPhs].forEach(e => {
      const html = renderCard(e);
      const hasEmptyPh = /<div class="sech">短语<\/div>\s*<\/div>/.test(html.replace(/\n/g, ''));
      const hasEmptySent = /<div class="sech">填空<\/div>\s*<\/div>/.test(html.replace(/\n/g, ''));
      if (hasEmptyPh || hasEmptySent) badHtml.push(e.word);
    });
    const wl = WL[6] || [];
    return {
      n: u.length, wlN: wl.length,
      noIpa: u.filter(e => !e.ipa && !/\s/.test(e.word)).map(e => e.word),   // 短语词条教材本就不注音
      noHzh: u.filter(e => !e.hzh).map(e => e.word),
      noSents: noSents.map(e => e.word), noPhs: noPhs.length, badHtml,
      wfN: u.filter(e => e.wf && e.wf.length).length,
      sents: u.reduce((a, e) => a + e.sents.length, 0),
      phs: u.reduce((a, e) => a + e.phs.length, 0),
      // 音源二选一：外链 audio_w/u6_*.mp3（普通版）或 data URI（单文件版内嵌）
      audioMissing: wl.filter(it => {
        const f = String(it.f || '');
        return !f.includes('u6_') && !f.startsWith('data:audio');
      }).map(it => it.w),
    };
  });
  console.log(`     Unit 4：词条 ${u4.n}（词汇表 ${u4.wlN}）／短语行 ${u4.phs}／例句 ${u4.sents}／有词形变化 ${u4.wfN}`);
  console.log(`     教材词汇表里有、例句文档未覆盖的词条（只显示释义）：${u4.noSents.join('、')}`);
  ok(u4.n === 74 && u4.wlN === 74, 'Unit 4 词条数 = 教材词汇表 74 条（全解/默写不丢词）');
  ok(u4.noIpa.length === 0, 'Unit 4 音标齐全（缺 ' + u4.noIpa.length + '）');
  ok(u4.noHzh.length === 0, 'Unit 4 释义齐全（缺 ' + u4.noHzh.length + '）');
  ok(u4.noSents.length === 16 && u4.badHtml.length === 0,
     '没有例句/短语的词条不显示空白栏（该 16 条：8 条例句文档未做 + 8 条教材词汇表补入）');
  ok(u4.audioMissing.length === 0, 'Unit 4 领读音轨齐备（u6_*.mp3）');

  ok(errs.length === 0, '页面无 JS 报错' + (errs.length ? '：' + errs.join(' | ') : ''));

  await b.close();
  console.log('\nFAIL ' + fails.length + (fails.length ? ':\n   ' + fails.join('\n   ') : ''));
  console.log('WARN ' + warns.length + (warns.length ? ':\n   ' + warns.join('\n   ') : ''));
})().catch(e => { console.error('CRASH', e); process.exit(1); });
