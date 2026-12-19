#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""讲评页交付自检。

用法：
    python scripts/check_page.py 输出.html

输出 PASS / WARN / FAIL 三类。**FAIL 一律不许交付**，WARN 需人看一眼。
只做结构与静态检查，不替代人眼看版面。
"""
import argparse
import io
import os
import re
import sys
from collections import Counter

OK, WARN, FAIL = [], [], []


def ok(m):
    OK.append(m)


def warn(m):
    WARN.append(m)


def bad(m):
    FAIL.append(m)


# ------------------------------------------------------------ 基础抽取

def load(path):
    with io.open(path, encoding="utf-8", errors="replace") as f:
        h = f.read()
    css = "\n".join(re.findall(r"<style[^>]*>([\s\S]*?)</style>", h))
    js = "\n".join(re.findall(
        r"<script(?![^>]*application/json)[^>]*>([\s\S]*?)</script>", h))
    body = re.sub(r"<style[\s\S]*?</style>", "", h)
    body = re.sub(r"<script[\s\S]*?</script>", "", body)
    return h, css, js, body


# ------------------------------------------------------------ 各项检查

def check_placeholders(h):
    """模板占位符必须全部替换。"""
    left = re.findall(r"/\*@\w+@\*/", h)
    if left:
        bad("模板占位符未替换：%s" % ", ".join(sorted(set(left))))
    else:
        ok("三个占位符已全部替换")

    todo = re.findall(r"<!--\s*填写[：:]", h)
    if todo:
        bad("还有 %d 处「<!-- 填写：」没填" % len(todo))
    else:
        ok("无残留「填写」占位注释")


def check_sections(body):
    """七节 + 检测区必须齐全且有序。"""
    ids = re.findall(r'<section[^>]*\bid="(s\d)"', body)
    want = ["s1", "s2", "s3", "s4", "s5", "s6", "s7"]
    if ids != want:
        bad("section 序列应为 %s，实际 %s" % ("/".join(want), "/".join(ids) or "无"))
    else:
        ok("七节齐全且顺序正确")

    if 'id="quiz"' in body:
        ok("检测区 #quiz 在位")
    else:
        bad("缺检测区 #quiz")

    nav = re.findall(r'<nav[^>]*id="nav"[\s\S]*?</nav>', body)
    if not nav:
        bad("缺顶栏导航 #nav")
        return
    hrefs = re.findall(r'href="#([^"]+)"', nav[0])
    need = ["s1", "s2", "s3", "s4", "s5", "s6", "s7", "quiz"]
    miss = [x for x in need if x not in hrefs]
    if miss:
        bad("导航缺锚点：%s" % ", ".join(miss))
    else:
        ok("导航八项锚点齐全")


def check_acts(body):
    """六幕结构。"""
    acts = re.findall(r'<article[^>]*class="card"[^>]*id="(act\d)"', body)
    if len(acts) != 6:
        bad("六幕应正好 6 个 article#actN，实际 %d 个：%s"
            % (len(acts), "/".join(acts) or "无"))
        return
    ok("六幕 article 齐全")

    m = re.search(r"/\*@ACTCOUNT@\*/(\d+)", body)
    for i, a in enumerate(acts, 1):
        blk = body[body.index('id="%s"' % a):]
        nxt = re.search(r'id="act\d"', blk[10:])
        blk = blk[:nxt.start() + 10] if nxt else blk
        chips = re.findall(r'class="chip ([idae])"', blk)
        for k in "idae":
            if k not in chips:
                bad("%s 缺 %s chip" % (a, {"i": "Interaction", "d": "Dialogue",
                                           "a": "Action", "e": "Emotion"}[k]))
        if 'class="draft"' not in blk:
            bad("%s 缺草稿句 .draft" % a)
        if 'class="final"' not in blk:
            bad("%s 缺成句 .final" % a)
        if 'class="analysis"' not in blk:
            bad("%s 缺分析行 .analysis" % a)
        if "<svg" not in blk:
            bad("%s 缺 SVG 场景" % a)
        if 'class="bubble' not in blk:
            bad("%s 缺对话气泡 .bubble" % a)
        if 'class="para"' not in blk:
            warn("%s 的 card-head 缺位置标签 .para" % a)
    if not any("缺" in f for f in FAIL if f.startswith("act")):
        ok("六幕 IDEA 四色 chip / 草稿→成句 / 分析 / SVG / 气泡 齐全")


def check_svg(body):
    """场景 SVG 规格。"""
    svgs = re.findall(r"<svg[\s\S]*?</svg>", body)
    scenes = [s for s in svgs if 'viewBox="0 0 640 280"' in s]
    if not scenes:
        bad("没有找到 640×280 的场景 SVG")
        return
    ok("场景 SVG %d 张" % len(scenes))
    for i, s in enumerate(scenes, 1):
        if 'stroke-width="4"' not in s:
            warn("场景 SVG #%d 缺 stroke-width=4" % i)
        if 'stroke-linecap="round"' not in s:
            warn("场景 SVG #%d 缺 stroke-linecap=round" % i)
        if "#2b2b2b" not in s:
            warn("场景 SVG #%d 描边不是 #2b2b2b" % i)
        if "#e8d9c5" not in s:
            bad("场景 SVG #%d 缺地面条 #e8d9c5（人物会悬空）" % i)
        if re.search(r'\sstroke="(?!#2b2b2b)', s):
            warn("场景 SVG #%d 部件内部写了 stroke 属性（应由根属性统一给）" % i)


def check_reveal(body):
    """揭示按钮与答案块配对。"""
    targets = re.findall(r'data-target="([^"]+)"', body)
    ans_ids = set(re.findall(r'class="ans[^"]*"\s+id="([^"]+)"', body))
    ans_ids |= set(re.findall(r'id="([^"]+)"\s+class="ans[^"]*"', body))
    miss = [t for t in targets if t not in ans_ids]
    if miss:
        bad("data-target 找不到对应 .ans：%s" % ", ".join(miss[:6]))
    else:
        ok("揭示按钮 %d 个，全部配对" % len(targets))

    dup = [k for k, v in Counter(targets).items() if v > 1]
    if dup:
        bad("data-target 重复：%s" % ", ".join(dup))
    else:
        ok("data-target 无重复")

    allids = re.findall(r'\sid="([^"]+)"', body)
    dupid = [k for k, v in Counter(allids).items() if v > 1]
    if dupid:
        bad("页面 id 重复：%s" % ", ".join(dupid[:8]))
    else:
        ok("页面 id 无重复")


def check_hidden(body):
    """答案必须默认隐藏。"""
    ans = len(re.findall(r'class="ans', body))
    show = len(re.findall(r'class="ans[^"]*\bshow\b', body))
    if show:
        bad("有 %d 个 .ans 带了 show（答案应默认隐藏）" % show)
    elif ans:
        ok("答案块 %d 个，全部默认隐藏" % ans)
    else:
        bad("一个 .ans 都没有，讲评页没有可揭晓的内容")


def check_cttpp(body):
    """第 ② 节五卡与小测。"""
    sec = _sec(body, "s2")
    heads = re.findall(r'<span class="n">([CTP])</span>', sec)
    if heads != ["C", "T", "T", "P", "P"]:
        bad("CTTPP 卡片顺序应为 C/T/T/P/P，实际 %s" % "/".join(heads) or "无")
    else:
        ok("CTTPP 五卡顺序正确")
    if sec.count("要点：") < 5:
        warn("CTTPP 建议每张卡的拆解都带「要点：」行（约束力），当前 %d/5 处"
             % sec.count("要点："))
    else:
        ok("CTTPP 五卡均带「要点：」行")

    items = re.findall(r'class="quiz-item"', sec)
    if not (3 <= len(items) <= 4):
        bad("随堂小测应 3–4 题，实际 %d 题" % len(items))
    else:
        ok("随堂小测 %d 题" % len(items))
    for i, blk in enumerate(_blocks(sec, "quiz-item"), 1):
        ans = re.search(r'data-answer="([^"]+)"', blk)
        ks = re.findall(r'data-k="([^"]+)"', blk)
        if not ans:
            bad("小测 #%d 缺 data-answer" % i)
        elif ans.group(1) not in ks:
            bad("小测 #%d 的 data-answer=%s 不在选项 %s 里"
                % (i, ans.group(1), "/".join(ks)))
        if 'class="fb"' not in blk:
            bad("小测 #%d 缺反馈 .fb" % i)
        elif not re.search(r'class="fb">\s*✔', blk):
            warn("小测 #%d 的 .fb 建议以「✔ 对：」开头（答错时 JS 靠它替换）" % i)


def check_keytab(body):
    """第 ⑤ 节关键位置与逐句精讲。"""
    sec = _sec(body, "s5")
    rows = re.findall(r'<table class="keytab">[\s\S]*?</table>', sec)
    if not rows:
        bad("第 ⑤ 节缺关键位置表 .keytab")
    else:
        n = len(re.findall(r"<tr>", rows[0])) - 1
        if n != 5:
            bad("关键位置表应 5 行，实际 %d 行" % n)
        else:
            ok("关键位置表 5 行")

    sents = re.findall(r'<span class="sent">[\s\S]*?</span>\s*(?=<span class="sent">|$)',
                       sec)
    n_sent = len(re.findall(r'class="sent"', sec))
    tips = len(re.findall(r'class="sent-tip"', sec))
    if n_sent == 0:
        bad("第 ⑤ 节没有 .sent 逐句")
    elif tips < n_sent:
        bad(".sent %d 个但 .sent-tip 只有 %d 个（每句都要挂讲解）"
            % (n_sent, tips))
    else:
        ok("逐句精讲 %d 句，均挂讲解" % n_sent)

    # .sent 内部顺序：badge 在 sent-tip 之前，sent-tip 在正文之前
    for blk in re.findall(r'<span class="sent">([\s\S]*?)</span>\s*(?=<span class="sent">|<span class="para-label|</p>)',
                          sec):
        ib = blk.find('class="badge"')
        it = blk.find('class="sent-tip"')
        if ib != -1 and it != -1 and ib > it:
            bad(".sent 内部顺序错：badge 必须在 sent-tip 之前")
            break
    else:
        ok(".sent 内部顺序正确（badge → sent-tip → 正文）")

    for need in ('id="sentPanel"', 'id="spEn"', 'id="spTip"'):
        if need not in sec:
            bad("第 ⑤ 节缺 %s" % need)


def check_blanks(body):
    """挖空检测。"""
    sec = _sec(body, "s5")
    n = len(re.findall(r'class="blank"', sec))
    if n == 0:
        bad("第 ⑤ 节没有挖空 .blank")
        return
    if not (5 <= n <= 20):
        warn("挖空共 %d 处，建议 8–16 处" % n)
    else:
        ok("挖空 %d 处" % n)

    # .blank 内部是嵌套结构：<span class="blank" data-ans=".." style="--w:..ch">
    #   <input><span class="kans">答案</span></span>
    # 按出现位置切块，在块内找 data-ans / .kans / input
    marks = [m.start() for m in re.finditer(r'<span class="blank"', sec)]
    marks.append(len(sec))
    problems = 0
    for i in range(len(marks) - 1):
        blk = sec[marks[i]:marks[i + 1]]
        da = re.search(r'data-ans="([^"]*)"', blk)
        k = re.search(r'<span class="kans">([^<]*)</span>', blk)
        if not da:
            bad("第 %d 个 .blank 缺 data-ans" % (i + 1))
            problems += 1
            continue
        ans = da.group(1)
        if not k:
            bad("挖空 %r 缺 .kans" % ans)
            problems += 1
            continue
        if ans.strip() != k.group(1).strip():
            bad("挖空 data-ans=%r 与 .kans=%r 不一致" % (ans, k.group(1)))
            problems += 1
        if "--w:" not in blk.split(">")[0]:
            warn("挖空 %r 缺 --w 宽度" % ans)
        if "<input" not in blk:
            bad("挖空 %r 缺 input" % ans)
            problems += 1
    if not problems:
        ok("挖空 data-ans / .kans / input 三者齐备且一致")

    for need in ('id="gradeBtn"', 'id="quizAllBtn"', 'id="quizResetBtn"',
                 'id="score"'):
        if need not in sec:
            bad("检测区缺 %s" % need)


def check_ending(body):
    """第 ⑥ 节三招。"""
    sec = _sec(body, "s6")
    tabs = re.findall(r'class="tab[^"]*"\s+data-tab="([^"]+)"', sec)
    panes = re.findall(r'class="tabpane[^"]*"\s+id="([^"]+)"', sec)
    if sorted(tabs) != ["t1", "t2", "t3"]:
        bad("结尾策略 tab 应为 t1/t2/t3，实际 %s" % "/".join(tabs) or "无")
    if sorted(panes) != ["t1", "t2", "t3"]:
        bad("结尾策略 pane 应为 t1/t2/t3，实际 %s" % "/".join(panes) or "无")
    if sorted(tabs) == sorted(panes) == ["t1", "t2", "t3"]:
        ok("结尾策略三 tab 与三 pane 配对")
    shown = re.findall(r'class="tabpane show"', sec)
    if len(shown) != 1:
        bad("tabpane 应恰好一个带 show，实际 %d 个" % len(shown))
    n_land = len(re.findall(r"<b>本题(落点|可用物象|可用|对应)", sec))
    if n_land < 3:
        bad("三招每招都要写明「本题落点／本题可用物象」，当前 %d 处" % n_land)
    else:
        ok("三招均写明本题落点（%d 处）" % n_land)
    if sec.count("先想") < 3:
        warn("三招右卡建议各有一个「先想：」具体问题")


def _js_obj(js, varname):
    """从 js 里取出 `var NAME = {...};` 的对象源码（括号配对，字符串内括号不计）。"""
    m = re.search(r"var\s+%s\s*=\s*\{" % re.escape(varname), js)
    if not m:
        return None
    i = m.end() - 1
    depth, n, instr, quote, esc = 0, len(js), False, "", False
    while i < n:
        ch = js[i]
        if instr:
            if esc:
                esc = False
            elif ch == "\\":
                esc = True
            elif ch == quote:
                instr = False
        else:
            if ch in "\"'":
                instr, quote = True, ch
            elif ch == "{":
                depth += 1
            elif ch == "}":
                depth -= 1
                if depth == 0:
                    return js[m.end() - 1:i + 1]
        i += 1
    return None


def check_two_versions(body, js):
    """第 ⑦ 节一题两写。"""
    sec = _sec(body, "s7")
    mtabs = re.findall(r'class="mtab[^"]*"\s+data-mp="([^"]+)"', sec)
    mp = re.findall(r'class="mpane[^"]*"\s+id="([^"]+)"', sec)
    if sorted(mtabs) != ["mA", "mB"] or sorted(mp) != ["mA", "mB"]:
        bad("一题两写应为 mA/mB 两个 mtab 与 mpane，实际 tab=%s pane=%s"
            % ("/".join(mtabs) or "无", "/".join(mp) or "无"))
    else:
        ok("一题两写双 pane 配对")

    for need in ('id="bspanel"', 'id="bsAll"'):
        if need not in sec:
            bad("第 ⑦ 节缺 %s" % need)

    used = set(re.findall(r'data-bs="([^"]+)"', sec))
    if not used:
        bad("积木块升级范文里没有 .bs 句子")
    blob = _js_obj(js, "BS")
    if blob is None:
        bad("JS 里找不到 var BS = {...} 积木块数据")
        return
    keys = set(re.findall(r'["\'](b\d+)["\']\s*:', blob))
    if used != keys:
        miss = sorted(keys - used)
        extra = sorted(used - keys)
        msg = []
        if miss:
            msg.append("BS 有但页面没用：%s" % ", ".join(miss))
        if extra:
            msg.append("页面用了但 BS 没有：%s" % ", ".join(extra))
        bad("data-bs 与 BS 键不一致 —— " + "；".join(msg))
    else:
        ok("data-bs 与 BS 键一一对应（%d 处）" % len(used))

    for k, blk in re.findall(r'["\'](b\d+)["\']\s*:\s*\{([^{}]*)\}', blob):
        for f in ("d", "p", "e", "src", "why"):
            if not re.search(r'["\']%s["\']\s*:' % f, blk):
                bad("BS[%s] 缺字段 %s" % (k, f))

    if 'class="bslist"' in sec:
        tail = sec.split('class="bslist"')[-1]
        nlist = len(re.findall(r"<tr>", tail)) - 1
        if nlist and nlist != len(keys):
            warn("积木块清单表 %d 行，BS 数据 %d 条，建议一致"
                 % (nlist, len(keys)))


def check_checks(body):
    """自查清单。"""
    cks = re.findall(r'data-ck="([^"]+)"', body)
    dup = [k for k, v in Counter(cks).items() if v > 1]
    if dup:
        bad("data-ck 重复：%s" % ", ".join(dup))
    elif len(cks) < 6:
        warn("自查清单 %d 条，模板建议 6 条（写完自查 3 + 积木块版 3）" % len(cks))
    else:
        ok("自查清单 %d 条，data-ck 无重复" % len(cks))
    for m in re.finditer(r'<label class="check"[^>]*>([\s\S]*?)</label>', body):
        if "<input" not in m.group(1):
            bad("某条自查清单缺 input")
            break


def check_offline(h):
    """离线性：除 Google Fonts 外不许有外部资源。"""
    ext = re.findall(r'(?:src|href)\s*=\s*["\']([^"\']+)["\']', h)
    allow = ("fonts.googleapis.com", "fonts.gstatic.com",
             "/page/page_comm/inject.js")  # 最后一个是页面构建器注入，非本页资源
    bad_ext = [u for u in ext
               if not u.startswith(("#", "data:")) and not any(a in u for a in allow)]
    if bad_ext:
        bad("存在外部资源：%s" % ", ".join(sorted(set(bad_ext))[:5]))
    else:
        ok("无外部资源（Google Fonts 除外，断网自动回退系统字体）")
    if re.search(r"<img\b", h):
        for src in re.findall(r'<img[^>]*src="([^"]*)"', h):
            if not src.startswith("data:"):
                bad("图片未内嵌：%s" % src[:60])
        ok("图片均以 data: 内嵌")


def check_js(js):
    """JS 完整性。"""
    for k in ("reveal-btn", "allBtn", "quiz-item", "classList", "localStorage"):
        if k not in js:
            warn("JS 里没找到 %s，交互可能被删改" % k)
    if "CK_PREFIX" not in js:
        warn("JS 里没有 CK_PREFIX（自查清单存储前缀），本技能模板自带，"
             "外部页面没有属正常")
    else:
        ok("JS 自查清单前缀可配置")


def check_corpus(js):
    """积木块溯源是否真能在语料库里找到。"""
    here = os.path.dirname(os.path.abspath(__file__))
    jp = os.path.join(here, "..", "references", "corpus-blocks.json")
    if not os.path.exists(jp):
        warn("找不到 references/corpus-blocks.json，跳过溯源核对")
        return
    import json
    blocks = json.load(io.open(jp, encoding="utf-8"))
    days = {b["day"]: b for b in blocks}

    blob = _js_obj(js, "BS")
    if blob is None:
        return
    hits, miss = 0, []
    for dm in re.finditer(r'["\']d["\']\s*:\s*["\']([^"\']*)["\']', blob):
        d = dm.group(1)
        if "不是积木块" in d or "非积木块" in d:
            continue
        nm = re.search(r"第\s*(\d+)\s*天", d)
        if not nm:
            miss.append(d)
            continue
        n = int(nm.group(1))
        if n not in days:
            miss.append("第 %d 天不存在（语料库只有 1–44 天）" % n)
        else:
            hits += 1
    if miss:
        bad("积木块溯源天数有问题：%s" % "；".join(miss[:5]))
    elif hits:
        ok("积木块溯源 %d 处，天数均在 1–44 内" % hits)

    # 语料原句是否真在库里（宽松：双方都词化后取前 5 个词比对）
    srcs = re.findall(r'["\']src["\']\s*:\s*["\']([^"\']*)["\']', blob)

    def words(s, k=5):
        return " ".join(w.lower() for w in re.findall(r"[A-Za-z']+", s)[:k])

    all_en = " ".join(words(e["en"], 99)
                      for b in blocks for e in b["ex"].values())
    notfound = []
    for s in srcs:
        if "出自题目原文" in s or "非语料" in s or not s.strip():
            continue
        probe = words(s)
        if len(probe.split()) < 3:
            continue
        if probe not in all_en:
            notfound.append(s[:50])
    if notfound:
        warn("以下语料原句在 corpus-blocks 里没逐字找到（可能是改写，请确认）：\n      "
             + "\n      ".join(notfound[:4]))
    else:
        ok("语料原句均可在 corpus-blocks 中逐字找到")


def check_text(body):
    """文本层面的低级错误。"""
    txt = re.sub(r"<[^>]+>", " ", body)
    if re.search(r"[一-鿿]\s*,\s*[一-鿿]", txt) and "，" not in txt:
        pass
    # 英文逗号误用在中文里
    cn_comma = re.findall(r"[一-鿿],[一-鿿]", txt)
    if cn_comma:
        warn("中文里用了英文逗号 %d 处" % len(cn_comma))
    for bad_word in ("TODO", "XXX", "待补", "占位"):
        if bad_word in txt:
            bad("页面里残留占位文字：%s" % bad_word)
    # 学生姓名泄露
    if re.search(r"(姓名|学生[：:]\s*\S)", txt):
        warn("页面里疑似出现学生姓名信息，投屏前请确认")


# ------------------------------------------------------------ 工具

def _sec(body, sid):
    m = re.search(r'<section[^>]*id="%s"[^>]*>' % sid, body)
    if not m:
        return ""
    rest = body[m.end():]
    nxt = re.search(r"<section", rest)
    return rest[:nxt.start()] if nxt else rest


def _blocks(seg, cls):
    out = []
    for m in re.finditer(r'class="%s"' % cls, seg):
        rest = seg[m.end():]
        nxt = re.search(r'class="%s"' % cls, rest)
        out.append(rest[:nxt.start()] if nxt else rest)
    return out


# ------------------------------------------------------------ 主流程

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("page")
    a = ap.parse_args()
    if not os.path.exists(a.page):
        sys.exit("找不到文件：%s" % a.page)

    h, css, js, body = load(a.page)

    check_placeholders(h)
    check_sections(body)
    check_reveal(body)
    check_hidden(body)
    check_cttpp(body)
    check_acts(body)
    check_svg(body)
    check_keytab(body)
    check_blanks(body)
    check_ending(body)
    check_two_versions(body, js)
    check_checks(body)
    check_offline(h)
    check_js(js)
    check_corpus(js)
    check_text(body)

    for m in OK:
        print("  PASS  " + m)
    for m in WARN:
        print("  WARN  " + m)
    for m in FAIL:
        print("  FAIL  " + m)
    print("\n%d PASS / %d WARN / %d FAIL" % (len(OK), len(WARN), len(FAIL)))
    sys.exit(1 if FAIL else 0)


if __name__ == "__main__":
    main()
