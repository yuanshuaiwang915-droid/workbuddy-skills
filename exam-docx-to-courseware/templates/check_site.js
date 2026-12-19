// 发布前本地校验：首页卡片 + 逐张打开确认可渲染
const fs = require('fs');
const path = require('path');
const { chromium } = require('playwright-core');

const DIR = process.argv[2];
const SHOTDIR = process.argv[3] || require('os').tmpdir();

(async () => {
  const b = await chromium.launch({ headless: true, ...(process.env.PW_CHANNEL ? { channel: process.env.PW_CHANNEL } : {}) });
  const page = await b.newPage({ viewport: { width: 1400, height: 900 } });
  page.setDefaultTimeout(60000);
  const errors = [];
  page.on('pageerror', e => errors.push(String(e).slice(0, 120)));

  const fwd = DIR.replace(/\\/g, '/');
  await page.goto('file:///' + fwd + '/index.html', { waitUntil: 'load' });
  await page.waitForTimeout(600);
  const cards = await page.evaluate(() => {
    const out = [];
    document.querySelectorAll('nav.cards').forEach(nav => {
      const term = nav.previousElementSibling;
      const group = term && term.querySelector ? (term.querySelector('h2') || {}).textContent || '' : '';
      nav.querySelectorAll(':scope > a.card').forEach(a => out.push({
        group: group.trim(),
        href: a.getAttribute('href'),
        date: (a.querySelector('.date') || {}).textContent,
        h3: (a.querySelector('h3') || {}).textContent,
        src: (a.querySelector('.source') || {}).textContent || '',
        tags: [...a.querySelectorAll('.tags b')].map(x => x.textContent).join('/')
      }));
    });
    return out;
  });
  const groups = [...new Set(cards.map(c => c.group))];
  console.log('首页分组=' + JSON.stringify(groups) + ' 卡片总数=' + cards.length);
  cards.forEach((c, i) => console.log('  ' + (i + 1) + '. [' + c.group + '] [' + c.date + '] ' + c.h3 + '  {' + c.tags + '}  → ' + c.href));

  const missing = cards.filter(c => !fs.existsSync(path.join(DIR, decodeURIComponent(c.href))));
  console.log('缺失文件: ' + (missing.length ? JSON.stringify(missing) : '无'));

  for (let i = 0; i < cards.length; i++) {
    const c = cards[i];
    const url = 'file:///' + fwd + '/' + encodeURIComponent(c.href);
    try {
      await page.goto(url, { waitUntil: 'load' });
      await page.waitForTimeout(2500);
      const info = await page.evaluate(() => ({
        title: document.title,
        brand: (document.querySelector('.brand') || {}).textContent || '',
        sections: [...document.querySelectorAll('[id^=section-]')].map(e => e.id),
        shown: [...document.querySelectorAll('[id^=section-]')].filter(e => e.offsetParent).map(e => e.id),
        rail: [...document.querySelectorAll('.rail-group strong')].map(e => e.textContent.trim()),
        interactive: document.querySelectorAll('.qcard').length
      }));
      console.log('  ✓ ' + c.href + ' → 章节 ' + info.sections.length + '(' + info.shown + ') 题卡 ' + info.interactive + ' 板块 ' + JSON.stringify(info.rail));
    } catch (e) {
      console.log('  ✗ ' + c.href + ' → 打开失败: ' + e.message.slice(0, 90));
    }
  }
  console.log('页面错误: ' + (errors.length ? JSON.stringify(errors.slice(0, 3)) : '无'));
  await page.goto('file:///' + fwd + '/index.html', { waitUntil: 'load' });
  await page.waitForTimeout(500);
  await page.screenshot({ path: path.join(SHOTDIR, 'site-index.png'), fullPage: true });
  console.log('截图: ' + path.join(SHOTDIR, 'site-index.png'));
  await b.close();
  console.log('OK');
})();
