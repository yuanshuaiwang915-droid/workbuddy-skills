# -*- coding: utf-8 -*-
r"""为批量修复的页面生成记录：各工程 out/tablet-edition.json + 备份目录下的汇总记录。"""
import io, os, json, hashlib, shutil, datetime

BASE = os.path.dirname(os.path.abspath(__file__))
BK = r"E:\workbuddys\试卷讲评\_tablet_fix_backup"
W = r"E:\workbuddys\试卷讲评"
SITE = r"D:\2028届高二上\英语讲评站"


def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


ITEMS = [
    dict(name="选必一U2课时1讲评", proj=os.path.join(W, "选必一Unit2课时1（AACC课内语）"),
         src=os.path.join(W, "选必一Unit2课时1（AACC课内语）", "out", "选必一Unit2课时1（AACC课内语）—英语所选板块.html"),
         site=os.path.join(SITE, "选必一U2课时1讲评.html")),
    dict(name="选必一U2课时2讲评", proj=os.path.join(W, "选必一Unit2课时2（BBDD课内语）"),
         src=os.path.join(W, "选必一Unit2课时2（BBDD课内语）", "out", "选必一Unit2课时2（BBDD课内语）—英语所选板块.html"),
         site=os.path.join(SITE, "选必一U2课时2讲评.html")),
    dict(name="金华卓越联盟12月联考", proj=os.path.join(W, "金华卓越联盟高二12月月考"),
         src=os.path.join(W, "金华卓越联盟高二12月月考", "out", "(练手)金华卓越联盟高二12月联考—英语所选板块.html"),
         site=os.path.join(SITE, "金华卓越联盟12月联考高二英语.html")),
    dict(name="选必一U1课时5讲评", proj=None, src=os.path.join(SITE, "选必一U1课时5讲评.html"),
         site=os.path.join(SITE, "选必一U1课时5讲评.html")),
]

rows = []
for it in ITEMS:
    pristine = os.path.join(BK, it["name"] + ".html")
    rows.append({
        "name": it["name"],
        "source_html": it["src"],
        "site_html": it["site"],
        "pristine_backup": pristine,
        "sha256_original": sha(pristine) if os.path.isfile(pristine) else None,
        "sha256_patched": sha(it["src"]) if os.path.isfile(it["src"]) else None,
        "site_matches_source": (os.path.isfile(it["site"]) and sha(it["site"]) == sha(it["src"])),
    })

summary = {
    "edition": "tablet-edition v3（批量）",
    "created": datetime.datetime.now().strftime("%Y-%m-%d %H:%M"),
    "cause": "这些页面用新版模板（fusionRail>0、chapterBar=0）：篇目切换只剩左栏里的原生 <select>，"
             "平板上点不动。可用页 0914限时4嘉兴八校期中.html / 杭州S9联盟期中联考高二英语.html 是旧版模板，"
             "有 #chapterBar 章节条且把左栏整个停用，所以平板一直能用。",
    "fix": "用 make_tablet_edition.py 打 tablet-edition v3 补丁：恢复题号按钮行 / 窄屏不自动关抽屉 / "
           "旧内核垫片 / 左栏与顶栏各加一行「板块 + 篇目」DOM 按钮，全部宽度可见。模板文件一字未改，可整段回退。",
    "verification": "每页在 800 / 960 / 1600 px 下跑 verify_switch_generic.js，各 21 项 0 失败："
                    "切换条可见且在视口内、全部按钮 elementFromPoint 命中自身、逐个点篇目按钮都切到对应章节、"
                    "逐个点板块按钮都能切且当前章节在新篇目行内、无横向溢出、控制台 0 错误。",
    "revert": "python make_tablet_edition.py revert <html>；原版在 %s" % BK,
    "items": rows,
}

for it in ITEMS:
    if not it["proj"]:
        continue
    dst = os.path.join(it["proj"], "out", "tablet-edition.json")
    with io.open(dst, "w", encoding="utf-8", newline="\n") as f:
        json.dump({**summary, "this_page": it["name"]}, f, ensure_ascii=False, indent=1)
    print("已写出", dst)

with io.open(os.path.join(BK, "平板补丁批量修复记录.json"), "w", encoding="utf-8", newline="\n") as f:
    json.dump(summary, f, ensure_ascii=False, indent=1)
print("已写出", os.path.join(BK, "平板补丁批量修复记录.json"))
for r in rows:
    print("  %-22s 原 %s → 新 %s | 站点一致 %s" % (r["name"], (r["sha256_original"] or "")[:12], (r["sha256_patched"] or "")[:12], r["site_matches_source"]))
