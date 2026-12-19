# -*- coding: utf-8 -*-
"""样板篇：完形记叙文（15 空 / 5 段 / 285 词），本技能的可运行样例。

换文章时**复制本文件改内容**，不要从零写 dict。
字段说明见 references/07-数据与交付.md；空型配比按 508 篇真题实测（见 references/00）。

本篇为自撰示范稿（无版权问题），体例与真实外刊改编完全一致：
原文（自撰 780 词／11 段）→ 删并成卷面稿 → 15 空 → 逐空解析。

    PY=~/.workbuddy/binaries/python/envs/default/bin/python
    $PY scripts/check_cloze.py --data scripts/demo/art_demo.py
    $PY scripts/make_cloze_sheet.py --data scripts/demo/art_demo.py --out /tmp/样卷.docx --both
"""

NO = "D-1"
TITLE = "The Rusted Bicycle"
TITLE_CN = "那辆生锈的自行车"
TYPE = "完形｜记叙文（成长·陌生人）"
SRC = "示范样篇（自撰）｜原稿 780 词／11 段"
CITE = "The Rusted Bicycle｜示范样篇｜780 词／11 段 → 285 词／5 段｜15 空"

# 一句话情节弧（讲评时的第一句话）
ARC = ("女孩想骑车上学 → 车锈死了，自己修不成 → 修车人 Arlo 只教不动手 → 她连来三个下午、磨破手也不放弃 → "
       "开学第一天骑到学校，不再解释这辆车有多旧。")

# 主题母题（高考完形高频六类：成长／亲情／善意／坚持／责任／人与自然）
THEME = "成长＋陌生人的善意：真正的帮助不是替你做完，而是让你自己做完。"

# 全文情感曲线（一句话，讲评时用来串 15 个空）
FEEL = "怕被拒绝（P1）→ 无从下手（P2）→ 被当成「还有救」（P3）→ 挫败到底（P4）→ 不必解释的坦然（P5）"

STRUCT_ONE = ("一条单向度的时间线：八月的最后一个周六（开口求助）→ 车为什么坏（障碍）→ 修车人只教不替（转折）→ "
              "三个下午的代价（坚持）→ 开学第一天（结果）。全篇没有一句议论，主题靠「他不动手」与「她自己动手」的对照说完。")

STRUCT_INTRO = ("记叙文完形的空位必须贴着情节走。<b>P1 的空在「求助的动作」上，P2 的空在「障碍的形态」上，"
                "P3 的空在「转折的那句话」上，P4 的空在「代价」上，P5 的空在「结果的态度」上</b>——"
                "空挪出这条线，就只能考搭配了。")

STRUCT_ROWS = [
    ["P1", "开口：带着一辆旧车求助", "八月底最后一个周六，Maya 把祖父的旧车推到唯一还开着的修车铺；师傅正要关门；她答应过自己九月骑车上学；只剩十天、车几乎推不动、也没钱换新的", "时间状语开场＋ready to close 制造紧迫"],
    ["P2", "障碍：车坏在哪", "车在祖父去世后一直搁在车库；链条锈成一团；两个轮胎都瘪了；她看了几小时视频，第一次动手只落得一手黑油", "since 交代时间跨度；but 引出失败"],
    ["P3", "转折：只教不替", "Arlo 没有笑她，弯腰把耳朵贴近车链，说「车没死，只是累了」；教她泡油、拉布条直到链节发亮；从不把工具从她手里拿走", "直接引语是全篇的转折句"],
    ["P4", "代价：三个下午", "周一又来，周二又来；手上见血、牛仔裤毁了、坐在台阶上哭；Arlo 递水不说话；她再拿起扳手，他只点了点头", "and again／once 累积；said nothing 复现克制"],
    ["P5", "结果：骑到学校", "开学第一天她骑车到校；铃声响起，有男生回头看她；她不为「车架比母亲还老」作任何解释；把手上四十年的痕迹还在；她继续骑，链条一路在唱", "offered no explanation 与 rode on 对照"],
]

# ── 卷面稿：[[n]] 会被渲染成 __n__，空号必须 1–15 连续 ───────────────────
ADAPTED = [
    "On the last Saturday of August, Maya pushed her grandfather’s old bicycle to the only repair shop still open. "
    "A man in a dirty coat was [[1]] his hands on a cloth, ready to close. "
    "Maya had [[2]] herself she would ride the bike to school in September. "
    "With ten days left and a bike that barely rolled, that promise felt [[3]]. "
    "She had no money for another one.",

    "The bicycle had stood in the garage since her grandfather died, and its chain had [[4]] into a knot of orange rust. "
    "Both tires were [[5]]. "
    "Maya had watched hours of videos, but her first [[6]] left black oil on her hands. "
    "Nothing would turn.",

    "Arlo did not laugh; he [[7]] and put his ear to the chain. "
    "“This bike isn’t dead,” he said. “It’s just [[8]].” "
    "Then he showed her how to put the chain in oil and pull a cloth through it until the [[9]] shone. "
    "He never took the tools from her hands; he stood behind her and waited.",

    "Maya returned on Monday, and again on Tuesday. "
    "There was [[10]] on her fingers. "
    "Her jeans were ruined, and once she sat on the step and [[11]]. "
    "Arlo brought her water and said nothing, and when she picked up the spanner again, he [[12]] nodded. "
    "It was the only answer he had been waiting for.",

    "On the first day of term, Maya rode the bicycle to school, and the bell [[13]] twice at the corner as a boy turned to stare. "
    "She offered no [[14]] for the frame being older than her mother. "
    "The [[15]] on the bars had been there for forty years. "
    "She rode on, and the chain sang all the way.",
]

# ── 加工台账（原稿 → 卷面稿）────────────────────────────────────────────
CUTS = [
    ["1", "删次要人物", "原稿 P2–P4 里母亲两次劝她「买辆新的」，整段删去", "母亲的态度会与 Arlo 形成第二条对照线，15 空撑不了两条线"],
    ["2", "并背景段", "原稿 P2–P3（祖父去世、车在车库放了多久、她小时候坐过这辆车）并成一句 since her grandfather died", "背景只需交代「为什么这辆车不能换」，一句就够"],
    ["3", "删景物描写", "原稿 P1 的午后光线、蝉声、柏油路面反光三段景物", "景物不承载情节，删掉不影响时间线"],
    ["4", "压缩教学段", "原稿 P5–P6 写 Arlo 教她拆链、上油、调刹车、校车把共 2 段", "只留「泡油＋拉布条直到发亮」一个工序，一个工序足以支撑「他自己不动手」"],
    ["5", "删对话", "原稿 Arlo 关于「修车和养狗一样」的 4 轮对话", "长对话会打断时间线，且会提前点明主题"],
    ["6", "合并挫败", "原稿 P7–P8 的两处挫败（车链又掉、她把螺母拧滑）并为一句 blood on her fingers／jeans were ruined"],
    ["7", "改结尾", "原稿 P11（她后来把车漆成蓝色、挂在墙上）删去，改为 she rode on", "完形需要一个「当下完成」的收束，不能跳到多年以后"],
]

# ── 挖空台账（每个空的命题理据，教师版原样印出）──────────────────────────
LEDGER = [
    ["1", "动词", "drying", "P1", "dirty coat 与 cloth 同现，动手擦手", "开场：正要关门"],
    ["2", "动词", "promised", "P1", "后文 that promise 复现同一词根", "动机：她给自己的承诺"],
    ["3", "形容词", "silly", "P1", "十天＋车推不动＋没钱换新，三证同向", "悬念：这个承诺还可笑吗"],
    ["4", "动词", "turned", "P2", "turn into a knot of rust，锈成团的变化", "障碍：锈死的链条"],
    ["5", "形容词", "flat", "P2", "与 P1 的 barely rolled 跨段呼应", "障碍：骑不动的直接原因"],
    ["6", "名词", "attempt", "P2", "watched hours of videos 与 but 的落差", "障碍：自己试过、失败过"],
    ["7", "动词", "bent", "P3", "put his ear to the chain 要求俯身，且后文 stood 已占用", "转折：他先看车、不看她"],
    ["8", "形容词", "tired", "P3", "isn’t dead 的反义对照，拟人", "转折句：车没死"],
    ["9", "名词", "links", "P3", "pull a cloth through it：布条穿过的只有链条，擦亮的是链节", "转折：她能做成的第一件事"],
    ["10", "名词", "blood", "P4", "连拧三个下午的扳手＋ruined jeans，代价落到手上", "代价：手上见血"],
    ["11", "动词", "cried", "P4", "前两句连破两处，情绪到底；后文递水", "代价：情绪崩点"],
    ["12", "副词", "merely", "P4", "said nothing 的复现，只做一个动作", "代价：他不劝、只点头"],
    ["13", "动词", "rang", "P5", "bell 与 twice 搭配，校园场景常识", "结果：开学第一天"],
    ["14", "名词", "explanation", "P5", "offered no … for ＋ 后一句 forty years 的理由", "结果：她选择不解释"],
    ["15", "名词", "marks", "P5", "forty years 与 frame older than her mother，旧车留下的痕迹", "结果：旧痕成为勋章"],
]

# ── 15 空题目 ─────────────────────────────────────────────────────────
QUIZ = dict(
    kind="cloze",
    opts=[
        ["A. washing", "B. drying", "C. holding", "D. warming"],
        ["A. reminded", "B. convinced", "C. warned", "D. promised"],
        ["A. silly", "B. distant", "C. heavy", "D. sudden"],
        ["A. broken", "B. fallen", "C. turned", "D. grown"],
        ["A. soft", "B. flat", "C. loose", "D. thin"],
        ["A. attempt", "B. lesson", "C. repair", "D. choice"],
        ["A. stood", "B. sat", "C. stepped", "D. bent"],
        ["A. old", "B. weak", "C. tired", "D. slow"],
        ["A. tires", "B. wheels", "C. links", "D. wires"],
        ["A. blood", "B. dust", "C. water", "D. paint"],
        ["A. stopped", "B. cried", "C. rested", "D. laughed"],
        ["A. gently", "B. finally", "C. proudly", "D. merely"],
        ["A. rang", "B. broke", "C. fell", "D. stopped"],
        ["A. decision", "B. argument", "C. explanation", "D. instruction"],
        ["A. pictures", "B. marks", "C. numbers", "D. stickers"],
    ],
    ans=["B", "D", "A", "C", "B", "A", "D", "C", "C", "A", "B", "D", "A", "C", "B"],
    bl=[
        dict(kind="动词辨析", plot="开场·正要关门", loc="P1",
             quote="A man in a dirty coat was ___1___ his hands on a cloth, ready to close.",
             chain="同句给了两件实物：coat 上有油污、手里有一块 cloth（抹布），ready to close 说明他刚干完活收摊——动作只能是「用布把手擦干」。",
             errs=[["A", "washing 要用水，本句只有一块干抹布；修车铺关门前也没有水盆可洗。", "搭配不当"],
                   ["C", "holding his hands 是「捧着手」，与 ready to close 的收摊动作无关。", "语义偏差"],
                   ["D", "warming 是「暖手」，八月的午后无此需要，全篇也无一处提冷。", "无据"]],
             trap="先看手里有什么：cloth 是抹布，不是水盆。"),
        dict(kind="动词辨析（跨句复现）", plot="动机·她给自己的承诺", loc="P1",
             quote="Maya had ___2___ herself she would ride the bike to school in September.",
             chain="promise oneself 是「对自己许诺」的固定搭配；下一句 that promise felt silly 直接把名词 promise 复现出来，等于给了回读的路。",
             errs=[["A", "remind oneself 是「提醒自己」，提醒的是已知的事，不能引出「九月骑车上学」这个新决定。", "词义偏差"],
                   ["B", "convince oneself 是「说服自己相信」，宾语应是「某事成立」，接 would ride 的将来动作不搭。", "搭配不当"],
                   ["C", "warn oneself 是「警告自己」，语气是避险，与后面「骑车上学」的期待相反。", "语气不符"]],
             trap="下一句的 promise 就是答案的复印件——记叙文的空常在下一句留了同一个词根。"),
        dict(kind="形容词辨析", plot="悬念·承诺还可笑吗", loc="P1",
             quote="With ten days left and a bike that barely rolled, that promise felt ___3___.",
             chain="三个证据同向：只剩十天、车几乎推不动、家里没钱换新的。在这种条件下还许诺九月骑车上学，这个承诺在当事人心里只能显得「可笑、不切实际」。",
             errs=[["B", "distant 是「遥远的」，十天并不远，且下句 no money 说的是现实困难，不是距离。", "词义偏差"],
                   ["C", "heavy 是「沉重」，可形容压力，但 with…barely rolled 指向的是「不现实」，不是「压抑」。", "词义偏差"],
                   ["D", "sudden 是「突然的」，承诺是几天前许下的，句中无一处交代「突然」。", "无据"]],
             trap="形容词空先找「情绪的方向」：三证都指向做不到，方向是自嘲。"),
        dict(kind="动词辨析", plot="障碍·锈成团的链条", loc="P2",
             quote="its chain had ___4___ into a knot of orange rust.",
             chain="into a knot 是状态变化的结果，turn into 才表示「变成一团」；orange rust 是变化的终点，不是被打碎的对象。",
             errs=[["A", "broken into 是「破成」，宾语应为碎片，不能接 a knot。", "搭配不当"],
                   ["B", "fallen into 是「陷入（某种状态）」，多接 decline／silence 一类抽象名词。", "搭配不当"],
                   ["D", "grown into 是「长成」，主语应是有生命的东西或逐渐变大的物。", "语义偏差"]],
             trap="into 后面是「变成什么」，先问主语原来是链条、现在是什么。"),
        dict(kind="形容词辨析（跨段呼应）", plot="障碍·骑不动的直接原因", loc="P2",
             quote="Both tires were ___5___.",
             chain="P1 已说这辆车 barely rolled（几乎推不动），P2 给出原因：两个轮胎没气。flat 是轮胎专用词，正是「瘪」。",
             errs=[["A", "soft 是「软」，新轮胎也可以是软的，不构成骑不动的原因。", "程度不足"],
                   ["C", "loose 是「松」，用于螺丝、链条，不用于轮胎状态。", "搭配不当"],
                   ["D", "thin 是「薄」，指胎面磨损，与 barely rolled 无因果关系。", "无据"]],
             trap="轮胎的「没气」只有一个词：flat。别用 soft 含混过去。"),
        dict(kind="名词辨析", plot="障碍·自己试过、失败过", loc="P2",
             quote="Maya had watched hours of videos, but her first ___6___ left black oil on her hands.",
             chain="watched hours of videos 是「学方法」，but 一转是她「照着做」；第一次做就落得一手黑油、车还是不动——这里数的是「动手的次数」，不是结果。",
             errs=[["B", "lesson 是「课」，看视频不等于上课，且 lesson 与黑油无直接关系。", "词义偏差"],
                   ["C", "repair 是「修理」，first repair left oil 说起来通，但下文 Nothing would turn 说明这次修理没成，用 attempt 才带出「试了没成」。", "词义偏差"],
                   ["D", "choice 是「选择」，与手上的黑油无关。", "无据"]],
             trap="but 之后的 first 数的是「动手的次数」；带着失败意味的名词是 attempt。"),
        dict(kind="动词辨析", plot="转折·他先看车、不看她", loc="P3",
             quote="he ___7___ and put his ear to the chain.",
             chain="put his ear to the chain 要人降到链条的高度，站着做不到；而且后文 he stood behind her 已用了 stood，此处不能重复。",
             errs=[["A", "stood 是站着，站着耳朵够不到车链；且与后文 he stood behind her 撞词。", "语义反向"],
                   ["B", "sat 是坐下，修车铺门口没有可坐处，坐下也听不清链条。", "无据"],
                   ["C", "stepped 是「迈步」，与 put his ear to the chain 无搭配关系。", "搭配不当"]],
             trap="动作串要能一气做完：先弯腰，耳朵才到得了链条。"),
        dict(kind="形容词辨析（拟人·转折句）", plot="转折句·车没死", loc="P3",
             quote="“This bike isn’t dead,” he said. “It’s just ___8___.”",
             chain="isn’t dead 与 just 后面的词构成一组对照：不是「死了」，只是「累了」——需要的是一次保养，不是报废。tired 既承接 dead 的拟人，又给出「还能救」的判断。",
             errs=[["A", "old 是事实（车比母亲还老），但它不是「不死」的理由，反而更像判死刑。", "逻辑断裂"],
                   ["B", "weak 是「虚弱」，指力气不足，车没有力气可谈，且弱到极点仍要报废。", "语义偏差"],
                   ["D", "slow 是「慢」，车此刻根本不动，不是慢。", "语义偏差"]],
             trap="引号里是一组对照：dead 的反面在语境里不是 old，是「需要休息」。"),
        dict(kind="名词辨析", plot="转折·她能做成的第一件事", loc="P3",
             quote="pull a cloth through it until the ___9___ shone.",
             chain="布条穿过的是链条，来回拉的动作落在链条的每一节上；until 后面接「擦到什么程度」——链条的节被擦亮，正是除锈成功的可见标志。",
             errs=[["A", "tires 是轮胎，布条不是从轮胎里穿过去的，擦轮胎也发不了亮。", "搭配不当"],
                   ["B", "wheels 是车轮，与 pull a cloth through it 的宾语（链条）不是一回事。", "搭配不当"],
                   ["D", "wires 是线缆，这辆车没有线缆需要擦，位置也不在链条上。", "无据"]],
             trap="先问「布条是从什么里面穿过去的」：能穿过去、又有节可数的是链条。"),
        dict(kind="名词辨析", plot="代价·手上见血", loc="P4",
             quote="There was ___10___ on her fingers.",
             chain="三个下午都在拧扳手：前文 spanner、后文 ruined jeans 都是体力代价；手在铁件上磨，落到手指上的只能是血。",
             errs=[["B", "dust 是灰尘，擦掉就没事，构不成「代价」。", "程度不足"],
                   ["C", "water 是水，全篇没有一处交代她碰水。", "无据"],
                   ["D", "paint 是油漆，修车铺这一段没有任何上漆的动作。", "无据"]],
             trap="这一段在数「代价」：手指上出现的东西，必须是能让她坐在台阶上哭的那种。"),
        dict(kind="动词辨析", plot="代价·情绪崩点", loc="P4",
             quote="Her jeans were ruined, and once she sat on the step and ___11___.",
             chain="前两句连着两处损失（手见血、裤子毁了），once 引出情绪的总爆发；下一句 Arlo brought her water and said nothing 是对「哭」的反应——递水、不说话。",
             errs=[["A", "stopped 是「停下」，停在「坐在台阶上」中间，句子不成立。", "搭配不当"],
                   ["C", "rested 是「歇一会儿」，与 ruined jeans、递水安慰的语境不符。", "程度不足"],
                   ["D", "laughed 与全文的挫败线相反，且下一句不会因笑而递水。", "语义反向"]],
             trap="先看下一句别人怎么反应：递水、不说话，是对哭的反应。"),
        dict(kind="副词辨析（复现）", plot="代价·他不劝、只点头", loc="P4",
             quote="he ___12___ nodded. It was the only answer he had been waiting for.",
             chain="上一句 said nothing 已经定了他的方式：不劝、不解释。她再拿起扳手时，他「只是」点了一下头，紧接的 It was the only answer he had been waiting for 点明他等的就是她自己动手——merely 把「只做一个动作」写足。",
             errs=[["A", "gently 写的是「温和的方式」，与「不劝不说」的克制不是同一件事。", "词义偏差"],
                   ["B", "finally 是「终于」，会读成他一直盼着她回来，而本句落点是「他等的就是她自己动手」。", "语气不符"],
                   ["C", "proudly 是「骄傲地」，把注意力拉到他自己的情绪上，而本句落点在她的动作上。", "语气不符"]],
             trap="上一句 said nothing 是这一空的注释：不劝、不说，只点一下头。"),
        dict(kind="动词辨析", plot="结果·开学第一天", loc="P5",
             quote="the bell ___13___ twice at the corner as a boy turned to stare",
             chain="bell 与 twice 是固定语义场：铃响两次。这一句同时交代场景（校园、路口）与别人的目光（a boy turned to stare），为下一句「不解释」铺垫。",
             errs=[["B", "broke 是「坏了」，铃坏了不会有 twice。", "语义反向"],
                   ["C", "fell 是「掉下来」，与 twice 不搭。", "搭配不当"],
                   ["D", "stopped 是「停了」，与 twice 的两次相矛盾。", "语义反向"]],
             trap="bell＋twice 只可能是 rang；这一空是全篇的送分空。"),
        dict(kind="名词辨析", plot="结果·她选择不解释", loc="P5",
             quote="She offered no ___14___ for the frame being older than her mother.",
             chain="offered no … for 后面接的是「为某事给出的说法」；下一句 forty years 又把「这车为什么这么旧」讲了一遍——她手里有理由，只是一句都不说，与结尾 she rode on 对照。",
             errs=[["A", "decision 是「决定」，offer no decision for the frame 不成立，决定也不解释车龄。", "搭配不当"],
                   ["B", "argument 是「争论」，全篇没有第二个人跟她争这件事。", "无据"],
                   ["D", "instruction 是「指示」，她既不接受指示也不发出指示。", "无据"]],
             trap="offered no ___ for + 名词：这个位置只放「说法／理由」，不放「决定」。"),
        dict(kind="名词辨析", plot="结果·旧痕成为勋章", loc="P5",
             quote="The ___15___ on the bars had been there for forty years.",
             chain="forty years 与 frame older than her mother 同指这辆车的年纪；旧车把上留了四十年的，只能是磨出来的痕迹（marks）。",
             errs=[["A", "pictures 是「图画」，车把上不会有存了四十年的画。", "无据"],
                   ["C", "numbers 是「数字」，与 forty years 的「痕迹」无关。", "无据"],
                   ["D", "stickers 是「贴纸」，贴纸会掉、会换，不可能原样留四十年。", "语义偏差"]],
             trap="四十年不变的东西是「磨出来的痕迹」，不是贴上去的东西。"),
    ],
)

NOTES = [
    ("spanner", "n.", "扳手，英式用词", "she picked up the spanner again"),
]

# ── 自检用的声明值（check_cloze 会自己算，这里只写人工判断项）────────────────
SELF = dict(
    band="285 词／5 段／15 空；配比 动词 6／名词 5／形容词 3／副词 1（按 508 篇真题实测口径）",
    d_layer="语篇层 5 空：第 3 空（十天·推不动·没钱，三证同向）、第 5 空（跨段呼应 barely rolled）、"
            "第 8 空（dead 的反义对照）、第 12 空（上一句 said nothing 的复现）、"
            "第 14 空（与结尾 she rode on 对照）",
    phrase_blank="短语空 0 个：15 空全是单词，无固定搭配题",
    why="选这一篇是因为它有一条单向时间线和一次「他人介入」的转折，正好给 15 空留出 3／3／3／3／3 的等分布；"
        "删掉了母亲这条副线（会与 Arlo 争夺主题）与全部景物描写（不承载情节），把两处挫败并为一句，"
        "使 P4 成为全篇的代价段。",
)

ARTS = [
    dict(
        no=NO, title=TITLE, title_cn=TITLE_CN, type=TYPE, src=SRC, cite=CITE,
        arc=ARC, theme=THEME, feel=FEEL,
        struct_one=STRUCT_ONE, struct_intro=STRUCT_INTRO, struct_rows=STRUCT_ROWS,
        adapted=ADAPTED, cuts=CUTS, ledger=LEDGER,
        kind="cloze", quiz=QUIZ, notes=NOTES, self_check=SELF,
    ),
]
