# -*- coding: utf-8 -*-
"""读后续写评分卡 / 报告自检（SunSanwu-continuation-grading · rubric-25 v1.3）。

用法：
    python check_report.py 评分卡.yaml            # 只查评分卡
    python check_report.py 评分卡.yaml 报告.md     # 再查十一板块是否齐全

查七件事：
  ① 各二级指标的 max 配额 == A9 / B6 / C10
  ② 每条 evidence / reason / next_step 非空（next_step 过短视为没写）
  ③ base == A+B+C，total == clamp(base + D - penalty, 0, 25)，run_X 总分 == 分项之和
  ④ diff / final_total 算法正确；diff > 4 必须进 needs_human_review 且 final_total 为 null
  ⑤ base ∈ [10,19] 时 confidence ∈ {medium, low}
  ⑥ 跨档（base 档位与最终档位不同）时 cross_band_trigger 非空
  ⑦ 给了 md 时，十一板块标题齐全

v1.1 起另查两件（WARN 级，不 FAIL，保旧卡兼容）：
  ⑧ plot_dossier（原文情节档案）是否填写——情节审查先建档再审文
  ⑨ veto_check（否决项快检 V1—V6）是否齐全；hit: true 必须写 note

v1.3 起再加一条（WARN 级）：
  ⑩ 报告含升格范文板块时，评分卡应有 model_essay_check 自查块；
     任一钩为 false 时 note 必须写清原因（升格范文先过自查再交付，plot-review.md §9）
     第五钩 opening_contract 为段首句衔接（opening-check.md §7），缺此项只 WARN 不判错；

接受的 rubric_version：v1.0 / v1.1 / v1.2 / v1.3（旧版给升级提示 WARN）。
全绿打印 PASS；有错逐条列 FAIL，退出码 1。
"""
import argparse
import math
import re
import sys

try:
    import yaml
except ImportError:
    sys.exit("缺 PyYAML：pip install pyyaml")

MAX = {  # 二级指标配额，改这里等于改标准，须同步 rubric-25.md
    "A_content": {"A1": 2, "A2": 2, "A3": 2, "A4": 2, "A5": 1},
    "B_structure": {"B1": 2, "B2": 1.5, "B3": 1.5, "B4": 1},
    "C_language": {"C1": 2, "C2": 2, "C3": 2.5, "C4": 2.5, "C5": 1},
}
DIM_MAX = {"A": 9, "B": 6, "C": 10}
PLOT_ITEMS = ["题眼兑现", "伏笔回收", "转变台阶数", "两段接缝", "人称与视角一致性", "主题升华落点"]
SECTIONS = ["总览卡", "四维得分", "情节审查", "亮点", "待改进",
            "逐句修改", "三档", "升格范文", "针对性练习", "提升计划", "人工复核"]


def rhu(x):  # round half up
    return math.floor(x + 0.5)


def band_of(total):
    if total >= 21:
        return "第五档"
    if total >= 16:
        return "第四档"
    if total >= 11:
        return "第三档"
    if total >= 6:
        return "第二档"
    return "第一档"


def clamp(x, lo=0, hi=25):
    return max(lo, min(hi, x))


def nonempty(v):
    if v is None:
        return False
    if isinstance(v, str):
        return bool(v.strip())
    if isinstance(v, list):
        return len(v) > 0 and all(isinstance(i, str) and i.strip() for i in v)
    return False


def main():
    ap = argparse.ArgumentParser(description="读后续写评分卡与报告自检")
    ap.add_argument("card", help="YAML 评分卡")
    ap.add_argument("report", nargs="?", help="人读版报告 md（可选）")
    a = ap.parse_args()

    with open(a.card, encoding="utf-8") as f:
        doc = yaml.safe_load(f)
    errs, warns = [], []

    # ---------- meta ----------
    meta = doc.get("meta") or {}
    if meta.get("rubric_version") not in ("v1.0", "v1.1", "v1.2", "v1.3"):
        errs.append("meta.rubric_version 应为 \"v1.3\"（当前：%r）" % meta.get("rubric_version"))
    elif meta.get("rubric_version") in ("v1.0", "v1.1", "v1.2"):
        warns.append("rubric_version 为旧版 %s——当前 v1.3（v1.1 新增 plot_dossier/veto_check 情节审查前置块；v1.2 新增 YAML 书写纪律／先分项后总分／誊录分段／否决项边界记档／词数贴红线入复核；v1.3 新增 model_essay_check 升格范文自查块与伏笔回收三式），建议升级" % meta.get("rubric_version"))
    if meta.get("source_type") != "read_continuation":
        errs.append("meta.source_type 应为 read_continuation")
    if not isinstance(meta.get("word_count"), int) or meta.get("word_count") <= 0:
        errs.append("meta.word_count 必须是 scripts/wc.py 实算的正整数，不得目测或留 0")
    if "input_complete" not in meta:
        errs.append("缺 meta.input_complete（原文/段首句是否齐全）")

    # ---------- ① ② 指标配额与非空 ----------
    dims = doc.get("dimensions") or {}
    sums = {}
    for dim, spec in MAX.items():
        node = dims.get(dim) or {}
        items = node.get("items") or []
        got = {}
        for it in items:
            if not isinstance(it, dict):
                errs.append("%s.items 里有非 dict 条目（不许只写编号，必须写全字段）" % dim)
                continue
            iid = str(it.get("id"))
            got[iid] = it
            if iid not in spec:
                errs.append("%s 出现未知指标 %s" % (dim, iid))
                continue
            if float(it.get("max", -1)) != spec[iid]:
                errs.append("%s.%s 的 max 应为 %s，实际 %s" % (dim, iid, spec[iid], it.get("max")))
            sc = it.get("score")
            if not isinstance(sc, (int, float)):
                errs.append("%s.%s 缺 score" % (dim, iid))
            elif sc < 0 or sc > spec[iid]:
                errs.append("%s.%s 的 score %s 超出 [0, %s]" % (dim, iid, sc, spec[iid]))
            for field in ("evidence", "reason", "next_step"):
                if not nonempty(it.get(field)):
                    errs.append("%s.%s 的 %s 为空——扣分必须有证据与改进方向" % (dim, iid, field))
            ns = (it.get("next_step") or "")
            if isinstance(ns, str) and 0 < len(ns.strip()) < 8:
                errs.append("%s.%s 的 next_step 过短（%r）——写不出动作就是没批" % (dim, iid, ns))
        for iid, mx in spec.items():
            if iid not in got:
                errs.append("%s 缺指标 %s（满分 %s）" % (dim, iid, mx))
        s = sum(float(it.get("score", 0)) for it in items if isinstance(it, dict))
        sums[dim] = s
        ref = node.get("subtotal")
        if isinstance(ref, (int, float)) and abs(ref - s) > 1e-6:
            errs.append("%s.subtotal 写 %s，但各项加起来是 %s" % (dim, ref, s))
        if not nonempty(node.get("next_step")):
            errs.append("%s 缺维度级 next_step" % dim)
        if dim == "B_structure" and not (node.get("scene_table") or []):
            warns.append("B_structure.scene_table 为空——B3 要求输出 Scene 切分表")

    if sums.get("A_content", 0) > DIM_MAX["A"]:
        errs.append("A 维合计 %s 超过满分 9" % sums.get("A_content"))
    if sums.get("B_structure", 0) > DIM_MAX["B"]:
        errs.append("B 维合计 %s 超过满分 6" % sums.get("B_structure"))
    if sums.get("C_language", 0) > DIM_MAX["C"]:
        errs.append("C 维合计 %s 超过满分 10" % sums.get("C_language"))

    # C 维度的错误清单不得只有总数
    cnode = dims.get("C_language") or {}
    for e in (cnode.get("error_inventory") or []):
        if isinstance(e, dict) and nonempty(e.get("type")) and not nonempty(e.get("samples")):
            errs.append("error_inventory 里 %s 只给了 count，没抽样句——§7.1 要求每类至少摘录一例" % e.get("type"))

    # D 维度
    d = dims.get("D_literacy") or {}
    adj = d.get("adjustment", 0)
    if adj not in (2, 1, 0, -1, -2):
        errs.append("D.adjustment 只能是 +2/+1/0/-1/-2，当前 %r" % adj)
    if adj != 0 and not nonempty(d.get("triggers")):
        errs.append("D 有 %s 的调节却没写 triggers——禁止凭印象给值" % adj)
    if "culture_applicable" not in d:
        warns.append("D.culture_applicable 未声明；素材无文化元素时应写 false（D3 豁免）")

    # ---------- ③ ④ 算术 ----------
    sc = doc.get("scoring") or {}
    r1, r2 = sc.get("run_1") or {}, sc.get("run_2") or {}
    for name, r in (("run_1", r1), ("run_2", r2)):
        if not r:
            errs.append("缺 %s——必须跑两轮独立自评" % name)
            continue
        dimkey = {"A": sums.get("A_content"), "B": sums.get("B_structure"), "C": sums.get("C_language")}
        for k in ("A", "B", "C", "base", "D", "penalty", "total"):
            if k not in r:
                errs.append("%s 缺字段 %s" % (name, k))
        if all(k in r for k in ("A", "B", "C", "base")):
            if abs(float(r["base"]) - (float(r["A"]) + float(r["B"]) + float(r["C"]))) > 1e-6:
                errs.append("%s.base != A+B+C" % name)
        if all(k in r for k in ("base", "D", "penalty", "total")):
            want = clamp(float(r["base"]) + float(r["D"]) - float(r["penalty"]))
            if abs(float(r["total"]) - want) > 1e-6:
                errs.append("%s.total 应为 clamp(base+D-penalty)= %s，实际 %s" % (name, want, r["total"]))
        if name == "run_1" and all(k in r for k in ("A", "B", "C")):
            for k, v in dimkey.items():
                if v is not None and abs(float(r[k]) - v) > 1e-6:
                    errs.append("%s.%s = %s，与 dimensions 里各项之和 %s 不一致" % (name, k, r[k], v))

    if all("total" in r for r in (r1, r2)):
        diff = abs(float(r1["total"]) - float(r2["total"]))
        if "diff" not in sc or abs(float(sc["diff"]) - diff) > 1e-6:
            errs.append("scoring.diff 应为 |run_1.total - run_2.total| = %s" % diff)
        nhr = doc.get("needs_human_review")
        ft = sc.get("final_total")
        if diff > 4:
            if ft is not None:
                errs.append("两轮差值 %.1f > 4，final_total 必须为 null 并转人工" % diff)
            if not nonempty(nhr):
                errs.append("两轮差值 %.1f > 4，needs_human_review 不能为空" % diff)
        else:
            want = rhu((float(r1["total"]) + float(r2["total"])) / 2)
            if ft is None:
                errs.append("两轮差值 %.1f ≤ 4，final_total 应取均值 = %s" % (diff, want))
            elif abs(float(ft) - want) > 1e-6:
                errs.append("final_total 应 = round_half_up((%.1f+%.1f)/2) = %s，实际 %s"
                            % (float(r1["total"]), float(r2["total"]), want, ft))
            # ⑥ 跨档：Step 6 的最终档位 vs Step 3–4 之前（只有 base）的档位
            pre = band_of(rhu((float(r1.get("base", 0)) + float(r2.get("base", 0))) / 2))
            post = band_of(float(ft))
            if pre != post and not nonempty(sc.get("cross_band_trigger")):
                errs.append("调节/扣分造成跨档（%s → %s），cross_band_trigger 必须逐条列出条款编号"
                            % (pre, post))
            if ft is not None and sc.get("band") != band_of(float(ft)):
                errs.append("scoring.band 应为 %s（当前 %r）" % (band_of(float(ft)), sc.get("band")))

    # ⑤ 置信度
    conf = sc.get("confidence")
    if conf not in ("high", "medium", "low"):
        errs.append("scoring.confidence 必须是 high|medium|low，当前 %r" % conf)
    for name, r in (("run_1", r1), ("run_2", r2)):
        b = r.get("base")
        if isinstance(b, (int, float)) and 10 <= b <= 19 and conf == "high":
            errs.append("%s.base=%s 落在 10–19，confidence 不得为 high，须 medium|low" % (name, b))

    # 情节六项
    pr = doc.get("plot_review") or []
    names = [str(p.get("item")) for p in pr if isinstance(p, dict)]
    for it in PLOT_ITEMS:
        if it not in names:
            errs.append("plot_review 缺「%s」" % it)
    for p in pr:
        if isinstance(p, dict) and p.get("status") not in ("ok", "warn", "fail"):
            errs.append("plot_review「%s」的 status 必须是 ok|warn|fail" % p.get("item"))

    # ⑧ ⑨ 情节审查前置块（v1.1，WARN 级）
    pd_ = doc.get("plot_dossier") or {}
    if not isinstance(pd_, dict) or not nonempty(pd_.get("core_conflict")) or not nonempty(pd_.get("theme_statement")):
        warns.append("plot_dossier（原文情节档案）未填或缺 core_conflict/theme_statement——情节审查须先建档再审文（plot-review.md §2）")
    vc = doc.get("veto_check") or []
    vc_ids = [str(v.get("id")) for v in vc if isinstance(v, dict)]
    for vid in ("V1", "V2", "V3", "V4", "V5", "V6"):
        if vid not in vc_ids:
            warns.append("veto_check 缺 %s——否决项快检须六项齐全（plot-review.md §3）" % vid)
            break
    for v in vc:
        if isinstance(v, dict) and v.get("hit") is True and not nonempty(v.get("note")):
            warns.append("veto_check「%s」hit: true 却没写 note——命中否决项必须摘录学生原句" % v.get("id"))

    # ---------- ⑦ md 十一板块 ----------
    md = None
    if a.report:
        with open(a.report, encoding="utf-8") as f:
            md = f.read()
        miss = [s for s in SECTIONS if s not in md]
        if miss:
            errs.append("报告缺板块关键词：%s（十一板块须齐全：%s）" % ("、".join(miss), "／".join(SECTIONS)))

    # ⑩ 升格范文自查（v1.3 四钩 + 2026-11-17 第五钩，WARN 级）
    mec = doc.get("model_essay_check")
    if md and "升格范文" in md:
        if not isinstance(mec, dict):
            warns.append("报告含升格范文板块，但评分卡缺 model_essay_check 自查块——升格范文先过五钩自查再交付（plot-review.md §9、opening-check.md §7）")
        else:
            for hook in ("follows_student_plot", "foreshadow_recovered", "motivation_grounded", "imagery_closed"):
                if hook not in mec:
                    warns.append("model_essay_check 缺钩 %s——四钩须齐全（顺情节/伏笔全回收/动机有据/意象闭环）" % hook)
                    break
                if mec.get(hook) is False and not nonempty(mec.get("note")):
                    warns.append("model_essay_check.%s 为 false 而 note 为空——自查未过必须写明哪条、为什么" % hook)
            # 第五钩（段首句衔接）：缺失只提示，不算错，避免旧卡一律报红
            if "opening_contract" not in mec:
                warns.append("model_essay_check 缺第五钩 opening_contract（段首句衔接）——按 opening-check.md §7 五问填：债主是否还清／末句是否需 however／有无时间刻度／新词是否过三重筛／各人称是否有动作")
            elif mec.get("opening_contract") is False and not nonempty(mec.get("note")):
                warns.append("model_essay_check.opening_contract 为 false 而 note 为空——段首句未接住必须写明哪一类债、缺在哪句")

    # ---------- 输出 ----------
    print("=" * 60)
    print("评分卡自检：%s%s" % (a.card, "  ＋ %s" % a.report if a.report else ""))
    print("=" * 60)
    print("四维合计：A %s/9　B %s/6　C %s/10　D 调节 %+d"
          % (sums.get("A_content", 0), sums.get("B_structure", 0), sums.get("C_language", 0),
             int(adj or 0)))
    if "diff" in sc and isinstance(sc.get("diff"), (int, float)):
        print("两轮差值：%.1f　最终总分：%s　档位：%s　置信度：%s"
              % (float(sc["diff"]), sc.get("final_total"), sc.get("band"), conf))
    for w in warns:
        print("WARN  " + w)
    if errs:
        print("-" * 60)
        for i, e in enumerate(errs, 1):
            print("FAIL %02d  %s" % (i, e))
        print("-" * 60)
        print("共 %d 处不合格 -> 修补后重跑" % len(errs))
        return 1
    print("-" * 60)
    print("PASS：配额/非空/算术/双轮/置信度/跨档/板块 全绿")
    return 0


if __name__ == "__main__":
    sys.exit(main())
