#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
check_report.py —— 应用文批改报告自检（交付前必跑）

用法:
  python check_report.py 林勇辰-应用文批改报告.json
  python check_report.py 林勇辰-应用文批改报告.json --pdf 林勇辰-应用文批改报告.pdf

只依赖标准库；装了 pymupdf 才查 PDF（--pdf 给了但没装，报 WARN 不算失败）。

检查十二项（FAIL 一律不许交付，WARN 需人看一眼）:
  1  Σ 维度分 ＝ 总分
  2  档位与总分区间一致（13–15/10–12/7–9/4–6/1–3）
  3  各维满分与题型表一致（表 A 6/5/2/2；表 B 4/4/2/3/2）
  4  思辨封顶（表 B 第 1–3 维 6–7 → 总分 ≤12；4–5 → ≤9）
  5  给分依据无「缺项式」禁用词（无一处让步／具体的人／未举例…）
  6  批注 8–12 处；标签 8–12 个
  7  行内标记成对（~~ ++ {{）
  8  专属语料至少一句标〔范文〕
  9  PDF 恰好两页
 10  PDF 文本无禁用节名（评语／须带原文证据／表外加减／比要求少）
 11  表现反馈（王源帅版新增）：每条带原文引文＋原因，待提升还要带方向；
     条目标题不许用维度名；不许把「可写可不写的手法」写成待提升；原因不许照抄给分依据
 12  背诵清单（王源帅版新增）：每条标含义或使用场景；不许与专属语料整句重复；出处要标
"""
"""
【来源】本脚本原样取自 SunSanwu-appliedwriting-grade（作者 sunsanwu 孙三五）。
王源帅版保留其全部功能作为 PDF 备用通道；主产出见同目录 build_docx.py。
"""


import json
import re
import sys

BANDS = [(13, 15, "第五档", "13–15"), (10, 12, "第四档", "10–12"),
         (7, 9, "第三档", "7–9"), (4, 6, "第二档", "4–6"), (1, 3, "第一档", "1–3")]

TABLE_A = [6, 5, 2, 2]
TABLE_B = [4, 4, 2, 3, 2]

BANNED_WHY = ["无一处让步", "无让步反驳", "未落到具体的人", "没有举例", "未举例",
              "缺少名言", "未引用数据", "表外加减", "维度合计", "比要求少",
              "未达 110", "差两成", "字数偏少"]

BANNED_PDF = ["优点", "待提升", "评语", "须带原文证据", "表外加减",
              "维度合计", "比要求少", "未达 110", "差两成"]
#   注：PDF 备用通道是孙三五原版，不渲染「表现反馈」与「背诵清单」两节，
#   所以「优点／待提升」在 PDF 文本里本就不该出现；若将来把两节接进 PDF，
#   这两个词要从这里去掉。

# 王源帅版新增两节用到的词表
BANNED_TERM = ["评级", "权重", "占比", "得分率", "标签统计", "错因定位",
               "五维评分", "体检表", "综上", "建议加强", "有待提高"]
DIM_TITLES = ("内容", "语言", "结构", "格式", "内容要点", "语言表达",
              "结构衔接", "格式得体", "要点与立场", "思辨深度", "建设方案")
RECITE_TYPES = ("句子", "表达", "语块", "词块", "句型")

ok, warn, bad = [], [], []


def fail(msg):
    bad.append(msg)


def pass_(msg):
    ok.append(msg)


def check_score(d):
    sc = d.get("score") or {}
    dims = sc.get("dims") or []
    if not dims:
        fail("没有 score.dims，报告无法生成得分表")
        return
    total, full = sc.get("total"), sc.get("full", 15)
    got = [x.get("got") for x in dims]
    if None in got:
        fail("有维度缺 got")
        return
    s = sum(got)

    # 1 Σ
    if s == total:
        pass_("Σ维度分 %d ＝ 总分 %d" % (s, total))
    else:
        fail("Σ维度分 %d ≠ 总分 %d（表外记账？）" % (s, total))

    # 3 满分与表型一致
    fulls = [x.get("full") for x in dims]
    if fulls == TABLE_A:
        kind = "A"
    elif fulls == TABLE_B:
        kind = "B"
    else:
        kind = None
        fail("满分序列 %s 既非表 A%s 也非表 B%s（维度搞错了）"
             % (fulls, TABLE_A, TABLE_B))
    if kind:
        pass_("满分序列对得上表 %s" % kind)
    if full != 15:
        warn.append("score.full=%s，本技能两张表满分都是 15" % full)

    # 2 档位
    hit = [b for b in BANDS if b[0] <= total <= b[1]]
    if hit:
        lo, hi, name, rng = hit[0]
        band = sc.get("band", "")
        if name in band or rng in band:
            pass_("档位与分数一致：%d → %s（%s）" % (total, name, rng))
        else:
            fail("档位写成「%s」，但 %d 分应落 %s（%s）" % (band, total, name, rng))
    else:
        fail("总分 %s 不在 0–15 内" % total)

    # 4 思辨封顶
    if kind == "B" and len(dims) >= 3:
        sub = sum(got[:3])
        if 6 <= sub <= 7 and total > 12:
            fail("思辨前三维 %d 分 → 第四档封顶，但总分 %d（应 ≤12）" % (sub, total))
        elif 4 <= sub <= 5 and total > 9:
            fail("思辨前三维 %d 分 → 第三档封顶，但总分 %d（应 ≤9）" % (sub, total))
        else:
            pass_("思辨封顶合规（前三维 %d 分，总分 %d）" % (sub, total))

    # 5 依据禁词
    for x in dims:
        w = x.get("why", "")
        hits = [b for b in BANNED_WHY if b in w]
        if hits:
            fail("「%s」的依据含禁用表述 %s —— 可写可不写的手法不能记成缺项"
                 % (x.get("name"), "／".join(hits)))
        if not w.strip():
            fail("「%s」没有给分依据" % x.get("name"))
        elif len(w) < 12:
            warn.append("「%s」依据过短，可能只有判断没有引文" % x.get("name"))
    if all(x.get("why", "").strip() for x in dims):
        pass_("五维依据齐全，无缺项式表述")


def check_rewrite(d):
    rw = d.get("rewrite") or {}
    paras = rw.get("paras") or ([rw["text"]] if rw.get("text") else [])
    if not paras:
        fail("没有 rewrite.paras，批改结果为空")
        return
    body = "\n".join(paras)

    # 7 标记配对
    #   ~~ 与 ++ 是「开标记＋闭标记」成对出现，各自出现次数必须为偶数；
    #   {{ 只在标签开头出现一次、结尾是 }}，所以不能按奇偶判，
    #   它的配对由下面 count("}}") == count("{{") 负责。
    #   （原版把 {{ 也塞进奇偶检查，标签数为奇数时会误报 FAIL，2026-12-12 修正。）
    for mark, name in (("~~", "删除线"), ("++", "加粗")):
        n = body.count(mark)
        if n % 2:
            fail("%s 标记 %s 出现 %d 次（奇数，未配对）" % (name, mark, n))
    if body.count("}}") != body.count("{{"):
        fail("{{ }} 不成对")

    # 6 批注与标签数
    del_n = body.count("~~") // 2          # 一个删除线两端各一个 ~~
    tag_n = body.count("{{")               # 一个方框只有一处 {{
    if 8 <= del_n <= 12:
        pass_("批注 %d 处（8–12 合规）" % del_n)
    else:
        warn.append("批注 %d 处，超出 8–12 的建议区间" % del_n)
    if 8 <= tag_n <= 12:
        pass_("标签 %d 个（8–12 合规）" % tag_n)
    else:
        warn.append("标签 %d 个，超出 8–12 的建议区间" % tag_n)

    # 词数：批改结果里混着「原词（删除线）＋改后词（加粗）」，算不出学生原文净词数，
    # 所以只作参考，一律不当判据；对外两个数以 rewrite.note 为准。
    plain = re.sub(r"\{\{.*?\}\}", "", body)
    plain = plain.replace("~~", "").replace("++", "")
    words = len(re.findall(r"[A-Za-z]+(?:['’-][A-Za-z]+)?", plain))
    note = rw.get("note", "")
    if any(b in note for b in ("比要求少", "未达", "差两成", "字数偏少")):
        fail("rewrite.note 出现字数评价：「%s」，只许报两个数" % note)
    elif "共写" in note:
        pass_("批改结果标题只报两个数：%s" % note)
    else:
        warn.append("rewrite.note 未写「要求 X 词，共写 Y 词」（当前：%s）" % (note or "空"))
    warn.append("批改结果文本约 %d 词（含改后词，仅供参考；对外词数以 note 为准）" % words)


def check_corpus(d):
    cp = d.get("corpus") or {}
    pts = cp.get("points") or []
    if not pts:
        fail("没有专属语料")
        return
    has_model = any(it.get("origin") == "范文"
                    for p in pts for it in (p.get("items") or []))
    if has_model:
        pass_("专属语料含取自范文的句子（〔范文〕）")
    else:
        fail("专属语料没有一条标〔范文〕——学生读完范文抄不走一句")
    no_zh = [it.get("label") for p in pts for it in (p.get("items") or [])
             if "语料" in (it.get("label") or "") and not it.get("zh")]
    if no_zh:
        fail("有语料缺中文翻译：%s" % "／".join(no_zh))
    else:
        pass_("每条语料都配了翻译")
    if len(pts) < 3:
        warn.append("专属语料只有 %d 个要点，宜 3–4 个（首尾各一）" % len(pts))


def check_sections(d):
    if d.get("pros_cons") or d.get("sections"):
        warn.append("JSON 里还有 pros_cons／sections（已停用字段，脚本不渲染；建议删掉免混淆）")
    if d.get("comment"):
        fail("JSON 里有 comment 节（评语已废除）")
    for key in ("essay_personal", "essay_model"):
        blk = d.get(key) or {}
        if not blk.get("paras") and not blk.get("text"):
            fail("缺 %s（个性化范文与范文都要出）" % key)
    if (d.get("essay_personal") or {}).get("paras") and (d.get("essay_model") or {}).get("paras"):
        pass_("两篇范文都在（个性化＋教师自撰）")


def check_feedback(d):
    """11 表现反馈：每条带原文引文＋原因，待提升再带方向。"""
    fb = d.get("feedback") or {}
    good = fb.get("good") or []
    imp = fb.get("improve") or []
    if not good and not imp:
        fail("没有 feedback（表现反馈）——本版必出")
        return
    whys = [(x.get("why") or "").strip()
            for x in (d.get("score") or {}).get("dims") or []]
    for name, arr, need_fix in (("做得好", good, False), ("待提升", imp, True)):
        if not arr:
            fail("feedback 里「%s」为空" % name)
            continue
        if not 2 <= len(arr) <= 4:
            warn.append("「%s」%d 条，宜 2–4 条" % (name, len(arr)))
        for i, it in enumerate(arr, 1):
            point = (it.get("point") or "").strip()
            quote = (it.get("quote") or "").strip()
            why = (it.get("why") or "").strip()
            fix = (it.get("fix") or "").strip()
            if not point:
                fail("「%s」第 %d 条缺 point（具体做法／具体问题）" % (name, i))
            elif point in DIM_TITLES:
                fail("「%s」第 %d 条拿维度名「%s」当标题——要写具体做法或问题"
                     % (name, i, point))
            if not quote:
                fail("「%s」第 %d 条缺 quote（须结合原文或事例）" % (name, i))
            if not why:
                fail("「%s」第 %d 条缺 why（须简要说明原因）" % (name, i))
            elif why in whys:
                fail("「%s」第 %d 条的原因与给分依据原句重复" % (name, i))
            if need_fix and not fix:
                fail("「待提升」第 %d 条缺 fix（须给方向，不能只指出问题）" % i)
            blob = " ".join([point, why, fix])
            hits = [b for b in BANNED_WHY if b in blob]
            if hits:
                fail("「%s」第 %d 条含缺项式表述 %s —— 可写可不写的手法不能写成待提升"
                     % (name, i, "／".join(hits)))
            hits = [b for b in BANNED_TERM if b in blob]
            if hits:
                fail("「%s」第 %d 条含内部术语 %s" % (name, i, "／".join(hits)))
    if not bad:
        pass_("表现反馈 %d＋%d 条，均带原文引文与原因" % (len(good), len(imp)))


def check_recite(d):
    """12 背诵清单：每条标含义或使用场景，不与专属语料整句重复。"""
    rc = d.get("recite") or {}
    items = rc.get("items") or []
    if not items:
        fail("没有 recite（背诵清单）——本版必出")
        return
    if not 5 <= len(items) <= 8:
        warn.append("背诵清单 %d 条，宜 5–8 条（学生抄得完才叫清单）" % len(items))
    corpus_en = set()
    for p in (d.get("corpus") or {}).get("points") or []:
        for it in p.get("items") or []:
            if it.get("en"):
                corpus_en.add(it["en"].strip())
    n_ok = 0
    for i, it in enumerate(items, 1):
        en = (it.get("en") or "").strip()
        zh = (it.get("zh") or "").strip()
        scene = (it.get("scene") or "").strip()
        typ = (it.get("type") or "").strip()
        if not en:
            fail("背诵清单第 %d 条缺 en" % i)
        if not zh and not scene:
            fail("背诵清单第 %d 条既无含义也无使用场景" % i)
        else:
            n_ok += 1
        if not typ:
            warn.append("背诵清单第 %d 条缺 type（句子／表达／语块／句型）" % i)
        elif typ not in RECITE_TYPES:
            warn.append("背诵清单第 %d 条 type「%s」不在 %s 内"
                        % (i, typ, "／".join(RECITE_TYPES)))
        if en and en in corpus_en:
            fail("背诵清单第 %d 条与第 ⑨ 节专属语料整句重复：%s" % (i, en[:40]))
        if not (it.get("source") or "").strip():
            warn.append("背诵清单第 %d 条未标出处（自撰须标〔自撰〕并写理由）" % i)
    if n_ok == len(items):
        pass_("背诵清单 %d 条，均标含义或使用场景" % len(items))


def check_pdf(path):
    try:
        import pymupdf
    except Exception:
        warn.append("未安装 pymupdf，跳过 PDF 检查（pip install pymupdf）")
        return
    doc = pymupdf.open(path)
    n = len(doc)
    if n == 2:
        pass_("PDF 共 2 页")
    else:
        fail("PDF 共 %d 页，目标 2 页（按 report-format.md 第八节顺序砍）" % n)
    t = "\n".join(p.get_text() for p in doc)
    hits = [w for w in BANNED_PDF if w in t]
    if hits:
        fail("PDF 出现禁用表述：%s" % "／".join(hits))
    else:
        pass_("PDF 无禁用节名／小字")
    if "给分依据" in t:
        pass_("表头为「给分依据」")
    else:
        warn.append("PDF 里没找到表头「给分依据」")


def main():
    args = sys.argv[1:]
    if not args:
        print(__doc__)
        sys.exit(1)
    jpath = args[0]
    pdf = args[args.index("--pdf") + 1] if "--pdf" in args else None

    with open(jpath, encoding="utf-8") as f:
        d = json.load(f)

    check_score(d)
    check_rewrite(d)
    check_corpus(d)
    check_feedback(d)
    check_recite(d)
    check_sections(d)
    if pdf:
        check_pdf(pdf)

    name = (d.get("student") or {}).get("name", "")
    print("== %s %s ==" % (name or "（未署名）", jpath))
    for m in ok:
        print("  PASS  " + m)
    for m in warn:
        print("  WARN  " + m)
    for m in bad:
        print("  FAIL  " + m)
    print("-- %d PASS / %d WARN / %d FAIL" % (len(ok), len(warn), len(bad)))
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
