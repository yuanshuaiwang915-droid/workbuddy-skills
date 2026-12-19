// 模板 JS 冒烟测试：用最小 DOM 跑一遍全部交互，确认不抛错。
// 用法：node _smoke.js <页面.html>
// 需要 node（仅开发期自测用，交付讲评页不需要）。
const fs = require('fs');
const html = fs.readFileSync(process.argv[2], 'utf8');
const js = html.match(/<script(?![^>]*src)[^>]*>([\s\S]*?)<\/script>/)[1];

let errors = [];
class El {
  constructor(tag) {
    this.tagName = String(tag).toUpperCase();
    this.children = []; this.attrs = {}; this.dataset = {};
    this.style = {}; this._text = null; this.className = '';
    this.listeners = {}; this.hidden = false; this.checked = false;
    this._cls = {};
    this.scrollIntoView = () => {};
  }
  get textContent() {
    return this._text != null ? this._text : this.children.map(c => c.textContent).join('');
  }
  set textContent(v) { this._text = v; this.children = []; }
  get innerHTML() { return this._raw || this.textContent; }
  set innerHTML(v) { this._raw = v; this._text = null; this.children = []; }
  append(...n) { this.children.push(...n); return this; }
  replaceChildren(...n) { this.children = [...n]; this._text = null; return this; }
  setAttribute(k, v) { this.attrs[k] = v; }
  getAttribute(k) { return this.attrs[k]; }
  addEventListener(e, f) { (this.listeners[e] = this.listeners[e] || []).push(f); }
  click() { (this.listeners.click || []).forEach(f => f({ target: this, stopPropagation(){} })); }
  get classList() {
    const s = this;
    return {
      add: c => { s._cls[c] = true; },
      remove: c => { delete s._cls[c]; },
      contains: c => !!s._cls[c],
      toggle: (c, on) => { if (on === undefined) { s._cls[c] = !s._cls[c]; } else { s._cls[c] = on; } },
    };
  }
  querySelectorAll(sel) {
    const out = [];
    const walk = n => { n.children.forEach(c => { out.push(c); walk(c); }); };
    walk(this);
    const parts = sel.split(',').map(x => x.trim());
    return out.filter(e => parts.some(p => {
      if (p.startsWith('.')) return e.className.split(/\s+/).includes(p.slice(1));
      if (p.startsWith('#')) return e.attrs.id === p.slice(1);
      return e.tagName === p.toUpperCase();
    }));
  }
  querySelector(sel) { return this.querySelectorAll(sel)[0] || null; }
  cloneNode() {
    const c = new El(this.tagName);
    c.className = this.className; c._text = this._text; c.children = [...this.children];
    return c;
  }
  remove() {}
}

const ids = ['nav','walkBtn','allBtn','fsUp','fsDn','clueBtn','sentPanel','spEn','spTip',
             'gradeBtn','quizAllBtn','quizResetBtn','score','bspanel','bsAll',
             'act1','act2','act3','act4','act5','act6','mB'];
const N = {};
ids.forEach(i => { N[i] = new El('div'); N[i].attrs.id = i; });

// 造几个带 class 的元素
function mk(cls, ds) { const e = new El('span'); e.className = cls; Object.assign(e.dataset, ds || {}); return e; }
const root = new El('body');
root.append(mk('reveal-btn', { target: 'idea1' }));
root.append(mk('ans'));
root.append(mk('clue'));
root.append(mk('quiz-item'));
root.append(mk('tab', { tab: 't1' }));
root.append(mk('tabpane'));
root.append(mk('mtab', { mp: 'mA' }));
root.append(mk('mpane'));
root.append(mk('check', { ck: '1' }));
root.append(mk('blank', { ans: 'fed' }));
root.append(mk('bs', { bs: 'b1' }));
N.sentPanel.append(mk('sent'));
ids.forEach(i => root.append(N[i]));

const document = {
  getElementById: i => N[i] || null,
  createElement: t => new El(t),
  createTextNode: t => { const e = new El('#text'); e._text = t; return e; },
  querySelectorAll: s => root.querySelectorAll(s),
  querySelector: s => root.querySelector(s),
  body: root,
  documentElement: new El('html'),
  addEventListener: () => {},
};
const window = { addEventListener: () => {}, scrollY: 0 };
const localStorage = { getItem: () => null, setItem: () => {} };

try {
  new Function('document', 'window', 'localStorage', js)(document, window, localStorage);
  console.log('  脚本初始化：无异常');
} catch (e) {
  errors.push('初始化抛错：' + e.message);
}

// 逐个触发交互
const acts = [
  ['揭示按钮', () => root.querySelectorAll('.reveal-btn')[0].click()],
  ['全部答案', () => N.allBtn.click()],
  ['线索标注', () => N.clueBtn.click()],
  ['逐幕讲解', () => N.walkBtn.click()],
  ['字号放大', () => N.fsUp.click()],
  ['字号缩小', () => N.fsDn.click()],
  ['结尾 tab', () => root.querySelectorAll('.tab')[0].click()],
  ['一题两写 tab', () => root.querySelectorAll('.mtab')[0].click()],
  ['判分', () => N.gradeBtn.click()],
  ['显示全部答案(挖空)', () => N.quizAllBtn.click()],
  ['清空重做', () => N.quizResetBtn.click()],
  ['积木块溯源', () => root.querySelectorAll('.bs')[0].click()],
  ['显示全部溯源', () => N.bsAll.click()],
  ['自查勾选', () => { const c = root.querySelectorAll('.check')[0]; c.click(); }],
];
for (const [name, fn] of acts) {
  try { fn(); console.log('  ' + name + '：无异常'); }
  catch (e) { errors.push(name + ' 抛错：' + e.message); }
}

console.log('');
if (errors.length) {
  console.log('  !! ' + errors.length + ' 个问题：');
  errors.forEach(e => console.log('     ' + e));
  process.exit(1);
} else {
  console.log('  全部 ' + acts.length + ' 项交互无异常');
}
