#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""读后续写极简分析02 · 自检（数据 + 成品 HTML）
把这一路踩过的坑全部做成断言：宁可这里报错，也不要交出去才发现。

用法:
  python3 scripts/verify_data.py --data data.js [--snd snd.js] [--html 读后续写练习.html]
退出码 0 = 全绿；1 = 有问题（逐条打印）
"""
import argparse, json, os, re, shutil, subprocess, sys

AUX_FORBIDDEN = {'be', 'am', 'is', 'are', 'was', 'were', 'been', 'being',
                 'have', 'has', 'had', 'having', 'do', 'does', 'did', 'done',
                 'will', 'would', 'shall', 'should', 'can', 'could',
                 'may', 'might', 'must'}
SRC_OK = re.compile(r'^(P[12]场景[123]|范文|原文)$')
HINT_BAN = ['脱离本文', '先读特征句', '点问题下面的按钮', '点此在左栏',
            '点英文句＝', '每组＝一类通用词块', '首字母提示', '所填的词会变红']
NEED_IDS = ['ogbox', 'chcard', 'thcard', 'sccard', 'flcard', 'mcard', 'sumcard',
            'bch', 'bfill', 'bsum']
NEED_FN = ['secJump', 'jumpCh', 'scrollL', 'tgAll', 'dlWord', 'flipCard', 'drawMM']


def err(msg, bag):
    bag.append(msg)


def dump_E(path, node):
    if not node:
        print('✗ 找不到 node，无法解析 data.js'); sys.exit(1)
    src = open(path, encoding='utf-8').read()
    js = ("const fs=require('fs');let s=fs.readFileSync(0,'utf8');"
          "s=s.replace(/^\\s*(?:const|var|let)\\s+E\\s*=/,'globalThis.E=');"
          "eval(s);process.stdout.write(JSON.stringify(globalThis.E));")
    r = subprocess.run([node, '-e', js], input=src, capture_output=True, text=True)
    if r.returncode != 0:
        print('✗ data.js 解析失败:\n' + r.stderr[:600]); sys.exit(1)
    return json.loads(r.stdout)


def check_blank_ans(where, text, ans, bag, allow_aux_phrase=False):
    n_blank = len(re.findall(r'_{2,}', text))
    n_ans = len(ans)
    if n_blank != n_ans:
        err('%s 空数(%d) ≠ 答案数(%d)：%s' % (where, n_blank, n_ans, text[:60]), bag)
    for x in ans:
        words = re.split(r'[\s/]+', str(x).strip())
        bad = [w for w in words if w.lower() in AUX_FORBIDDEN]
        if bad:
            err('%s 用助动词/系动词设空 %s：%s' % (where, bad, text[:60]), bag)
    if not ans:
        err('%s 答案是空数组' % where, bag)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--data', required=True)
    ap.add_argument('--snd', default=None)
    ap.add_argument('--html', default=None)
    ap.add_argument('--node', default=shutil.which('node') or '')
    a = ap.parse_args()
    bag = []
    warn = []
    E = dump_E(a.data, a.node)

    if len(E) < 1:
        err('数据里没有篇目', bag)
    keys = ['t', 'src', 'og', 'h1', 'h2', 'chars', 'theme', 'tg', 'clues',
            'core', 'scen', 'fill', 'sum', 'model']
    for ei, e in enumerate(E):
        tag = '篇%d' % (ei + 1)
        for k in keys:
            if k not in e:
                err('%s 缺字段 %s' % (tag, k), bag)
        if bag and any(tag in x and '缺字段' in x for x in bag):
            continue

        # ---- 角色特征 ----
        ch = e.get('chars') or []
        if len(ch) < 2:
            err('%s 角色组 <2（含环境应 3 个左右）' % tag, bag)
        for gi, g in enumerate(ch):
            if not g.get('n'):
                err('%s 角色%d 无名称' % (tag, gi + 1), bag)
            if not (3 <= len(g.get('it') or []) <= 6):
                err('%s 角色%d 特征句数 %d（建议 4~5）' % (tag, gi + 1, len(g.get('it') or [])), bag)
            for si, s in enumerate(g.get('it') or []):
                w = '%s 角色%d 句%d' % (tag, gi + 1, si + 1)
                check_blank_ans(w, s.get('q', ''), s.get('a') or [], bag)
                if not s.get('cn'):
                    err(w + ' 缺中文译文', bag)
                if not (s.get('em') or []):
                    err(w + ' 缺情绪/特征词（em）', bag)

        # ---- 线索与照应 ----
        cl = e.get('clues') or []
        if not cl:
            err('%s 无线索句' % tag, bag)
        for i, c in enumerate(cl):
            if not c.get('qe'):
                err('%s 线索%d 缺英文问句 qe' % (tag, i + 1), bag)
            if not c.get('s'):
                err('%s 线索%d 缺原文/范文定位句 s' % (tag, i + 1), bag)
            cc = c.get('c') or {}
            o = cc.get('o') or []
            if len(o) != 2:
                err('%s 线索%d 照应候选应为 2 个（现有 %d）' % (tag, i + 1, len(o)), bag)
            for j, cand in enumerate(o):
                n = len(str(cand).split())
                if not (5 <= n <= 16):
                    err('%s 线索%d 候选%d 词数 %d（要能看懂照应因果，5~16 词）' % (tag, i + 1, j + 1, n), bag)
            if cc.get('a') not in (0, 1):
                err('%s 线索%d 正确项下标不对' % (tag, i + 1), bag)
            if not cc.get('e'):
                err('%s 线索%d 缺照应说明 e' % (tag, i + 1), bag)

        # ---- 核心情节 / 场景 ----
        if len(e.get('core') or []) != 2:
            err('%s core 应为 2 条（两段各一）' % tag, bag)
        if len(e.get('scen') or []) != 2:
            err('%s scen 应为 2 组（两段）' % tag, bag)
        for pi, arr in enumerate(e.get('scen') or []):
            if len(arr) != 3:
                err('%s 第%d 段场景数 %d（应为 3）' % (tag, pi + 1, len(arr)), bag)

        # ---- 场景挖空 ----
        for gi, g in enumerate(e.get('fill') or []):
            if g.get('p') not in (0, 1):
                err('%s fill 组%d 的 p 必须是 0/1' % (tag, gi + 1), bag)
            if '场景' not in (g.get('n') or ''):
                err('%s fill 组%d 标题须含「场景 N」' % (tag, gi + 1), bag)
            if len(g.get('v') or []) != 3:
                err('%s fill 组%d 应 3 个 Version' % (tag, gi + 1), bag)
            for vi, v in enumerate(g.get('v') or []):
                w = '%s 挖空 P%d 场景%d V%d' % (tag, g.get('p', 0) + 1, gi + 1, vi + 1)
                check_blank_ans(w, v.get('en', ''), v.get('a') or [], bag)
                if not v.get('cn'):
                    err(w + ' 缺中文译文', bag)

        # ---- 通用词块 ----
        sm = e.get('sum') or []
        if len(sm) != 5:
            err('%s 通用词块组数 %d（应为 5）' % (tag, len(sm)), bag)
        for gi, g in enumerate(sm):
            if len(g.get('it') or []) != 3:
                err('%s 词块组%d 条数 %d（应为 3）' % (tag, gi + 1, len(g.get('it') or [])), bag)
            for ii, it in enumerate(g.get('it') or []):
                w = '%s 词块组%d 条%d' % (tag, gi + 1, ii + 1)
                if len(it) < 4:
                    err(w + ' 应为 [短语, 答案数组, 来源, 中文翻译]', bag); continue
                ph, ans, src, cn = it[0], it[1], it[2], it[3]
                if re.search(r'[A-Za-z]_{2,}', str(ph)):
                    err(w + ' 仍有首字母提示（字母后直接跟下划线）', bag)
                check_blank_ans(w, ph, ans if isinstance(ans, list) else [ans], bag)
                if not SRC_OK.match(str(src).strip()):
                    err(w + ' 来源「%s」不合格（只写 P1场景1 / 范文 / 原文）' % src, bag)
                if not cn:
                    err(w + ' 缺中文翻译', bag)

        # ---- 范文与音频 ----
        mo = e.get('model') or []
        if not mo:
            err('%s 无范文句' % tag, bag)
        for m in mo:
            if m.get('p') not in (1, 2):
                err('%s 范文句 p 必须是 1/2' % tag, bag)
            if not re.match(r'^P%d_P[12]_\d{2}$' % (ei + 1), str(m.get('k', ''))):
                err('%s 范文句音频键 %s 不符合 P{篇}_P{段}_{两位序号}' % (tag, m.get('k')), bag)
            if not m.get('en') or not m.get('cn'):
                err('%s 范文句缺 en/cn：%s' % (tag, str(m.get('en'))[:40]), bag)
            if not (m.get('v') or []):
                warn.append('%s 范文句无可高亮动词 v（仅系表结构时可接受）：%s'
                            % (tag, str(m.get('en'))[:40]))

    # ---- 音频对齐 ----
    if a.snd and os.path.exists(a.snd):
        raw = open(a.snd, encoding='utf-8').read().strip()
        m = re.match(r'^window\.SND\s*=\s*(\{.*\})\s*;?$', raw, re.S)
        if not m:
            err('snd.js 格式不对（应为 window.SND={...};）', bag)
        else:
            snd = json.loads(m.group(1))
            need = {}
            for ei, e in enumerate(E):
                for mm in e.get('model') or []:
                    need[mm.get('k')] = ei + 1
            missing = [k for k in need if k not in snd]
            if missing:
                err('缺音频 %d 条：%s' % (len(missing), ', '.join(missing[:8])), bag)
            extra = [k for k in snd if k not in need]
            if extra:
                print('· 提示：snd.js 有 %d 条未被引用（多篇合并时正常）' % len(extra))

    # ---- 成品 HTML 硬性检查 ----
    if a.html and os.path.exists(a.html):
        h = open(a.html, encoding='utf-8').read()
        for k in HINT_BAN:
            if k in h:
                err('成品 HTML 仍有教师辅助提示语/首字母字样：%s' % k, bag)
        for i in NEED_IDS:
            if 'id="%s"' % i not in h:
                err('成品 HTML 缺锚点 id="%s"' % i, bag)
        for f in NEED_FN:
            if 'function %s' % f not in h:
                err('成品 HTML 缺函数 %s' % f, bag)
        if '__DATA__' in h or '__SND__' in h:
            err('成品 HTML 占位未替换', bag)
        if 'grid-template-columns' not in h:
            err('成品 HTML 缺双栏栅格', bag)
        elif not re.search(r'7fr\s+3fr|7fr 3fr', h):
            err('双栏不是 7:3', bag)

    for x in warn:
        print('· 提示：' + x)
    if bag:
        print('✗ 自检未通过，共 %d 项：' % len(bag))
        for i, x in enumerate(bag, 1):
            print('  %2d. %s' % (i, x))
        sys.exit(1)
    print('✓ 自检全绿：%d 篇数据（%d 条提示）' % (len(E), len(warn)))


if __name__ == '__main__':
    main()
