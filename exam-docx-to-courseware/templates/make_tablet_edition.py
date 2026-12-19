# -*- coding: utf-8 -*-
"""
限时训练5 讲评课件 · 平板 / App 内置浏览器适配补丁（TABLET-FIX v2）

背景（诊断依据见 browser/probe_*.json）：
  v1（2026-09-26 第一轮，用户报「题目切换没反应」）：
    1. 模板把所有宽度下的 `.question-numbers`（题号按钮行）都设成 display:none!important，
       阅读节里「题目切换」只剩一个原生 <select> 下拉。微信 / QQ / X5 等 App 内置浏览器里，
       原生下拉常出现「点了不弹」或「选了不触发 change」。
    2. `activateSection` 内部调用 `setNav(false)`；而 setNav 在 matchMedia('(max-width:800px)')
       命中时会把 #nav 的 mobile-open 拿掉 → 平板竖屏下每切一次篇目/板块，目录抽屉就自己合上。
    3. 页面有 `addEventListener('resize',()=>setNav(false))` → 旋转屏幕、iOS 地址栏收合、
       原生选择器弹出都会让抽屉在操作中途消失。

  v2（2026-09-26 第二轮，用户报「阅读 A 内部小题能切，但不能切到 BCD / 七选五」，
      机型三星 SM-P200 = 1920x1200 / DPR2.4 → 横屏 CSS 宽度恰好 800px）：
    4. 「切篇目 / 切板块」原本只有两条路：① 打开目录抽屉（窄屏是抽屉，靠 #chapterMenu 按钮），
       ② 点抽屉里的原生 <select>（#railSection）。这两步在 Android WebView 上最不可靠 ——
       而 v1 恢复的题号按钮是纯 DOM 按钮，所以「A 篇内部小题」能切、跨篇目不能切，
       现象完全对得上。修法：把左栏内容镜像成一行 DOM 按钮，放进顶部常驻栏，窄屏直接可点。

补丁做四件事：
  A. 恢复题号按钮（纯 DOM 按钮，任何内核都能点）+ 加大触控尺寸；
  B. 窄屏下切换后 / resize 后不再把抽屉关掉；
  C. 旧内核垫片；
  D. 顶部快捷「板块 / 篇目」按钮行（<=1150px 显示），不依赖抽屉与原生下拉。

用法：
  python make_tablet_edition.py apply  <html...>     打补丁（幂等）
  python make_tablet_edition.py revert <html...>     移除补丁
  python make_tablet_edition.py check  <html...>     仅检查状态
"""
import sys, os, re, json, hashlib, shutil, io, datetime

BEGIN = "<!-- ===== TABLET-FIX BEGIN：平板 / App 内置浏览器适配（整段删除即可还原模板原版） ===== -->"
END = "<!-- ===== TABLET-FIX END ===== -->"
MARK = "__tabletFixApplied"
# 兼容 v1 与 v2 两种标记文案
PATCH_RE = re.compile(r"<!-- ===== TABLET-FIX[^>]*?BEGIN[\s\S]*?TABLET-FIX[^>]*?END ===== -->")

PATCH = r"""""" + BEGIN + r"""
<style id="tabletFixStyle">
/* A. 恢复题号按钮行：让「题目切换」不再只依赖原生 <select>
      （App 内置浏览器里原生下拉容易点了不弹 / 选了不触发 change） */
.question-nav .question-numbers{display:flex!important;flex-wrap:wrap;gap:8px;align-items:center}
.question-nav .question-numbers button{
  min-width:46px;min-height:44px;padding:0 13px;font-size:17px;font-weight:700;line-height:1;
  border-radius:10px;cursor:pointer;touch-action:manipulation;
  -webkit-tap-highlight-color:rgba(0,0,0,.10);-webkit-appearance:none;appearance:none}
@media(max-width:800px){
  .question-nav .question-numbers{gap:6px}
  .question-nav .question-numbers button{min-width:42px;min-height:42px;font-size:16px;padding:0 10px}
}

/* D. 「板块 / 篇目」DOM 按钮，替代原生下拉。
      参考可用页 0914限时4嘉兴八校期中.html（旧版模板）：它有一条 #chapterBar「章节条」
      —— 工具栏下方一整行纯 DOM 按钮，并把左栏整个停用
      （#chapterMenu,#nav,#navBackdrop{display:none!important}）。学生在平板上一直能用。
      新版模板删掉了章节条、改成「左栏 + 原生下拉」，于是平板失效。这里把章节条加回来：
      D1 左栏（#nav）内、#railSection 下方补一行篇目按钮（801—1150px 左栏是常驻右列的兜底）；
      D2 #tfixQuickSwitch「板块 + 篇目」按钮行：
         >800px —— 作为 #bar 之后的独立一行（此时 #bar 是 static，且 801—1150 区间
                   #bar 是 height:54px!important 不换行，只能放外面）；
         <=800px —— 移进 #bar 内（此时 #bar 是 sticky+auto 高），滚动时一直可见。 */
/* D2 基础样式（>800px：独立一行，右边让出固定左栏宽度，避免被压在栏下面） */
#tfixQuickSwitch{
  display:flex;flex-wrap:wrap;align-items:center;gap:8px;box-sizing:border-box;
  padding:9px 24px;background:var(--paper);border-bottom:1px solid var(--line)}
@media(min-width:801px){#tfixQuickSwitch{margin-right:var(--rail-width)}}
#tfixQuickSwitch .tfix-cap{font-size:12px;font-weight:700;color:var(--muted);letter-spacing:.5px}
#tfixQuickSwitch .tfix-sep{width:1px;height:20px;background:var(--line);margin:0 3px}
#tfixQuickSwitch button{
  min-height:36px;padding:0 13px;font-size:14px;font-weight:600;line-height:1;
  border:1px solid var(--line);border-radius:8px;background:var(--surface);
  color:var(--text);cursor:pointer;touch-action:manipulation;
  -webkit-tap-highlight-color:rgba(0,0,0,.10);-webkit-appearance:none;appearance:none}
#tfixQuickSwitch button[aria-current=true]{background:var(--accent);border-color:var(--accent);color:#fff;font-weight:800}

/* D2 在 <=800px 时移进 sticky 顶栏，占满一行 */
@media(max-width:800px){
  #tfixQuickSwitch{
    flex-basis:100%;order:99;margin:6px 0 0;padding:6px 0 0;gap:6px;
    background:transparent;border-bottom:0;border-top:1px solid var(--line)}
  #tfixQuickSwitch button{min-height:34px;padding:0 11px}
}

.tfix-railsecs{display:flex;flex-wrap:wrap;gap:6px;margin:9px 0 3px}
@media(max-width:800px){.tfix-railsecs{flex-wrap:nowrap;overflow-x:auto;overflow-y:hidden;-webkit-overflow-scrolling:touch}}
.tfix-railsecs button{
  flex:1 1 auto;min-height:34px;padding:0 10px;font-size:14px;font-weight:700;line-height:1;
  border:1px solid var(--line);border-radius:9px;background:transparent;color:var(--ink);
  cursor:pointer;touch-action:manipulation;
  -webkit-tap-highlight-color:rgba(0,0,0,.10);-webkit-appearance:none;appearance:none}
.tfix-railsecs button[aria-current=true]{background:var(--accent-soft);border-color:var(--accent);font-weight:800}
/* 打印时两处新增控件都不出现 */
@media print{
  .question-nav .question-numbers{display:none!important}
  #tfixQuickSwitch{display:none!important}
  .tfix-railsecs{display:none!important}
}
</style>
<script id="tabletFixScript">
(function(){
if(window.__tabletFixApplied)return;window.__tabletFixApplied=true;

/* 1) 旧内核垫片（已支持则完全不改动原方法） */
try{
  if(!Array.prototype.at)Object.defineProperty(Array.prototype,'at',{value:function(n){n=Math.trunc(n)||0;if(n<0)n+=this.length;return this[n];},writable:true,configurable:true});
  if(!String.prototype.replaceAll)String.prototype.replaceAll=function(a,b){return this.split(a).join(b);};
  if(!Object.hasOwn)Object.hasOwn=function(o,k){return Object.prototype.hasOwnProperty.call(o,k);};
  if(!Object.fromEntries)Object.fromEntries=function(it){var o={},i;for(i of it)o[i[0]]=i[1];return o;};
  if(window.HTMLDialogElement&&!HTMLDialogElement.prototype.showModal){
    HTMLDialogElement.prototype.showModal=function(){this.setAttribute('open','');this.style.display='block';};
    HTMLDialogElement.prototype.close=function(){this.removeAttribute('open');this.style.display='';};
  }
}catch(e){}

/* 2) 窄屏（<=800px，平板竖屏）下，目录抽屉「只由用户主动关闭」。
      背景：模板在两处程序化关闭抽屉 —— ① activateSection 内部的 setNav(false)，
      ② addEventListener('resize',()=>setNav(false))（旋转屏幕 / iOS 地址栏收合 /
      原生选择器弹出都会触发）。两者在平板上都会让导航在操作中途消失。
      做法：拦截 setNav(false)，只放行用户主动关闭的三个入口（关闭按钮 / 遮罩 / Esc）。 */
var mq=window.matchMedia('(max-width:800px)');
function isNarrow(){return mq.matches;}
function navIsOpen(){var n=document.querySelector('#nav');return !!(n&&n.classList.contains('mobile-open'));}
try{
  var allowClose=false;
  document.addEventListener('click',function(e){
    try{
      var t=e.target;
      if(t&&t.closest&&(t.closest('[data-fusion=close-nav]')||t.closest('#navBackdrop')))allowClose=true;
    }catch(err){}
  },true);
  document.addEventListener('keydown',function(e){if(e.key==='Escape')allowClose=true;},true);

  if(typeof window.setNav==='function'){
    var origNav=window.setNav;
    window.setNav=function(open){
      /* 仅在「窄屏 + 确实是关闭 + 抽屉当前是打开状态」时拦截，
         保证首次加载时 setNav(false) 仍能正常初始化 aria-hidden */
      if(isNarrow()&&!open&&navIsOpen()){
        if(!allowClose)return;    /* 程序化关闭（切换章节 / resize）：忽略 */
        allowClose=false;         /* 用户主动关闭：放行并复位 */
      }
      return origNav.apply(this,arguments);
    };
  }
}catch(e){}

/* 3) 「板块 / 篇目」切换条（纯 DOM 按钮，全部宽度可见）。
      参考可用页 0914限时4嘉兴八校期中.html 的 #chapterBar「章节条」——工具栏下方一整行
      DOM 按钮，学生在平板上一直能用。新版模板删掉了它、改成左栏 + 原生 <select>，平板失效。
      内容由左栏 DOM 派生（.rail-group 为板块按钮、#railSection 的 option 为当前板块篇目），
      不需要读模板内部数据；随左栏每次重渲染自动同步。 */
function tfixEsc(v){return String(v==null?'':v).replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;').replace(/"/g,'&quot;');}
function tfixShort(s){
  s=String(s==null?'':s).trim();
  var m=/^([A-Z])\s*篇/.exec(s); if(m)return m[1]+' 篇';
  var t=s.split('·')[0].trim();
  return t.replace('阅读理解','阅读').replace('完形填空','完形').replace('语法填空','语法').replace('听力理解','听力');
}
/* 放置：<=800px 时 #bar 是 sticky + 自动高度，把切换条塞进 #bar 内部（随顶栏常驻）；
   >800px 时 #bar 是 static 且 801—1150 区间高度锁死 54px，切换条必须放在 #bar 外面。 */
function tfixPlace(){
  try{
    var el=document.getElementById('tfixQuickSwitch'), bar=document.querySelector('#bar');
    if(!el||!bar)return;
    var host=bar.parentNode;
    if(window.matchMedia('(max-width:800px)').matches){
      if(el.parentNode!==bar)bar.appendChild(el);
    }else{
      if(el.parentNode!==host||el.previousElementSibling!==bar)host.insertBefore(el,bar.nextSibling);
    }
  }catch(e){}
}
function tfixSync(){
  try{
    var groups=[].slice.call(document.querySelectorAll('.rail-group'));
    var rs=document.querySelector('#railSection');
    if(!groups.length||!rs)return;

    /* 板块按钮（从 .rail-group 派生）+ 篇目按钮（从 #railSection 的 option 派生） */
    var boardHtml=groups.map(function(g){
      var k=g.getAttribute('data-fusion-kind');
      var lab=g.querySelector('strong');
      var txt=tfixShort(lab?lab.textContent:'');
      return '<button type="button" data-tfix-kind="'+tfixEsc(k)+'"'+(g.getAttribute('aria-current')==='true'?' aria-current="true"':'')+'>'+tfixEsc(txt)+'</button>';
    }).join('');
    var secHtml=[].slice.call(rs.options).map(function(o){
      return '<button type="button" data-tfix-sid="'+tfixEsc(o.value)+'"'+(o.selected?' aria-current="true"':'')+' title="'+tfixEsc(o.textContent)+'">'+tfixEsc(tfixShort(o.textContent))+'</button>';
    }).join('');

    /* D1. 左栏内：#railSection 下方补篇目按钮行（801—1150px 左栏是常驻右列，靠它兜底） */
    var railHost=rs.parentNode;
    if(railHost){
      var row=railHost.querySelector('.tfix-railsecs');
      if(!row){row=document.createElement('div');row.className='tfix-railsecs';row.setAttribute('role','group');row.setAttribute('aria-label','切换篇目 / 章节');}
      if(row.getAttribute('data-sig')!==secHtml){row.innerHTML=secHtml;row.setAttribute('data-sig',secHtml);}
      if(rs.nextSibling!==row)railHost.insertBefore(row,rs.nextSibling);
    }

    /* D2. 切换条：板块 + 篇目（全部宽度可见，位置由 tfixPlace 决定） */
    var strip=document.getElementById('tfixQuickSwitch');
    if(strip){
      var out='<span class="tfix-cap">板块</span>'+boardHtml+'<span class="tfix-sep"></span><span class="tfix-cap">篇目</span>'+secHtml;
      if(strip.getAttribute('data-sig')!==out){strip.innerHTML=out;strip.setAttribute('data-sig',out);}
    }
    tfixPlace();
  }catch(e){}
}
try{
  var bar0=document.querySelector('#bar');
  if(bar0&&!document.getElementById('tfixQuickSwitch')){
    var strip=document.createElement('div');
    strip.id='tfixQuickSwitch';
    strip.setAttribute('role','group');
    strip.setAttribute('aria-label','切换板块与篇目');
    bar0.parentNode.insertBefore(strip,bar0.nextSibling);  // 先入文档，tfixPlace 才能按宽度归位
    tfixPlace();   /* <=800px 塞进 #bar 内；>800px 留在 #bar 之后的独立一行 */
  }
}catch(e){}
try{
  if(typeof window.fusionRail==='function'){var oR=window.fusionRail;window.fusionRail=function(){var r=oR.apply(this,arguments);tfixSync();return r;};}
  if(typeof window.activateSection==='function'){var oA=window.activateSection;window.activateSection=function(){var r=oA.apply(this,arguments);tfixSync();return r;};}
}catch(e){}
tfixSync();
try{
  setTimeout(tfixSync,0);setTimeout(tfixSync,400);
  window.addEventListener('resize',function(){setTimeout(tfixPlace,0);});
  if(window.matchMedia){var _mq=window.matchMedia('(max-width:800px)');var _on=function(){tfixPlace();};if(_mq.addEventListener)_mq.addEventListener('change',_on);else if(_mq.addListener)_mq.addListener(_on);}
}catch(e){}

/* 点击：板块按钮 -> 复用左栏自己的按钮（走模板原有逻辑）；篇目按钮 -> activateSection */
document.addEventListener('click',function(e){
  try{
    var b=e.target&&e.target.closest&&e.target.closest('[data-tfix-kind],[data-tfix-sid]');
    if(!b)return;
    e.preventDefault();
    var k=b.getAttribute('data-tfix-kind');
    if(k){
      var g=document.querySelector('.rail-group[data-fusion-kind="'+k+'"]');
      if(g){g.click();return;}
    }
    var sid=b.getAttribute('data-tfix-sid');
    if(sid&&typeof window.activateSection==='function')window.activateSection(sid);
  }catch(err){}
},true);
})();
</script>
""" + END


def sha(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def read(path):
    # newline='' ：不做换行符归一化，保证 CRLF 原样保留、revert 后能逐字节还原
    with io.open(path, "r", encoding="utf-8", errors="strict", newline="") as f:
        return f.read()


def write(path, s):
    with io.open(path, "w", encoding="utf-8", newline="") as f:
        f.write(s)


def strip_patch(s):
    """移除补丁块。用正则匹配标记，兼容早期 v1 的 BEGIN/END 文案。"""
    m = PATCH_RE.search(s)
    if not m:
        return s, False
    i, j = m.start(), m.end()
    # 连同前面的换行一起删掉，保证 revert 后逐字节等于原版
    k = i
    while k > 0 and s[k - 1] == "\n":
        k -= 1
    return s[:k] + s[j:], True


def main():
    if len(sys.argv) < 3:
        print(__doc__)
        raise SystemExit(2)
    mode, files = sys.argv[1], sys.argv[2:]
    report = []
    for p in files:
        if not os.path.isfile(p):
            print("跳过（不存在）:", p)
            continue
        cur = read(p)
        before = sha(p)
        st = "patched" if MARK in cur else "clean"
        if mode == "check":
            print("%-60s %s  sha=%s" % (os.path.basename(p), st, before[:16]))
            report.append({"file": p, "state": st, "sha256": before})
            continue
        if mode == "apply":
            if st == "patched":
                print("已是补丁版，跳过:", os.path.basename(p))
                report.append({"file": p, "action": "noop", "sha256_before": before, "sha256_after": before})
                continue
            i = cur.rfind("</body>")
            if i < 0:
                raise SystemExit("找不到 </body>：" + p)
            new = cur[:i] + PATCH + "\n" + cur[i:]
            write(p, new)
            report.append({"file": p, "action": "applied", "sha256_before": before, "sha256_after": sha(p)})
            print("已打补丁:", os.path.basename(p), before[:16], "->", sha(p)[:16])
        elif mode == "revert":
            if st == "clean":
                print("本来就是原版，跳过:", os.path.basename(p))
                report.append({"file": p, "action": "noop", "sha256_before": before, "sha256_after": before})
                continue
            new, ok = strip_patch(cur)
            write(p, new)
            report.append({"file": p, "action": "reverted", "sha256_before": before, "sha256_after": sha(p)})
            print("已还原:", os.path.basename(p), before[:16], "->", sha(p)[:16])
        else:
            raise SystemExit("mode 只能是 apply / revert / check")
    print(json.dumps(report, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
