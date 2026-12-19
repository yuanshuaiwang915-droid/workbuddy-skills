# -*- coding: utf-8 -*-
"""版式参数唯一来源（build_docx / build_html / measure 三方共用）

改字号、改列宽、改行距只改这里，避免「Word 版与校样版不一致」。
改完必须跑 measure.py 实测页数与余量，不许凭估算。
单位：字号 pt、行距 pt（固定值）、几何量 mm。
"""

# ── 页面 ──
PAD = 20.0            # 四边页边距 mm
PAGE_W, PAGE_H = 210.0, 297.0
AVAIL_W = PAGE_W - 2 * PAD     # 170.0
AVAIL_H = PAGE_H - 2 * PAD     # 257.0
FOOTER_GAP = 10.0     # 页脚距下边 mm

# ── 抬头 ──
NAME_PT = 18.0        # 姓名
SCORE_PT = 18.0       # 得分数字
SCORE_LB_PT = 11.0    # “得分”二字
SCORE_FULL_PT = 9.4   # “／25”
META_PT = 9.2         # 右上角“阅卷老师／我判”
HEAD_LH = 24.0

# ── 区块标题 ──
SEC_PT = 12.0
SEC_NOTE_PT = 8.8
SEC_LH = 15.0
SEC_BEFORE = 9.0
SEC_AFTER = 3.4

# ── 一、评分维度 ──
DIM_PT = 10.6
DIM_LS = 15.8
DIM_AFTER = 4.4
DIM_INDENT = 5.6

# ── 二、错句清单 ──
COL_W = [7.0, 65.0, 62.0, 36.0]     # 合计 170
CELL_TOP = 1.10
CELL_BOTTOM = 1.10
CELL_RIGHT = 2.2
TH_PT, TH_LS = 8.2, 10.8
ERR_PT, ERR_LS = 9.6, 12.6
WHY_PT, WHY_LS = 8.3, 11.7

# ── 三、全文润色 ──
ORI_LB_PT = 8.2       # “原文”二字
ORI_PT, ORI_LS = 8.9, 12.0
FIX_PT, FIX_LS = 12.7, 18.4
FIX_NOTE_PT = 8.3
FIX_SUP_PT = 7.4
PARA_BEFORE = 5.6
PARA_AFTER = 4.0

# ── 改动对照 ──
CMP_H_PT = 9.8
CMP_PT, CMP_LS = 9.5, 12.8
CMP_AFTER = 0.7
CMP_INDENT = 5.2

# ── 页脚 ──
FOOT_PT = 8.0
