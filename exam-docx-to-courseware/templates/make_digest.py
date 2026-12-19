# -*- coding: utf-8 -*-
"""生成顶层 vocabulary_digest（词汇积累汇总）。
引文由程序从对应段落自动截取，保证逐字命中原文。"""
import json, re
from pathlib import Path

BASE = Path(__file__).resolve().parent   # 项目工作目录：脚本放在 <卷名> 根目录下
base = json.loads((BASE / "work/base.json").read_text(encoding="utf-8"))
pars, whole_parts = {}, []
for s in base["sections"]:
    for p in s["paragraphs"]:
        pars[p["id"]] = (s["id"], p["text"])
        whole_parts.append(p["text"])
WHOLE = " ".join(whole_parts)


def quote_of(pid, anchor, span=70):
    """在 pid 段落里找 anchor，切一段逐字引文"""
    sid, text = pars[pid]
    i = text.find(anchor)
    if i < 0:
        raise SystemExit("引文锚点不在段落 %s: %r" % (pid, anchor))
    a = max(0, i - span)
    b = min(len(text), i + len(anchor) + span)
    # 向两侧贴齐到空格，避免切在词中间
    while a > 0 and text[a - 1] not in " .;:,—":
        a -= 1
    while b < len(text) and text[b] not in " .;:,—":
        b += 1
    q = text[a:b].strip()
    assert q in text, "quote 不是原文子串"
    return sid, q


def cnt(w):
    return len(re.findall(r"\b" + re.escape(w) + r"\b", WHOLE, re.I))


def HF(word, pos, meaning, family, pid, anchor):
    sid, q = quote_of(pid, anchor)
    return {"word": word, "pos": pos, "meaning": meaning,
            "family": [{"word": w, "pos": p, "meaning": m} for w, p, m in family],
            "count": cnt(word), "section": sid, "paragraph_id": pid, "quote": q}


def NM(word, common, here, tip, pid, anchor):
    sid, q = quote_of(pid, anchor)
    return {"word": word, "common": common, "here": here, "tip": tip,
            "section": sid, "paragraph_id": pid, "quote": q}


def PH(phrase, meaning, pid, anchor):
    sid, q = quote_of(pid, anchor)
    return {"phrase": phrase, "meaning": meaning, "section": sid, "paragraph_id": pid, "quote": q}


high = [
    HF("competition", "n.", "比赛；竞赛；竞争", [("compete", "v.", "竞争；参赛"), ("competitive", "adj.", "有竞争力的"), ("competitor", "n.", "竞争者；对手")], "A-p3", "An international public speaking competition"),
    HF("deliver", "v.", "发表（演讲）；递送；传送", [("delivery", "n.", "递送；演讲方式"), ("deliverable", "adj.", "可交付的")], "A-p8", "must write and deliver a speech"),
    HF("prestigious", "adj.", "享有盛誉的；有声望的", [("prestige", "n.", "声望；威信")], "A-p14", "Prestigious international competition"),
    HF("faith", "n.", "信任；信念；信仰", [("faithful", "adj.", "忠实的；忠诚的"), ("faithfully", "adv.", "忠实地")], "B-p2", "a completely unhealthy faith in people"),
    HF("relieved", "adj.", "感到宽慰的；如释重负的", [("relieve", "v.", "减轻；缓解"), ("relief", "n.", "宽慰；缓解")], "B-p5", "shades of relieved"),
    HF("enhance", "v.", "提高；改善；增强", [("enhancement", "n.", "提高；改善")], "C-p3", "may enhance aspects of education"),
    HF("substitute", "n.", "替代品；代替者", [("substitution", "n.", "替换；代替"), ("substitutable", "adj.", "可替代的")], "C-p3", "an effective substitute for humans"),
    HF("persist", "v.", "持续存在；顽固地留存", [("persistent", "adj.", "持续的；坚持不懈的"), ("persistence", "n.", "坚持；持续")], "C-p5", "the same problem persists"),
    HF("interactivity", "n.", "互动性；交互性", [("interact", "v.", "互动；交流"), ("interactive", "adj.", "互动的"), ("interaction", "n.", "互动；相互作用")], "C-p5", "no genuine interactivity"),
    HF("proliferation", "n.", "激增；大量涌现", [("proliferate", "v.", "激增；迅速繁殖")], "C-p6", "the proliferation of AI-fueled platforms"),
    HF("customize", "v.", "定制；按个人需要调整", [("customized", "adj.", "定制的"), ("customization", "n.", "定制；个性化设置")], "C-p6", "bots can customize teaching"),
    HF("atmosphere", "n.", "大气层；（特定环境的）气氛", [("atmospheric", "adj.", "大气的；有氛围的")], "D-p1", "in our atmosphere"),
    HF("nonprofit", "adj.", "非营利的", [("profit", "n.", "利润；收益"), ("profitable", "adj.", "有利可图的")], "D-p7", "Mati Carbon is a nonprofit company"),
    HF("motivation", "n.", "动机；积极性", [("motivate", "v.", "激励；成为……的动机"), ("motivated", "adj.", "有积极性的")], "S-p3", "studies success and motivation"),
    HF("enable", "v.", "使能够；促成", [("able", "adj.", "能够的"), ("ability", "n.", "能力")], "S-p6", "enable your success"),
    HF("afford", "v.", "买得起；负担得起", [("affordable", "adj.", "负担得起的")], "E-p1", "Unable to afford her $749 ticket"),
    HF("exemplary", "adj.", "模范的；典范的", [("example", "n.", "例子；榜样"), ("exemplify", "v.", "作为……的典型")], "G-p2", "exemplary (模范的) members"),
    HF("enduring", "adj.", "持久的；长久的", [("endure", "v.", "忍耐；持续"), ("endurance", "n.", "忍耐力；耐久性")], "G-p3", "made enduring contributions"),
]

newm = [
    NM("deliver", "v. 递送，投递（包裹、信件）", "v. 发表，演讲",
       "deliver a speech / a talk 时必为「发表」，与邮递无关。", "A-p8", "deliver a speech"),
    NM("official", "adj. 官方的；正式的（文件、声明）", "adj. 正规的，有执照的（出租车）",
       "修饰车、机构时 official 表示「正规营运的」，与 non-official cab 相对。", "B-p2", "an official cab, a white one"),
    NM("faith", "n. 信仰；宗教信仰", "n. 信任，信赖",
       "have faith in sb/sth 是「信任某人」，不是宗教意义上的信仰。", "B-p2", "faith in people"),
    NM("approaches", "v. 接近；靠近（approach 的第三人称单数）", "n. 方法，途径（复数）",
       "前面有 these/other 等限定词时多为名词「方法」；作动词时后面接宾语。", "C-p4", "nonhuman approaches boring"),
    NM("substitute", "v. 代替，替换", "n. 替代品，代替者",
       "be a substitute for sth 中 substitute 是名词；substitute A for B 才是动词。", "C-p3", "substitute for humans"),
    NM("grasp", "v. 抓住，握紧", "v. 理解，领会",
       "宾语是 concept / idea / meaning 这类抽象名词时，grasp 意为「弄懂」。", "S-p2", "concepts they didn’t grasp"),
    NM("attribute", "n. 属性，特征", "v. 把……归因于",
       "attribute A to B 是动词用法；名词 attribute 常与 quality 并列。", "S-p4", "attribute those failures to their inherent"),
    NM("grace", "n. 优雅，优美（举止、动作）", "n. 恩典，恩惠；善意",
       "与 comes to us / from a stranger 连用时，指他人给予的善意。", "E-p5", "grace comes to us"),
]

phr = [
    PH("get involved in", "参与，投身于", "A-p5", "get involved in your country"),
    PH("paid off", "（努力、信念等）得到回报，奏效", "B-p2", "it had paid off"),
    PH("keep a close eye on", "密切关注，盯紧", "C-p7", "keep a close eye on whether students"),
    PH("carbon credits", "碳信用（企业购买用以抵消自身排放的额度）", "D-p7", "sells “carbon credits”"),
    PH("carbon neutral", "碳中和的（排放量与抵消量相抵）", "D-p7", "carbon neutral (碳中和)"),
    PH("growth mindset", "成长型思维（相信能力可通过努力发展）", "S-p1", "growth mindset is the belief"),
    PH("fixed mindset", "固定型思维（认为能力天生固定、无法改变）", "S-p4", "a fixed mindset believes that abilities are set"),
    PH("come to one’s rescue", "前来救助，帮某人解围", "E-p1", "came to his {{43}}"),
    PH("be seized with joy", "欣喜若狂", "E-p4", "with joy"),
    PH("back down", "退缩，让步，放弃原有立场", "G-p5", "they never backed down"),
]

digest = {
    "note": ("本卷精选语言点，按「阅读高频词（按词族）／熟词生义／词组」三类汇总，只收本卷讲过的词。"
             "高频词的取舍参考所提供 3500 与核心688词表，并再经一道难度与考频筛选：只留高二学生值得记、"
             "易混或高考常考的点，初中已掌握的具体名词与专名不收。"),
    "cap": 40,
    "scan": False,
    "high_frequency": high,
    "new_meaning": newm,
    "phrases": phr,
}
total = len(high) + len(newm) + len(phr)
(BASE / "work/digest.json").write_text(json.dumps(digest, ensure_ascii=False, indent=1), encoding="utf-8")
print("high=%d new_meaning=%d phrases=%d total=%d (cap=%d)" % (len(high), len(newm), len(phr), total, digest["cap"]))
assert total <= digest["cap"]
