# -*- coding: utf-8 -*-
r"""批量给「新版模板、无章节条」的讲评页打平板补丁（tablet-edition v3）。

用法：python apply_tablet_fix_batch.py [apply|revert|check]

对每个目标：
  1) 把原版备份到 E:\workbuddys\试卷讲评\_tablet_fix_backup\<名字>.html（站点文件一律备份到站点目录之外）
  2) 把 make_tablet_edition.py 复制到该页所在工程根目录（无工程则跳过）
  3) 打补丁（幂等）
  4) 自证：strip_patch(打完的) 与原版副本逐字节相同
"""
import io, os, sys, json, shutil, hashlib

BASE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, BASE)
import make_tablet_edition as M  # noqa: E402

BACKUP = r"E:\workbuddys\试卷讲评\_tablet_fix_backup"
SITE = r"D:\2028届高二上\英语讲评站"
W = r"E:\workbuddys\试卷讲评"

TARGETS = [
    # (说明, 要打补丁的 HTML, 该页所属工程根目录或 None)
    ("选必一U2课时1讲评",
     os.path.join(W, "选必一Unit2课时1（AACC课内语）", "out", "选必一Unit2课时1（AACC课内语）—英语所选板块.html"),
     os.path.join(W, "选必一Unit2课时1（AACC课内语）")),
    ("选必一U2课时2讲评",
     os.path.join(W, "选必一Unit2课时2（BBDD课内语）", "out", "选必一Unit2课时2（BBDD课内语）—英语所选板块.html"),
     os.path.join(W, "选必一Unit2课时2（BBDD课内语）")),
    ("金华卓越联盟12月联考",
     os.path.join(W, "金华卓越联盟高二12月月考", "out", "(练手)金华卓越联盟高二12月联考—英语所选板块.html"),
     os.path.join(W, "金华卓越联盟高二12月月考")),
    # 无本地工程，只有站点副本 —— 直接改站点文件（备份放在站点目录之外）
    ("选必一U1课时5讲评（仅站点副本）",
     os.path.join(SITE, "选必一U1课时5讲评.html"),
     None),
]


def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def main():
    mode = sys.argv[1] if len(sys.argv) > 1 else "apply"
    os.makedirs(BACKUP, exist_ok=True)
    out = []
    for label, html, proj in TARGETS:
        if not os.path.isfile(html):
            print("跳过（文件不存在）:", html)
            out.append({"label": label, "error": "missing", "path": html})
            continue
        s = M.read(html)
        patched = M.MARK in s
        print("=" * 78)
        print("%s\n  %s\n  当前: %s" % (label, html, "已打补丁" if patched else "原版"))

        if mode == "check":
            out.append({"label": label, "path": html, "patched": patched, "sha256": sha(html)})
            continue

        pristine = os.path.join(BACKUP, label.replace("（仅站点副本）", "") + ".html")
        if not os.path.isfile(pristine):
            shutil.copy2(html, pristine)
            print("  原版备份 →", pristine)
        else:
            print("  备份已存在 →", pristine)

        if proj:
            dst = os.path.join(proj, "make_tablet_edition.py")
            if os.path.dirname(html) != proj or True:
                shutil.copy2(os.path.join(BASE, "make_tablet_edition.py"), dst)
                print("  补丁脚本 → 工程根目录")

        if mode == "revert":
            if not patched:
                print("  本来就是原版，跳过")
                out.append({"label": label, "action": "noop", "sha256": sha(html)})
                continue
            new, _ = M.strip_patch(s)
            M.write(html, new)
            ok = sha(html) == sha(pristine)
            print("  已还原；与原版逐字节一致:", ok)
            out.append({"label": label, "action": "reverted", "byte_identical": ok, "sha256": sha(html)})
            continue

        # apply
        if patched:
            new, _ = M.strip_patch(s)
            if sha_bytes(new) != sha(pristine):
                # 已是补丁版但底稿不同，先还原再重打
                M.write(html, new)
                print("  检测到旧版补丁，已先还原到原版")
                s = new
                patched = False
            else:
                print("  已是本版补丁，跳过")

        if not patched:
            i = s.rfind("</body>")
            if i < 0:
                print("  !! 找不到 </body>，跳过")
                out.append({"label": label, "error": "no_body"})
                continue
            M.write(html, s[:i] + M.PATCH + "\n" + s[i:])

        # 自证：移除补丁后应与原版副本一致
        cur = M.read(html)
        stripped, _ = M.strip_patch(cur)
        same = sha_bytes(stripped) == sha(pristine)
        print("  补丁后 sha:", sha(html)[:20], "| 移除补丁后与原版逐字节一致:", same)
        out.append({"label": label, "action": "applied", "byte_revert_ok": same,
                    "sha256_before": sha(pristine), "sha256_after": sha(html)})

    print("=" * 78)
    print(json.dumps(out, ensure_ascii=False, indent=1))
    rec = os.path.join(BASE, "work", "_batch_tablet_fix.json")
    os.makedirs(os.path.dirname(rec), exist_ok=True)
    with io.open(rec, "w", encoding="utf-8", newline="\n") as f:
        json.dump(out, f, ensure_ascii=False, indent=1)


def sha_bytes(s):
    h = hashlib.sha256()
    h.update(s.encode("utf-8"))
    return h.hexdigest()


if __name__ == "__main__":
    main()
