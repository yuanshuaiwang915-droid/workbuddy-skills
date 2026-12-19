#!/usr/bin/env node
/*
 * 从课件 HTML 的 const E=[...] 里抽取「六、全文」要朗读的文本 → texts.json
 * 用法: node extract_texts.js <课件.html> [输出目录=/tmp/cw_audio2]
 * 产出: <outdir>/texts.json  每条 {key,n,t1,t2,text}
 *   key = p01 / p02 …（篇号 2 位），t1 = 提示句1+P1 成句（男声），t2 = 提示句2+P2 成句（女声）
 */
const fs = require('fs');
const file = process.argv[2];
if (!file) { console.error('用法: node extract_texts.js <课件.html> [输出目录]'); process.exit(1); }
const outdir = process.argv[3] || '/tmp/cw_audio2';
fs.mkdirSync(outdir, { recursive: true });
const s = fs.readFileSync(file, 'utf8');
const i = s.indexOf('const E=['); const j = s.indexOf('\n];', i);
if (i < 0 || j < 0) { console.error('未找到 const E=[...]'); process.exit(1); }
const E = eval(s.slice(i + 8, j + 2));
const out = E.map((e, ix) => {
  const n = String(ix + 1).padStart(2, '0');
  const t1 = e.h1.replace(/[《》]/g, '').trim() + ' ' + e.p[0].d.map(d => d.s.replace(/[《》]/g, '').trim()).join(' ');
  const t2 = e.h2.replace(/[《》]/g, '').trim() + ' ' + e.p[1].d.map(d => d.s.replace(/[《》]/g, '').trim()).join(' ');
  return { key: 'p' + n, n: ix + 1, t1: t1, t2: t2, text: t1 + ' ' + t2 };
});
fs.writeFileSync(outdir + '/texts.json', JSON.stringify(out, null, 1));
console.log('篇数', out.length, '总词数', out.reduce((a, x) => a + x.text.split(/\s+/).length, 0));
