# -*- coding: utf-8 -*-
"""王泺谦 · 读后续写 16/25 详细版批改单数据

原文照录，未改一字（保留 "He said angrily." 的大写、after a hard time's work 等）。
批改结果与两篇范文均含给定段首句；词数 175 为不含段首句的实算值。
个性化范文只改语言与伏笔：动作步一步不合并、不删原有出场动作、不新增功能性台词。
范文：用户未提供参考范文，故本篇用自写范文；若用户已给，一律改用其给的范文。
"""

D = {
    "title": "读后续写",
    "name": "王泺谦",
    "score": ("16", "（满分25）"),
}

BLOCKS = [
    # ── 页眉一行（姓名／读后续写／得分）由 build 脚本按 D 自动生成，不进 BLOCKS ──

    # ── 评语：维度得分与原因都写在这里（不再单独列得分表） ──
    ("tag", "评语", ""),
    ("p", "16 分＝内容 4.5＋结构 5.5＋语言 6，落在第四档起点。你写清了从护树到结果的经过，下一步是补足伏笔、理顺几处英语表达。"),
    ("pl", "①内容（含结构）：", "内容 4.5/9，结构 5.5/6。两段从共同护树接到新叶萌出；但没写根还活着，把余光偷看写成盯着看，结尾也换了主题。第一段写出持续照料，第二段的 finally 才站得住。"),
    ("pl", "②语言：", "6/10。only to find 用得好；优先改防护物的用词、并列分句连接和过去时。"),
    ("pl", "③词数与规范：", "要求约 150 词，正文 175 词（不计段首句）。优先压缩重复表达，检查引语后的大小写和句间标点。"),

    # ── 批改结果（原文上划改，一律黑色） ──
    ("tag", "批改结果", "（要求150词，共写175词）"),
    ("fix", "One spring morning, the tree was two feet high when a goat ate all its leaves. Rakesh woke up, only to "
            "find ~~the tree without any leaves~~ **it bare** 【语义重复】. He rushed to the garden immediately, "
            "~~seeing~~ **and saw** the silly goat beside the tree 【状语衔接】. “Get away from my tree!” ~~He~~ **he** "
            "said angrily 【大小写】. ~~At the moment~~ **At that moment**, his grandpa heard the voice and "
            "walked out 【固定搭配】. He knew everything when he saw the tree. “Let's ~~manage~~ **do something** to "
            "protect it,” said Grandfather 【用词】. A few minutes later, Grandfather came back with several "
            "~~defences~~ **boards** 【用词】. “Let's ~~set it beside the tree~~ **put them round the tree**.” "
            "【代词单复数】 ~~After a hard time's work~~ **For an hour the two of them worked**, and the tree was "
            "~~protected completely~~ **safe** 【中式表达】."),
    ("fix", "Thanks to Rakesh and Grandfather's efforts, tiny new leaves finally emerged. The cherry tree "
            "~~grew well and became higher and higher~~ **grew taller and taller** 【用词】. Rakesh stared at the tree every "
            "morning, hoping small cherries would appear on the tree. Gradually, small flowers ~~grew out~~ **came "
            "out**, attracting his attention 【用词】. “Grandpa, ~~looked~~ **look** at the beautiful flowers!” "
            "【祈使句时态】 Grandfather nodded and smiled, without saying a word. Time passed quickly, "
            "**and** 【逗号粘连】 cherries finally ~~appear~~ **appeared** on the tree, big and red. Rakesh "
            "couldn't wait to taste ~~one of them, finding them~~ **one. It was** sweet and delicious 【单复数】. “It "
            "must be a lucky seed,” he thought. From then on, he ~~realize~~ **realized** that no pain, no gain "
            "【主谓一致】."),

    ("pl", "写得好的地方：", "“Rakesh woke up, only to find …”里的 only to find 用得准确，写出了醒来后意外发现树叶被吃光的转折。"),
    # 有真实框号原卷时，可将上面的 fix 换成 photo_fixes；照片不在示例里，也不生成替代图。
    # ("photo_fixes", image_path, alt_text, [(n, label, original, replacement), ...])

    ("tag", "原文解读", ""),
    ("h3", "人物", "Rakesh 真心在意小树，却怕失望；祖父沉得住气，能从根是否还活着判断树能否再长。"),
    ("h3", "处境", "山羊吃光了树叶；树看似受了重创，Rakesh 怕再失望，只用余光看。"),
    ("h3", "原文给的方案", "祖父以‘根还在’判断树还有希望；续写可顺着这一点写祖孙护住树、继续照料。"),
    ("h3", "原文给的落点", "把种子收起来不会带来好运；种下并照料它，才是把运气用起来。结尾照应 put it to use。"),

    # ── 语言提升 ──
    ("tag", "语言提升", "（只动这一句，不新增信息）"),
    ("pl", "我的原文：", "He rushed to the garden immediately, seeing the silly goat beside the tree."),
    ("pn", "基础｜顺接动作：", "He rushed to the garden and saw the goat standing beside the tree.", "（用 and 接先后发生的两件事。）"),
    ("pn", "进阶｜突出所见：", "Rushing to the garden, he spotted the goat beside the tree.", "（spotted 强调突然看见。）"),
    ("pli", "拓展① ", "rush to the door 跑向门口"),
    ("pli", "拓展② ", "spot a bird in a tree 发现树上的一只鸟"),
    ("pli", "拓展③ ", "see someone standing nearby 看见某人站在附近"),
    ("pl", "我的原文：", "At the moment, his grandpa heard the voice and walked out."),
    ("pn", "基础｜回指时间：", "At that moment Grandpa heard him and came out.", "（用 that 回指刚发生的一刻。）"),
    ("pli", "拓展① ", "just then 就在这时"),
    ("pli", "拓展② ", "hear someone shout 听见某人喊叫"),
    ("pli", "拓展③ ", "step outside 走到外面"),
    ("pl", "我的原文：", "“Let's manage to protect it,” said Grandfather."),
    ("pn", "基础｜提出建议：", "“Let's do something to protect it,” said Grandpa.", "（do something 表明准备采取行动，而不是说已经成功。）"),
    ("pli", "拓展① ", "protect the tree 保护树木"),
    ("pli", "拓展② ", "keep the goat away 不让山羊靠近"),
    ("pli", "拓展③ ", "manage to finish 设法完成了"),
    ("pl", "我的原文：", "Grandfather came back with several defences."),
    ("pn", "基础｜写具体物件：", "Grandpa came back with several boards.", "（boards 写清祖父拿来的是什么。）"),
    ("pli", "拓展① ", "carry several boards 搬几块木板"),
    ("pli", "拓展② ", "come back with a tool 带着工具回来"),
    ("pli", "拓展③ ", "put up a fence 搭一道围栏"),
    ("pl", "我的原文：", "Time passed quickly, cherries finally appear on the tree, big and red."),
    ("pn", "基础｜连成并列句：", "Time passed, and big red cherries finally appeared on the tree.", "（用 and 接两分句，appeared 与 passed 保持过去时。）"),
    ("pn", "进阶｜让结果先出现：", "Before long, big red cherries appeared among the leaves.", "（用时间状语交代推进，而非另起分句。）"),
    ("pli", "拓展① ", "before long 不久以后"),
    ("pli", "拓展② ", "as the weeks passed 随着几周过去"),
    ("pli", "拓展③ ", "among the leaves 在叶丛中"),

    # ── 内容提升 ──
    ("tag", "内容提升", "（在原文基础上改，情节不动）"),

    ("h3", "细节丰富"),
    ("pl", "我的原文：", "He knew everything when he saw the tree."),
    ("pn", "内容提升：", "He took one look at the bare tree, then knelt down and scraped the soil away with his "
                        "fingers.", "（动作、伏笔）"),
    ("pl", "修改原因：", "原句用“他全明白了”交代祖父的判断，读者看不到依据——他凭什么知道树还救得回来？"
                        "改成“看一眼＋扒开土”两个动作，判断就有了凭据。"
                        "更重要的是，原文“根还在”这条伏笔正好落在这里：这是祖父后面能安慰 Rakesh 的全部前提。"),

    ("h3", "细节丰富"),
    ("pl", "我的原文：", "After a hard time's work, the tree was protected completely."),
    ("pn", "内容提升：", "The two of them worked until the sun went down, and the tree stood safe inside a ring of "
                        "boards.", "（动作、时长）"),
    ("pl", "修改原因：", "一整天被压成 a hard time's work，读不出“从早干到晚”。换成 until the sun went down，"
                        "劳作的长度才看得见，第二段“终于长出叶子”也才有分量。"
                        "completely 程度过满，且被动句尾副词读着别扭，改 safe。"),

    ("h3", "细节丰富"),
    ("pl", "我的原文：", "Rakesh stared at the tree every morning, hoping small cherries would appear on the tree."),
    ("pn", "内容提升：", "Rakesh wanted to look at it every morning, but he only stole quick glances out of the "
                        "corner of his eye.", "（心理）"),
    ("pl", "修改原因：", "原句写“每天早上盯着看”，与原文“不再直视、只用余光看”方向正好相反，这是本题最大的失分点。"
                        "改成“想看又不敢看”，孩子那点没耐心的期待才立得住；"
                        "同时 on the tree 与前句重复，可一并删去。"),

    ("h3", "出彩结尾"),
    ("pl", "我的原文：", "“It must be a lucky seed,” he thought."),
    ("pn", "内容提升：", "“It must be a lucky seed,” he said. “No,” Grandpa said, “it was lucky because we put it to "
                        "use.”", "（对话、主题）"),
    ("pl", "修改原因：", "原句停在“这一定是颗幸运的种子”，等于把幸运说成种子自带的属性；"
                        "让祖父接一句“因为它被用上了”，就把开篇那句 Nothing is lucky if you put it away 收了回来。"
                        "一句话之差，主题从“运气”翻成“使用”。"),

    ("h3", "出彩结尾"),
    ("pl", "我的原文：", "From then on, he realize that no pain, no gain."),
    ("pn", "内容提升：", "From then on, Rakesh understood that a seed is not lucky because it is kept, but because "
                        "it is used.", "（主题归纳）"),
    ("pl", "修改原因：", "no pain, no gain 讲的是“努力就有回报”，而本题讲的是“运气须被使用”，套错格言等于换了主题。"
                        "改成 kept 与 used 的对照，直接照应原文祖父那句话，且顺手改掉 he realize 的主谓错误。"),

    ("tag", "精准提升练习", "（参考答案见书末）"),
    ("p", "本篇练一个问题：两个独立分句不能只用逗号相连。下面分别用并列连词、分词和从句修正。"),
    ("pl", "1. 用 and：", "合并 Time passed quickly. Cherries finally appeared on the tree."),
    ("answer_line",),
    ("pl", "2. 用分词：", "合并 Rakesh rushed into the garden. He called for Grandpa."),
    ("answer_line",),
    ("pl", "3. 用 when 从句：", "合并 Grandpa came back. He was carrying several boards."),
    ("answer_line",),
    ("tag", "下次写，先守这三条", ""),
    ("pli", "① ", "先列原文三处伏笔，再给每处找一句续写落点。"),
    ("pli", "② ", "第二段首句有 finally，就在前段写出时间推移和持续动作。"),
    ("pli", "③ ", "交卷前逐句查过去时、分句连接和引语标点。"),

    # ── 个性化范文 ──
    ("tag", "个性化范文", "（顺着学生原文改，情节不变）"),
    ("en", "One spring morning, the tree was two feet high when a goat ate all its leaves. Rakesh woke up and found "
           "the tree bare. He rushed out and saw the goat standing beside it. “Get away from my tree!” he shouted "
           "angrily. At that moment Grandpa heard him and came out. He took one look, then knelt and scraped the soil "
           "away with his fingers. “Let's do something to protect it,” he said. “The leaves are gone, but the roots "
           "are alive. Keep the goat away, and it will grow again.” A few minutes later Grandpa came back with "
           "several boards. “Let's put them round the tree.” They worked until the sun went down, and the tree was "
           "safe at last."),
    ("en", "Thanks to Rakesh and Grandfather's efforts, tiny new leaves finally emerged. The tree grew taller and "
           "taller. Rakesh wanted to look at it every morning, but he only stole quick glances out of the corner of "
           "his eye. Gradually small white flowers came out. “Grandpa, look at the beautiful flowers!” Grandpa nodded "
           "and smiled, without saying a word. Time passed, and big red cherries appeared among the leaves. Rakesh "
           "could not wait to taste one. It was sweet and delicious. “It must be a lucky seed,” he said. “No,” Grandpa "
           "said, “it was lucky because we put it to use.”"),

    # ── 范文 ──
    ("tag", "教师参考范文", "（自拟）"),
    ("en", "One spring morning, the tree was two feet high when a goat ate all its leaves. Rakesh ran at the goat "
           "with a stick, but it only lifted its head and trotted off, a green leaf still in its mouth. He threw the "
           "stick down and sat on the ground. “It's finished,” he said. Grandpa came out and knelt beside the tree. "
           "“Feel it,” he said. “The stem is still firm, and the roots are under the soil. What a goat eats is only "
           "what is above the ground.” That afternoon the two of them built a small fence round the tree."),
    ("en", "Thanks to Rakesh and Grandfather's efforts, tiny new leaves finally emerged. They were pale and soft, no "
           "bigger than his fingernail. Rakesh wanted to count them every morning, but Grandpa stopped him. “A watched "
           "seed grows slow,” he said. So Rakesh watered the tree once a day and then walked away. Weeks later he "
           "allowed himself to look: the leaves had covered the whole crown. Then came the flowers, and then the fruit "
           "— small, sweet, bright red, exactly as he remembered. He picked the first one and gave it to Grandpa. “Now "
           "it is lucky,” Grandpa said. “Because you did not put it away.”"),

    ("tag", "书末参考答案", ""),
    ("pli", "1. ", "Time passed quickly, and cherries finally appeared on the tree."),
    ("pli", "2. ", "Rushing into the garden, Rakesh called for Grandpa."),
    ("pli", "3. ", "When Grandpa came back, he was carrying several boards."),
]


# ────────────────────── 划改标记解析（docx / html 共用） ──────────────────────
def merged_blocks(blocks=None):
    """把「我的原文：」＋「语言提升：」两段合成一个 plp 块（段内软换行）。

    这样一组对照落在同一段里，段内不跨页（keepLines），整组一起翻页；
    又不必用 Word 的「与下段同页」——那个设置会在段落左侧印黑方块。
    """
    src = BLOCKS if blocks is None else blocks
    out, i = [], 0
    while i < len(src):
        b = src[i]
        if (b[0] == "pl" and b[1] == "我的原文：" and i + 1 < len(src)
                and src[i + 1][0] == "pl" and src[i + 1][1] == "语言提升："):
            out.append(("plp", b[1], b[2], src[i + 1][1], src[i + 1][2]))
            i += 2
            continue
        out.append(b)
        i += 1
    return out


def split_fix(text):
    """把 ~~删~~ / **改** / 【错因】 拆成 (kind, text) 序列。

    kind: txt 原文 / del 划掉的词 / ins 补上的词 / tagx 错因标签
    """
    import re
    # 标签前的空格统一换成不换行空格，标签才不会孤零零掉到下一行行首
    text = re.sub(r"[\s\u00a0]*【", "\u00a0【", text)
    out = []
    for tok in re.split(r"(~~.+?~~|\*\*.+?\*\*|【.+?】)", text):
        if not tok:
            continue
        if tok.startswith("~~") and tok.endswith("~~"):
            out.append(("del", tok[2:-2]))
        elif tok.startswith("**") and tok.endswith("**"):
            out.append(("ins", tok[2:-2]))
        elif tok.startswith("【") and tok.endswith("】"):
            out.append(("tagx", tok))
        else:
            out.append(("txt", tok))
    return out
