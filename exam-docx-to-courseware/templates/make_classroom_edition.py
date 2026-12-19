# -*- coding: utf-8 -*-
"""生成「课堂定制版」：在构建产物上追加一段明确标注的样式/脚本补丁（不改模板文件本身）。

用户 2026-09-23 明确确认要做两件事：
  ① 恢复听力节的题号按钮（1 2 3 4 …）——模板对听力节隐藏了它
     （`.listen-questions .question-numbers{display:none!important}`），
     只剩一个「题目」下拉，且它列的是全卷 20 题，容易挑错。
  ② 修「切了但内容没跟着变」：切题后上一题的录音还在放（模板的逐题录音没有互斥，
     且 renderQuestions 会刻意保留正在播放的 <audio>），上一题留在原文里的「定位」高亮也不清。

做法：在 out/index.html 与入口 HTML 的 </body> 前插入一段 `<style>` + `<script>`（带中文注释与 id），
并把补丁内容单独存成 work/custom/classroom-patch.html，便于复核与复用。
**模板文件 assets/lesson.html 一字未改**；补丁去掉后与 build.py 的产物逐字节相同（脚本会自证）。
"""
import hashlib, json, shutil
from pathlib import Path

BASE = Path(__file__).resolve().parent
OUT = BASE / "out"
ENTRY = "国庆作业1 听力—英语听力.html"
PATCH_FILE = BASE / "work/custom/classroom-patch.html"

PATCH = """<!-- ===================================================================
  课堂定制（2026-09-23，经用户确认后追加；模板文件本身未改动）
  ① 恢复听力节的题号按钮（模板把 .listen-questions .question-numbers 隐藏了）
  ② 切题时停掉上一题的录音，切材料时停掉全部录音
  ③ 全页音频互斥：任何一段开始播放，其它立刻暂停（模板只对按钮播放做了互斥）
  ④ 切题时清掉上一题留在原文里的「定位」高亮（用模板自己的“清除定位”按钮）
  去掉本段即为 build.py 的原始产物，逐字节相同。
=================================================================== -->
<style id="classroom-patch-style">
/* ① 题号按钮：与「题目」下拉同一行的样式，绿色高亮当前题 */
.listening-view .listen-questions .question-numbers{display:flex!important;align-items:center;gap:6px;flex-wrap:wrap;flex:1 1 auto;min-width:0}
.listening-view .listen-questions .question-numbers button{min-width:38px;height:36px;padding:0 9px;font-size:16px;font-weight:700;background:#fff;color:#244f7b;border:2px solid #9db7d5;border-radius:8px;box-shadow:none}
.listening-view .listen-questions .question-numbers button[aria-current=true]{background:#84cc16;color:#111;border-color:#111}
.listening-view .listen-questions .question-numbers button:hover{background:#eef4ff}
</style>
<script id="classroom-patch-script">
(function(){
  function pauseAll(){document.querySelectorAll('audio').forEach(function(a){try{a.pause()}catch(e){}});if(window.speechSynthesis)speechSynthesis.cancel()}
  function pauseOtherQuestionAudio(){
    var cur=document.querySelector('.listening-view .qcard.current-q');
    document.querySelectorAll('.question-audio audio').forEach(function(a){if(!cur||!cur.contains(a)){try{a.pause()}catch(e){}}});
  }
  function clearStaleLocate(){
    document.querySelectorAll('.listening-view').forEach(function(sec){
      var b=sec.querySelector('.transcript-tools [data-action=clearMarks]');
      if(b&&!b.hidden)b.click();
    });
  }
  function afterQuestionSwitch(){pauseOtherQuestionAudio();clearStaleLocate()}
  document.addEventListener('change',function(e){
    var t=e.target;if(!t)return;
    if(t.id==='railSection'){setTimeout(pauseAll,80);return}
    if((t.matches&&t.matches('[data-fusion-question]'))||t.id==='railQuestion'){setTimeout(afterQuestionSwitch,80)}
  },true);
  document.addEventListener('click',function(e){
    var b=e.target&&e.target.closest?e.target.closest('[data-action=prevQ],[data-action=nextQ],[data-action=selectQuestion]'):null;
    if(b)setTimeout(afterQuestionSwitch,80);
  },true);
  document.addEventListener('play',function(e){
    if(!e.target||e.target.tagName!=='AUDIO')return;
    document.querySelectorAll('audio').forEach(function(a){if(a!==e.target){try{a.pause()}catch(err){}}});
    if(window.speechSynthesis)speechSynthesis.cancel();
  },true);
})();
</script>
"""

PATCH_FILE.parent.mkdir(parents=True, exist_ok=True)
PATCH_FILE.write_text(PATCH, encoding="utf-8")

pristine = (OUT / ENTRY).read_bytes()
html = pristine.decode("utf-8")
assert 'id="classroom-patch-script"' not in html, "已经打过补丁，先重新 build"
assert html.count("</body>") == 1, "产物里应当只有一个 </body>"
patched = html.replace("</body>", PATCH + "</body>")

# 自证：把补丁整段去掉后必须与 build.py 产物逐字节相同
assert patched.replace(PATCH, "", 1) == html
before_sha = hashlib.sha256(pristine).hexdigest()
after_sha = hashlib.sha256(patched.encode("utf-8")).hexdigest()

for name in (ENTRY, "index.html"):
    (OUT / name).write_text(patched, encoding="utf-8")

record = {
    "kind": "authorized_classroom_customization",
    "authorized_by": "用户 2026-09-23 明确确认（“切了但内容没跟着变”+“要，恢复题号按钮”）",
    "reason": [
        "听力节的 1 2 3 4… 题号按钮被模板样式 .listen-questions .question-numbers{display:none!important} 隐藏，"
        "只剩「题目」下拉（且列全卷 20 题），老师找不到熟悉的切题入口",
        "切题后上一题的逐题录音仍在播放（模板的逐题录音无互斥，且 renderQuestions 刻意保留正在播放的 audio）",
        "切题后上一题留在原文里的「定位」高亮不清除，原文看起来没跟着题走",
    ],
    "patch": "在 </body> 前插入 <style id=classroom-patch-style> + <script id=classroom-patch-script>（源码见 work/custom/classroom-patch.html）",
    "template_untouched": True,
    "diff_proof": "删掉补丁段后与 build.py 产物逐字节相同（脚本内 assert 通过）",
    "html_sha256_before_sha256_before": before_sha,
    "html_sha256_after_patch": after_sha,
    "impact_on_build_checks": ("build.py 的三重校验与 quality_gate 全部作用于 exam.json，数据未变，结论不变；"
                              "verify_output.py 的「模板精确一致」检查对打过补丁的页面不再适用"
                              "（模板设计上禁止注入 style/script），以本文件与 classroom-edition 回归为准。"),
}
(OUT / "classroom-edition.json").write_text(json.dumps(record, ensure_ascii=False, indent=2), encoding="utf-8")
print("补丁已写入:", ENTRY, "与 index.html")
print("模板原始 HTML sha256(前16):", before_sha[:16])
print("打补丁后  sha256(前16):", after_sha[:16])
print("大小: %.2f MB → %.2f MB" % (len(pristine) / 1048576, len(patched.encode()) / 1048576))
