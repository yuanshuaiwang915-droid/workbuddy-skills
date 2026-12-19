# -*- coding: utf-8 -*-
"""批量交付件之三：两列 Excel —— 词条 / 例句（带汉语翻译）。

用法
  python3 export_excel.py --data data/batch.json --out FE060课标词汇1到100.xlsx
  python3 export_excel.py --data data/batch.json --out 待确认.xlsx --cols 4   # 加序号、释义

列（--cols 2，默认，交付口径）
  A 词条      B 例句（英文一行、汉译换行，同格内）
列（--cols 4，确认口径）
  A 序号  B 词条  C 释义  D 例句（英文＋汉译）
"""
import argparse
import json
import math
import os
import sys


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--data', required=True)
    ap.add_argument('--out', required=True)
    ap.add_argument('--cols', type=int, choices=[2, 4], default=2)
    ap.add_argument('--sheet', default='')
    ap.add_argument('--no-seq', action='store_true', help='两列模式下不显示序号（默认也不显示）')
    a = ap.parse_args()

    import openpyxl
    from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
    from openpyxl.utils import get_column_letter

    items = [w for w in json.load(open(a.data, encoding='utf-8')) if not w.get('error')]
    if not items:
        raise SystemExit('数据是空的')

    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = a.sheet or '词表'

    head = ['词条', '例句'] if a.cols == 2 else ['序号', '词条', '释义', '例句']
    ws.append(head)

    thick = Side(style='thin', color='D9D4CB')
    border = Border(left=thick, right=thick, top=thick, bottom=thick)
    hfill = PatternFill('solid', fgColor='F3EFE7')
    for c in range(1, len(head) + 1):
        cell = ws.cell(row=1, column=c)
        cell.font = Font(bold=True, size=11)
        cell.fill = hfill
        cell.alignment = Alignment(horizontal='center', vertical='center')
        cell.border = border
    ws.row_dimensions[1].height = 24

    widths = [9, 20, 46, 68] if a.cols == 4 else [20, 88]
    for i, w in enumerate(widths, 1):
        ws.column_dimensions[get_column_letter(i)].width = w

    for i, w in enumerate(items, 2):
        en = (w.get('sen') or '').strip()
        zh = (w.get('zh') or '').strip()
        sen_cell = en + ('\n' + zh if zh else '')
        if a.cols == 2:
            row = [w['w'], sen_cell]
        else:
            row = [w.get('seq') or '', w['w'], '；'.join(w.get('defs') or []), sen_cell]
        ws.append(row)
        for c in range(1, len(head) + 1):
            cell = ws.cell(row=i, column=c)
            cell.border = border
            cell.alignment = Alignment(
                horizontal='center' if (c == 1 and a.cols == 4) else 'left',
                vertical='center', wrap_text=True)
            if c == 2 and a.cols == 2:
                cell.font = Font(bold=True, size=12)
        # 行高按换行数估，避免 Excel 里只露一行
        col_chars = widths[-1] * 1.9
        lines = max(1, math.ceil(len(en) / col_chars)) + (1 if zh else 0)
        ws.row_dimensions[i].height = max(24, 17 * lines)

    ws.freeze_panes = 'A2'
    ws.sheet_view.showGridLines = False
    os.makedirs(os.path.dirname(os.path.abspath(a.out)) or '.', exist_ok=True)
    wb.save(a.out)
    print(f'✔ {a.out}  {len(items)} 行 × {len(head)} 列')
    return 0


if __name__ == '__main__':
    sys.exit(main())
