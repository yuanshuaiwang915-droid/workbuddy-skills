# -*- coding: utf-8 -*-
"""打包交付：out/ 全部文件 + qa-report.md → 一个 zip（UTF-8 文件名标志）"""
import shutil, zipfile
from pathlib import Path

BASE = Path(__file__).resolve().parent   # 项目工作目录：脚本放在 <卷名> 根目录下
OUT = BASE / "out"
ZIP = Path(r"E:\workbuddys\试卷讲评\金华卓越联盟高二12月联考-英语讲评课件.zip")
TOP = "金华卓越联盟高二12月联考-英语讲评课件"

# qa-report 副本放进交付目录
shutil.copy2(BASE / "qa-report.md", OUT / "qa-report.md")

if ZIP.exists():
    ZIP.unlink()

files = sorted([p for p in OUT.rglob("*") if p.is_file()])
with zipfile.ZipFile(ZIP, "w", zipfile.ZIP_DEFLATED, compresslevel=6) as z:
    for p in files:
        arc = TOP + "/" + str(p.relative_to(OUT)).replace("\\", "/")
        zi = zipfile.ZipInfo(arc)
        zi.flag_bits |= 0x800           # UTF-8 文件名标志
        zi.compress_type = zipfile.ZIP_DEFLATED
        zi.external_attr = 0o644 << 16
        z.writestr(zi, p.read_bytes())

print("zip:", ZIP)
print("size: %.1f MB" % (ZIP.stat().st_size / 1048576))
with zipfile.ZipFile(ZIP) as z:
    for n in z.namelist():
        print("  ", n)
