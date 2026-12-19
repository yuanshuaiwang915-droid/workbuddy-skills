# -*- coding: utf-8 -*-
"""详细版批改单的版式参数唯一来源（build_docx / build_html / measure 共用）

改字号、改行距只改这里。改完必须跑 measure.py 实测页数，不许凭估算。
单位：字号/行距 pt，几何量 mm。
"""

# ── 页面 ──
PAD = 20.0                 # 四边页边距 mm
PAGE_W, PAGE_H = 210.0, 297.0
AVAIL_W = PAGE_W - 2 * PAD  # 170
AVAIL_H = PAGE_H - 2 * PAD  # 257
FOOTER_GAP = 9.0

# ── 正文（本次指定 9.5pt） ──
BODY_PT = 9.5
BODY_LS = 14.0             # 固定行距
EN_PT = 9.5
EN_LS = 14.0
P_AFTER = 2.7              # 普通段落段后
EN_AFTER = 3.6             # 英文段落段后（靠段间距分自然段）
PAIR_AFTER = 4.6           # 一组「我的原文／语言提升」段后（合并成一段，组间要更松）

# ── 页眉一行：姓名 ── 读后续写 ── 得分（2026-11-18 起取代三行表头） ──
HEAD_LB_PT = 10.0          # 「姓名：」「得分：」引导字
HEAD_NAME_PT = 11.0        # 姓名值
HEAD_TITLE_PT = 13.0       # 中间「读后续写」
HEAD_SCORE_PT = 14.0       # 得分数字
HEAD_TAIL_PT = 8.3         # 「（满分25）」
HEAD_AFTER = 2.0           # 表头行段后（接细横线）

# ── 一级标题（旧三行表头用，页眉化后不再调用） ──
H1_PT = 15.0
H1_AFTER = 2.0
RULE_BEFORE = 4.0
RULE_AFTER = 6.0

# ── 区块标签条 ──
TAG_PT = 10.5
TAG_NOTE_PT = 8.2
TAG_BEFORE = 7.0
TAG_AFTER = 3.6
TAG_PAD_L = 2.0            # 标签条文字左内边距 mm（用首行缩进实现）

# ── 维度小标题【内容】 ──
H2_PT = 10.2
H2_BEFORE = 4.0
H2_AFTER = 2.2

# ── 三级小标签【情节分析】 ──
H3_PT = 9.5
H3_BEFORE = 4.2
H3_AFTER = 1.6
H3_STAND_PT = 9.8          # 独立成行的「细节丰富」
H3_STAND_BEFORE = 10.5      # 分组小标题前距（把五组分开）
H3_STAND_AFTER = 2.0

# ── 得分 ──
SCORE_NUM_PT = 17.0
SCORE_LB_PT = 9.5
SCORE_TAIL_PT = 9.0

# ── 括注小字 ──
NOTE_PT = 8.3

# ── 批改结果（原文划改）：一律黑色，靠删除线与加粗区分 ──
TAGX_PT = 7.6              # 错因小标签字号
C_TAGX = (0x1A, 0x1A, 0x1A)  # 错因标签字色：黑
TAGX_BORDER = "8C8C8C"     # 标签边框：中灰（唯一的灰，不用彩色）
C_DEL = (0x1A, 0x1A, 0x1A)  # 划掉的词：黑
DEL_BG = None              # 不铺底纹，只留删除线
C_INS = (0x1A, 0x1A, 0x1A)  # 补上的词：加粗黑

PHOTO_W = 78.0             # 左栏总宽 mm
PHOTO_MAX_H = 155.0        # 单幅图高度上限 mm；长卷可分块
PHOTO_GAP = 4.0            # 左右栏间距 mm
ANSWER_LINE_PT = 22.0      # 每条横线留出的书写高度
ANSWER_LINE_COLOR = "555555"


def photo_source(image_path, data_file):
    """从 data.py 所在目录取图；缺图或格式不支持时直接报错。"""
    from pathlib import Path

    path = Path(data_file).resolve().parent / image_path
    content = path.read_bytes()
    if content.startswith(b"\x89PNG\r\n\x1a\n"):
        return content, "image/png"
    if content.startswith(b"\xff\xd8\xff"):
        return content, "image/jpeg"
    raise ValueError(f"photo_fixes 原卷图片必须为 PNG 或 JPEG：{path}")

# ── 得分维度表（只报分，原因归评语，故两列） ──
DIM_PT = 9.2               # 表内字号
DIM_LS = 13.2              # 表内行距
DIM_COLS = [62.0, 48.0]    # 维度 / 得分（形如 4.5 / 9）
DIM_HEAD_BG = "EDF1F6"     # 表头底纹
DIM_BORDER = "C8D0DA"      # 表格线
DIM_PAD_V = 0.9            # 单元格上下留白 mm
DIM_PAD_H = 1.6            # 单元格左右留白 mm
DIM_AFTER = 1.0            # 表后留白
DIM_BEFORE = 2.4           # 表前留白（空段）

# ── 可套用句式列表项 ──
PLI_NUM_PT = 10.8         # 圈号序号字号（宋体圈号字形偏小，放大才与正文齐平）
PLI_AFTER = 2.4            # 条目段后（只留三条，不必挤，段间距放宽）

# ── 颜色 ──
C_BODY = (0x1A, 0x1A, 0x1A)
C_LABEL = (0x00, 0x00, 0x00)
C_TAG = (0x1B, 0x39, 0x55)
C_H2 = (0x1B, 0x4A, 0x74)
C_H3 = (0x2A, 0x2A, 0x2A)
C_NOTE = (0x6A, 0x6A, 0x6A)
TAG_BG = "EDF1F6"          # 标签条底色
C_H2_NUM = "1B4A74"
