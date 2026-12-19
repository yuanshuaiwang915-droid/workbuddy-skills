# 离线词典与词形

assets/offline-dictionary.json 是通用词库；assets/dictionary-catalog.jsonl.gz 是制作时按卷补词的压缩目录。来源、固定版本和文件摘要见 assets/dictionary-source.json；随成品保留 ECDICT-LICENSE.txt。词表归属仍仅依据用户的3500/688参考索引，扩充词典不改变归属。

脚本 scripts/offline_dictionary.py 扫描原文、题干、选项和范文，从目录补入本卷词条及登记的变形原型；浏览器无需联网和读取整份目录。已有 exam.dictionary 条目和篇内语境义保留优先级。

查询先规范大小写、弯引号和不换行连字符，再查词条与 exchange 登记词形。单独的屈折词条若只写“某词的过去式”等，小框补出原型中文义。不能把派生词、专名误当屈折词；无词库依据不机械去 -ed/-ing/-ly。名词后 ’s 仅回查主体词，不自动断定是所有格还是 is/has 缩写。组合词未收录可展开组成词义，但明确不是整词翻译。

新卷检查 dictionary-coverage.json 的 unresolved；统计涵盖专名和临时组合词，不以100%命中为目标，更不能为通过检查编造释义。必要时在对应段落 quick_words 中添加有依据的本篇解释。查词命中不等于通用多义解释就是本句意思。

浏览器离线复测：常用词 body/community/carefully；registered forms 和不规则变化；it’s/don’t 等弯引号；family’s；self‑esteem；未收录专名；当前卷普通词和精选标注。小框仍在词下、保持字号、可关闭、可朗读；点题目选项仍作答。


## 精简词下卡片

直接显示意思，不加“本篇语境义”“通用释义”等前置标签。未命中参考词表时不渲染词表区域；不出现“未匹配”提醒。用法与选词理由不进入词下弹框。可在现有 vocabulary/quick_words/teaching_marks 的 collocations 字段记录实际搭配，接受字符串、字符串数组或 {phrase,meaning} 数组；无有效搭配就省略整个区域。先用当前篇记录，必要时才用已提供通用搭配；不能临时生成、把整句裁成搭配或挪用 why/note/context。小框最多先显示两条，其余可展开，字号不缩小。
