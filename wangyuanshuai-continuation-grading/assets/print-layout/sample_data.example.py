# -*- coding: utf-8 -*-
"""精排版样张数据（王泺谦 · 读后续写 16/25）

标记约定（供 DOCX 渲染器使用）
  [[...]]  波浪下划线：改动处
  {{n}}    上标圈号：与段末「改动对照」第 n 条对应
  ((...))  括注：亮点说明，字号更小

改写纪律（2026-11-17 教训，凡润色必守）
  1. 原文的「动作步」不许合并。一步一人一动作，压缩只能压句子，不能压步。
  2. 换人必重出名词。代词只在「连续同一人」时可用；一旦换角色，写 Grandpa / Rakesh。
  3. 不删除原文已有的「出场动作」。祖父听见→走出来→看树，三种动作各有用处。
  4. 不新增功能性台词。补的只能是原文自带的伏笔（本篇：根还在 / 运气须被使用 /
     只用余光看），且补在原文留出的空位上。
  5. 抽象换具体，不是加句。学生写 "He knew everything"，改成他做了什么的动作，
     而不是再补一句「他全明白了」。
"""

D = {
    "name": "王泺谦",
    "pen": 16.5,
    "mine": 16,
    "full": 25,
    "tag": "读后续写",

    # ① 评分维度：(维度名, 得分, 满分, 说明)
    "dims": [
        ("内容", 4.5, 9,
         "三处伏笔，两反一漏。" 
         "(1)“根还在”——P1 只写围木板、把树护住，全篇没有一处提到根，"
         "而这个细节是祖父安慰 Rakesh 的全部依据；"
         "(2)“不再直视、只用余光看”——写成 stared at the tree every morning，方向正好相反；"
         "(3)“运气须被使用”——结尾套 no pain, no gain，又用 a lucky seed 把幸运说成种子自带的属性，"
         "等于把“使用”换成了“努力”，是本篇最大的失分点。"),
        ("结构", 5.5, 6,
         "两段接缝自然，efforts 有依据（祖父扒开土看见根还活着、两人合力围树），"
         "taller → flowers → cherries 的时间线清楚，有“发现”的瞬间；"
         "P1 把一整天压成 after a hard time's work，跨度偏窄，“漫长等待”没写出来。"),
        ("语言", 6, 10,
         "本批最稳的一份。only to find、非限制性定语从句、分词状语 attracting his attention 都用对了；"
         "错误集中在搭配（manage to / defences / set beside）与动词形式（appear / realize），"
         "没有成串的时态崩塌。"),
    ],

    # ② 错句清单：(序号, 原句, 改正, 说明)
    "rows": [
        ("only to find the tree without any leaves",
         "only to find that the tree had lost all its leaves",
         "only to find 不接名词"),
        ("seeing the silly goat beside the tree",
         "and saw the goat standing beside it",
         "并列谓语更顺；silly 口语"),
        ("At the moment, his grandpa heard the voice",
         "At that moment Grandpa heard him",
         "固定搭配是 at that moment"),
        ("“Let's manage to protect it,”",
         "“Let's do something to protect it,”",
         "manage to 表“设法做成”"),
        ("Grandfather came back with several defences.",
         "Grandfather came back with several boards.",
         "defence 不是木板"),
        ("“Let's set it beside the tree.”",
         "“Let's put them round the tree.”",
         "set beside 只是放旁边"),
        ("After a hard time's work",
         "the two of them worked for an hour",
         "中式所有格；没写出两人"),
        ("the tree was protected completely",
         "the tree was safe at last",
         "completely 程度过满"),
        ("The cherry tree grew well and became higher and higher.",
         "The cherry tree grew taller and taller.",
         "树高用 tall，不用 higher"),
        ("Rakesh stared at the tree every morning",
         "Rakesh wanted to look, but only watched it from the corner of his eye",
         "与“只用余光”正相反★"),
        ("hoping small cherries would appear on the tree",
         "hoping small cherries would appear",
         "on the tree 与前句重复赘余"),
        ("Gradually, small flowers grew out",
         "Gradually small flowers came out",
         "grow out 指毛发长出"),
        ("“Grandpa, looked at the beautiful flowers!”",
         "“Grandpa, look at the beautiful flowers!”",
         "祈使句误用过去式"),
        ("Time passed quickly, cherries finally appear on the tree",
         "Time passed, and cherries finally appeared on the branches",
         "逗号粘连；时态不一"),
        ("Rakesh couldn't wait to taste one of them, finding them sweet and delicious.",
         "… taste one. It was sweet and delicious.",
         "one 与 them 单复数不一致"),
        ("“It must be a lucky seed,” he thought.",
         "“It was lucky because we put it to use,” Grandpa said.",
         "把幸运说成种子自带"),
        ("From then on, he realize that no pain, no gain.",
         "From then on, he realized that luck had to be put to use.",
         "主谓不一致；套格言跑题"),
    ],

    # ③ 全文润色（严格对应学生原文的动作步，不合并、不换主角）
    "paras": [
        {
            "stem": "One spring morning, the tree was two feet high when a goat ate all its leaves.",
            "orig": ("Rakesh woke up, only to find the tree without any leaves. He rushed to the garden "
                     "immediately, seeing the silly goat beside the tree. “Get away from my tree!” He said "
                     "angrily. At the moment, his grandpa heard the voice and walked out. He knew everything "
                     "when he saw the tree. “Let's manage to protect it,” said Grandfather. A few minutes "
                     "later, Grandfather came back with several defences. “Let's set it beside the tree.” "
                     "After a hard time's work, the tree was protected completely."),
            "text": ("Rakesh woke up and [[found the tree bare]]{{1}}. He rushed out and "
                     "[[saw the goat standing beside it]]{{2}}. “Get away from my tree!” he shouted. "
                     "[[At that moment Grandpa heard him and came out]]{{3}}. [[He took one look at the bare tree]]{{4}}. “[[Let's do something to protect it]],”{{5}} said Grandpa. Then he knelt down and "
                     "[[scraped the soil away with his fingers]]. “The leaves are gone,” he said, “but "
                     "[[the roots are still alive. Keep the goat away, and it will grow again]].”{{6}}((补原文伏笔：根还在)) A few minutes later "
                     "[[Grandpa came back with several boards]]{{7}}. “Let's put them round the tree.” "
                     "[[The two of them worked for an hour]]{{8}}, and the tree was safe at last."),
        },
        {
            "stem": "Thanks to Rakesh and Grandfather's efforts, tiny new leaves finally emerged.",
            "orig": ("The cherry tree grew well and became higher and higher. Rakesh stared at the tree every "
                     "morning, hoping small cherries would appear on the tree. Gradually, small flowers grew out, "
                     "attracting his attention. “Grandpa, looked at the beautiful flowers!” Grandfather nodded and "
                     "smiled, without saying a word. Time passed quickly, cherries finally appear on the tree, big "
                     "and red. Rakesh couldn't wait to taste one of them, finding them sweet and delicious. “It must "
                     "be a lucky seed,” he thought. From then on, he realize that no pain, no gain."),
            "text": ("The tree grew [[taller and taller]]{{9}}. [[Rakesh wanted to look at it every morning, but "
                     "he only watched it from the corner of his eye]]{{10}}. Gradually [[small flowers came out]]. "
                     "“Grandpa, [[look]] at the beautiful flowers!” Grandpa nodded and smiled, without saying a "
                     "word. Time passed, and big red cherries [[finally appeared]] among the leaves{{11}}. Rakesh "
                     "could not wait to taste one. It was sweet and delicious. “It must be a lucky seed,” he said. "
                     "“No,” Grandpa said, “[[it was lucky because we put it to use]].”{{12}}"
                     "((扣住原文“运气须被使用”))"),
        },
    ],

    # 改动对照：(圈号, 原, 改, 一句话)
    "cmp": [
        ("only to find the tree without any leaves", "found the tree bare", "only to find 不接名词"),
        ("seeing the silly goat beside the tree", "saw the goat standing beside it", "并列谓语更顺；silly 口语"),
        ("At the moment, his grandpa heard the voice and walked out",
         "At that moment Grandpa heard him and came out", "at that moment；祖父出场这步不能删"),
        ("He knew everything when he saw the tree", "He took one look at the bare tree",
         "“全明白了”是空话，只留动作"),
        ("Let's manage to protect it", "Let's do something to protect it", "manage to 是“设法做成”"),
        ("（原文无）", "scraped the soil away… the roots are still alive", "补“根还在”，祖父的安慰才有依据"),
        ("Grandfather came back with several defences", "Grandpa came back with several boards",
         "defence 词义不符；换环节重出名词才不串人"),
        ("After a hard time's work", "The two of them worked for an hour",
         "中式所有格；写出是两个人一起干"),
        ("became higher and higher", "grew taller and taller", "树高用 tall"),
        ("stared at the tree every morning", "wanted to look… only from the corner of his eye",
         "原文“只用余光”，方向相反★"),
        ("Time passed quickly, cherries finally appear", "Time passed, and cherries finally appeared",
         "逗号粘连；时态不一"),
        ("It must be a lucky seed / no pain, no gain", "it was lucky because we put it to use",
         "主题是“被使用”，不是“努力”"),
    ],
}

# 用词校核（对照课标 3098 表；标 in=表内，mid=初中词，out=超纲）
GLOSS = {
    "bare": "mid", "boards": "in", "roots": "in", "deep": "in", "soil": "in",
    "corner": "in", "eye": "in", "EmergED": "-", "buds": "mid", "stem": "in",
}


# 词数按实际正文自动统计（提示句不计）
import re as _re
D["fix_words"] = len(" ".join(
    _re.sub(r"\[\[|\]\]|\{\{.*?\}\}|\(\(.*?\)\)", "", p["text"]) for p in D["paras"]).split())


def parse(text):
    """把 [[..]] {{n}} ((..)) 拆成 [(kind, text)]，kind ∈ t/w/c/n"""
    out, i, buf = [], 0, ""

    def flush():
        nonlocal buf
        if buf:
            out.append(("t", buf))
            buf = ""

    while i < len(text):
        if text.startswith("[[", i):
            flush()
            j = text.find("]]", i + 2)
            out.append(("w", text[i + 2:j]))
            i = j + 2
        elif text.startswith("{{", i):
            flush()
            j = text.find("}}", i + 2)
            out.append(("c", text[i + 2:j]))
            i = j + 2
        elif text.startswith("((", i):
            flush()
            j = text.find("))", i + 2)
            out.append(("n", text[i + 2:j]))
            i = j + 2
        else:
            buf += text[i]
            i += 1
    flush()
    return out


if __name__ == "__main__":
    body, full = "", ""
    for p in D["paras"]:
        t = _re.sub(r"\[\[|\]\]|\{\{.*?\}\}|\(\(.*?\)\)", "", p["text"])
        body += t + " "
        full += p["stem"] + " " + t + " "
        print("——", p["stem"][:40], "…")
        print("   原文", len(p["orig"].split()), "词 ／ 润色", len(t.split()), "词")
    print("正文（不含提示句）", len(body.split()), "词；含提示句", len(full.split()))
    print("改动对照", len(D["cmp"]), "条；错句", len(D["rows"]), "条")
