# -*- coding: utf-8 -*-
"""版式常量 —— 王源帅版应用文批改单（Word）

全部字号／行距／边距／颜色集中在这里，build_docx.py 里不许硬编码。
口径来源：王源帅教学口径（2026-12 定）：
  A4；Times New Roman ＋ 中文宋体；正文小四（12 pt）；
  固定行距 17–20 磅（取 20）；页边距上下 2.54 cm、左右 3.18 cm。
"""

from docx.shared import Cm, Pt, RGBColor

# ── 页面 ──────────────────────────────────────────────
PAGE_W, PAGE_H = Cm(21.0), Cm(29.7)
MARGIN_T, MARGIN_B = Cm(2.54), Cm(2.54)
MARGIN_L, MARGIN_R = Cm(3.18), Cm(3.18)

# ── 字体 ──────────────────────────────────────────────
CN = "宋体"
EN = "Times New Roman"

# ── 字号（磅）─────────────────────────────────────────
SIZE_BODY = 12.0        # 小四
SIZE_TITLE = 16.0       # 三号，顶部标题
SIZE_H = 12.0           # ▶ 小节标题（加粗）
SIZE_H2 = 12.0          # 二级小标题（加粗）
SIZE_TABLE = 10.5       # 五号，表格内
SIZE_TAG = 9.0          # 行内错因标签
SIZE_META = 9.0         # 出处小字
SIZE_FOOT = 9.0         # 页脚

# ── 行距（磅，固定值）─────────────────────────────────
LINE_BODY = 20.0        # 正文固定行距 20 磅（口径区间 17–20）
LINE_TABLE = 16.0       # 表格内更紧
LINE_TITLE = 26.0
LINE_H = 22.0

# ── 段距（磅）─────────────────────────────────────────
SPACE_AFTER_BODY = 4.0
SPACE_BEFORE_H = 10.0
SPACE_AFTER_H = 4.0
SPACE_BEFORE_H2 = 6.0
SPACE_AFTER_H2 = 2.0

# ── 颜色（全黑，便于黑白打印）──────────────────────────
INK = RGBColor(0x11, 0x11, 0x11)
GREY = RGBColor(0x66, 0x66, 0x66)
RULE = "BFBFBF"         # 表格线，十六进制字符串（供 XML 用）
RULE_DARK = "808080"    # 表头下线

# ── 表格列宽（厘米）───────────────────────────────────
COL_DIM, COL_FULL, COL_GOT = 2.6, 1.5, 1.5
# 给分依据列 = 正文可用宽度 − 前三列
CONTENT_W_CM = 21.0 - 3.18 - 3.18
COL_WHY = CONTENT_W_CM - COL_DIM - COL_FULL - COL_GOT

# ── 错因标签词表（学生版只允许这十二个 + 四个语用标记）──
LANG_TAGS = [
    "拼写错误", "单复数错误", "词性误用", "时态错误", "语态错误", "介词错误",
    "冠词错误", "主谓一致错误", "动词不定式错误", "搭配错误", "用词错误", "大小写错误",
]
PRAG_TAGS = ["语气不当", "中式表达", "缺对照", "要点缺失"]

# ── 版式名（写进 docx core_properties，便于溯源）───────
DOC_TITLE = "应用文批改单"
DOC_AUTHOR = "wangyuanshuai-appliedwriting-grading"
