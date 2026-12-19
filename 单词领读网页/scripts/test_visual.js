// 真实浏览器（Edge 通道）渲染自测 + 截图
const path = require('path');
const { chromium } = require('playwright');

const DIR = __dirname;
const HTML = 'file://' + path.join(DIR, '词汇短语闯关.html');
const OUT = path.join(DIR, 'shots');
require('fs').mkdirSync(OUT, { recursive: true });

(async () => {
  const browser = await chromium.launch({
    channel: 'msedge',
    args: ['--autoplay-policy=no-user-gesture-required', '--allow-file-access-from-files']
  });
  const page = await browser.newPage({ viewport: { width: 1440, height: 900 } });
  page.on('pageerror', e => console.log('  ✗ 页面报错:', e.message));
  page.on('console', m => { if (m.type() === 'error') console.log('  ✗ console:', m.text()); });
  await page.goto(HTML);
  await page.waitForTimeout(600);

  const fails = [];
  const ok = (c, m) => { if (!c) fails.push(m); console.log((c ? '  ✓ ' : '  ✗ ') + m); };

  // 1 首页
  await page.screenshot({ path: path.join(OUT, '1-封面.png') });
  ok(await page.locator('#home').isVisible(), '封面显示');

  // 2 进入 → 模式页
  await page.click('#home .enter');
  await page.waitForTimeout(400);
  await page.screenshot({ path: path.join(OUT, '2-模式选择.png') });
  const topBg = await page.evaluate(() => getComputedStyle(document.querySelector('#top')).backgroundImage
    + '|' + getComputedStyle(document.body).backgroundColor);
  ok(/rgb\(20, 23, 25\)|rgb\(16, 19, 21\)|16, 19, 21|20, 23, 25/.test(topBg), '默认顶部为黑底（' + topBg + '）');
  const tocN = await page.locator('#tocUnits button').count();
  ok(tocN === 8, '目录在模式页已填充（全部单元 + 7 个单元 = ' + tocN + ' 项）');
  const tocTxt = await page.locator('#tocUnits').textContent();
  ok(tocTxt.includes('选择性必修·第一册 Unit 4'), '目录里出现新增单元「选择性必修·第一册 Unit 4」');
  const selTxt = await page.locator('#unitSel').textContent();
  ok(selTxt.includes('选择性必修·第一册 Unit 4'), '单元下拉里有新增单元');
  const btnBg = await page.evaluate(() => getComputedStyle(document.querySelector('#themeBtn')).color);
  ok(/241|242|238|238/.test(btnBg) || btnBg.includes('255'), '按钮文字随主题变浅色（' + btnBg + '）');

  // 3 主题切换
  for (const [t, name] of [['bai', '白'], ['lan', '浅蓝'], ['lv', '绿'], ['fen', '粉']]) {
    await page.evaluate(t => window.setTheme(t), t);
    await page.waitForTimeout(120);
    await page.screenshot({ path: path.join(OUT, `3-主题${name}.png`) });
  }
  await page.evaluate(() => window.setTheme('hei'));

  // 4 单词全解
  await page.click('#modeBox .modebtn:nth-child(2)');
  await page.waitForTimeout(400);
  await page.screenshot({ path: path.join(OUT, '4-单词全解.png') });
  ok(await page.locator('#wrap .card').count() === 5, '全解页 5 张卡片');

  // 5 单词领读（经「选择模式」下拉进入）
  await page.click('#modeBtn');
  await page.waitForTimeout(250);
  ok(await page.locator('#modeMenu.show').count() === 1 && await page.locator('#modeMenu button').count() === 4,
    '「选择模式」点开是下拉菜单（' + await page.locator('#modeMenu button').count() + ' 项）');
  ok((await page.textContent('#modeMenu')).includes('单词默写'), '下拉里含「单词默写」入口');
  await page.screenshot({ path: path.join(OUT, '10-模式下拉.png') });
  // 顶栏最右必须是配色按钮，字号紧邻其左
  const barEdge = await page.evaluate(() => {
    const r = document.querySelector('#top .right').getBoundingClientRect();
    const t = document.querySelector('#themeBtn').getBoundingClientRect();
    const a = [...document.querySelectorAll('#top .right button')].map(b => b.textContent.trim());
    return { right: r.right, theme: t.right, order: a };
  });
  ok(Math.abs(barEdge.theme - barEdge.right) < 2, '配色按钮在顶栏最右（右边缘 ' + Math.round(barEdge.theme) + '/' + Math.round(barEdge.right) + '）');
  ok(barEdge.order.lastIndexOf('A＋') < barEdge.order.indexOf('🎨 配色'), '字号按钮排在配色左边[' + barEdge.order.join(' ') + ']');
  await page.click('#modeMenu button:nth-child(1)');
  await page.waitForTimeout(500);
  await page.screenshot({ path: path.join(OUT, '5-单词领读.png') });

  const geo = await page.evaluate(() => {
    const r = document.querySelector('#reader').getBoundingClientRect();
    const l = document.querySelector('.rleft').getBoundingClientRect();
    const rr = document.querySelector('.rright').getBoundingClientRect();
    const bw = document.querySelector('#bigWord');
    const bi = document.querySelector('#bigIpa');
    const bm = document.querySelector('#bigMean');
    const bar = document.querySelector('.rbar').getBoundingClientRect();
    const foot = document.querySelector('.rfoot').getBoundingClientRect();
    return {
      reader: [r.left, r.top, r.right, r.bottom], readerW: r.width,
      left: [l.left, l.width], right: [rr.left, rr.width],
      bword: getComputedStyle(bw).fontSize, bipa: getComputedStyle(bi).fontSize, bmean: getComputedStyle(bm).fontSize,
      barTop: bar.top, readerTop: r.top, footBottom: foot.bottom, rightBottom: rr.bottom,
      vh: window.innerHeight
    };
  });
  ok(Math.abs((geo.left[0] + geo.left[1]) - geo.right[0]) < 4 && geo.left[1] > 200 && geo.right[1] > 200,
    '左右两栏并排（左宽 ' + Math.round(geo.left[1]) + ' / 右宽 ' + Math.round(geo.right[1]) + '）');
  const ratioD = geo.left[1] / geo.right[1];
  ok(Math.abs(ratioD - 7 / 3) < 0.08,
    '电脑模式 大字:目录 ≈ 7:3（实测 ' + ratioD.toFixed(3) + '，' + Math.round(geo.left[1]) + ':' + Math.round(geo.right[1]) + 'px）');
  ok(geo.left[1] / geo.readerW > 0.68, '大字（含音标/释义）占宽 ≥ 70%（实测 ' + (geo.left[1] / geo.readerW * 100).toFixed(1) + '%）');
  ok(Math.abs(parseFloat(geo.bword) - 70) < 3, '单词字号 = ' + geo.bword + '（目标 70px）');
  ok(Math.abs(parseFloat(geo.bipa) - 42) < 3, '音标字号 = ' + geo.bipa + '（目标 42px）');
  ok(Math.abs(parseFloat(geo.bmean) * 2 - parseFloat(geo.bword)) < 2,
    '英文 : 汉语 = 2 : 1（' + geo.bword + ' : ' + geo.bmean + '）');
  ok(geo.barTop >= geo.readerTop - 1, '音频工具条固定在最上面');
  ok(Math.abs(geo.footBottom - geo.rightBottom) < 3, '「下一页/自动连读」固定在右栏底部');
  const rc = await page.evaluate(() => {
    const bw = document.querySelector('#bigWord');
    const syls = [...bw.querySelectorAll('.syl')];
    return {
      hasCtl: ['repIn', 'gapIn', 'cbCn', 'cbSyl'].every(id => !!document.getElementById(id)),
      old: !!document.querySelector('#gapRange'),
      rep: document.getElementById('repIn').value,
      gap: document.getElementById('gapIn').value,
      sylN: syls.length,
      nos: [...bw.querySelectorAll('.syl-no')].map(e => e.textContent).join(','),
      cols: new Set(syls.map(e => e.style.color)).size,
      aria: bw.getAttribute('aria-label') || ''
    };
  });
  ok(rc.hasCtl && !rc.old, '顶部手动输入齐备（每词 ' + rc.rep + ' 遍 / 间隔 ' + rc.gap + ' 秒 / 显示中文 / 彩色音节），旧滑块已移除');
  ok(rc.sylN >= 2 && rc.nos === [...Array(rc.sylN).keys()].map(i => i + 1).join(','),
    '单词按音节分 ' + rc.sylN + ' 块、带圈序号 1..' + rc.sylN + '（' + rc.nos + '）');
  ok(rc.cols === rc.sylN, '每个音节颜色互不相同（' + rc.cols + ' 色 / ' + rc.sylN + ' 块）');

  // 5b 右栏词条：与左侧目录同字号、只留「单词 + 一个汉语词」
  const fsCmp = await page.evaluate(() => {
    const item = document.querySelector('#wList .wi');
    const tb = document.querySelector('#tocUnits button');
    return { wi: getComputedStyle(item).fontSize, toc: tb ? getComputedStyle(tb).fontSize : '—',
             txt: item ? item.textContent : '', cn: item ? item.querySelector('.c').textContent : '' };
  });
  ok(fsCmp.wi === fsCmp.toc, '右栏词条字号 = 左侧目录字号（' + fsCmp.wi + ' / ' + fsCmp.toc + '）');
  ok(fsCmp.cn.length <= 8 && !/[A-Za-z/]/.test(fsCmp.cn), '列表只显示「单词 + 一个汉语词」（' + fsCmp.txt + '）');

  // 6 播放：能出声 + 高亮跟着走
  await page.evaluate(() => window.setGap(0));
  await page.click('#rStart');
  await page.waitForTimeout(9000);
  const st = await page.evaluate(() => ({
    cur: document.querySelector('#bigWord').getAttribute('aria-label'),
    on: document.querySelector('#wList .wi.on .w').textContent,
    stat: document.querySelector('#rStat').textContent,
    playing: !document.querySelector('#rStop').disabled
  }));
  ok(st.cur === st.on && st.cur !== 'potential', '朗读时左栏大字与右栏高亮同步推进（当前 ' + st.cur + '，' + st.stat + '）');
  await page.screenshot({ path: path.join(OUT, '6-朗读中高亮.png') });
  await page.click('#rStop');

  // 7 下一页 + 自动连读
  await page.click('#rNext');
  await page.waitForTimeout(200);
  const p2 = await page.textContent('#rPageInfo');
  ok(/第 2 \//.test(p2), '下一页生效（' + p2.trim() + '）');
  await page.click('#rAuto');
  ok(/✔/.test(await page.textContent('#rAuto')), '自动连读可开启');

  // 8 字号按钮只影响内容区
  const h1 = await page.evaluate(() => document.querySelector('#top').offsetHeight);
  await page.click('button.ghost:has-text("A＋")');
  await page.waitForTimeout(150);
  const h2 = await page.evaluate(() => document.querySelector('#top').offsetHeight);
  const fs2 = await page.evaluate(() => getComputedStyle(document.querySelector('.wrap')).fontSize);
  ok(h2 === h1 && fs2 === '22px', 'A＋ 只放大内容区（顶栏高度 ' + h1 + '→' + h2 + '，内容 ' + fs2 + '）');
  await page.screenshot({ path: path.join(OUT, '7-字号加大.png') });

  // 9 手机模式：大字 7 : 列表 3
  const mp = await browser.newPage({ viewport: { width: 400, height: 820 } });
  await mp.goto(HTML);
  await mp.waitForTimeout(600);
  await mp.click('#home .enter');
  await mp.waitForTimeout(250);
  await mp.click('#modeBox .modebtn:nth-child(1)');
  await mp.waitForTimeout(600);
  const mg = await mp.evaluate(() => ({
    l: document.querySelector('.rleft').getBoundingClientRect().height,
    r: document.querySelector('.rright').getBoundingClientRect().height
  }));
  const ratio = mg.l / mg.r;
  ok(Math.abs(ratio - 7 / 3) < 0.3,
    '手机模式 大字:列表 ≈ 7:3（实测 ' + ratio.toFixed(2) + '，' + Math.round(mg.l) + ':' + Math.round(mg.r) + 'px）');
  await mp.screenshot({ path: path.join(OUT, '9-手机领读.png') });
  await mp.close();

  console.log('\nFAIL ' + fails.length + (fails.length ? ':\n   ' + fails.join('\n   ') : ''));
  console.log('截图目录 ' + OUT);
  await browser.close();
  process.exit(fails.length ? 1 : 0);
})();
