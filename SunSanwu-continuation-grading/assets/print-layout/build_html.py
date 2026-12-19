# -*- coding: utf-8 -*-
"""版式校样：把 sample_data 排成两页 HTML，参数全部取自 layout.py

只用于「出一张图看版面/量余量」，不是交付物。build_docx 与它共用 layout，
所以两边不会各自漂移。
"""
import html
import sys

import layout as L
from sample_data import D, parse

CIRC = "①②③④⑤⑥⑦⑧⑨⑩⑪⑫"
MM2PT = 72 / 25.4


def esc(t):
    return html.escape(t, quote=False)


def rich(text):
    out = []
    for kind, val in parse(text):
        if kind == "t":
            out.append(esc(val))
        elif kind == "w":
            out.append("<u>%s</u>" % esc(val))
        elif kind == "c":
            out.append("<sup>%s</sup>" % esc(val))
        else:
            out.append('<i class="note">（%s）</i>' % esc(val))
    return "".join(out)


def mm(pt):
    """pt → mm（CSS 里间距用 mm 与 docx 对齐）"""
    return round(pt / MM2PT, 2)


CSS = """
*{box-sizing:border-box;}
body{margin:0;background:#fff;font-family:"Times New Roman","Songti SC",serif;color:#000;
     -webkit-font-smoothing:antialiased;}
.pg{width:%(pw)gmm;height:%(ph)gmm;padding:%(pad)gmm;position:relative;background:#fff;
    page-break-after:always;overflow:hidden;}
.pg:last-child{page-break-after:auto;}

/* 抬头 */
.hd{display:flex;align-items:flex-end;border-bottom:1.2pt solid #000;padding-bottom:1.8mm;}
.hd .nm{font-size:%(name)gpt;font-weight:700;letter-spacing:.04em;width:46mm;}
.hd .sc{width:50mm;font-size:%(score)gpt;font-weight:700;}
.hd .sc span{font-size:%(sclb)gpt;font-weight:400;color:#222;}
.hd .sc i{font-size:%(scfull)gpt;font-style:normal;font-weight:400;color:#444;}
.hd .rt{flex:1;text-align:right;font-size:%(meta)gpt;color:#444;}

/* 区块标题 */
.sec{font-size:%(sec)gpt;font-weight:700;border-left:3.6pt solid #000;
     padding-left:1.8mm;line-height:%(seclh)gpt;margin:%(secbef)gmm 0 %(secaft)gmm;}
.sec.first{margin-top:0;}
.sec em{font-size:%(secnote)gpt;font-style:normal;font-weight:400;color:#444;margin-left:2mm;}

/* 维度 */
.dim{font-size:%(dim)gpt;line-height:%(dimls)gpt;text-align:justify;
     margin:0 0 %(dimaft)gmm;padding-left:%(dimind)gmm;text-indent:-%(dimind)gmm;}
.dim b{font-weight:700;}

/* 错句表：无底色、只有行间细线 */
table.err{width:%(avail)gmm;border-collapse:collapse;table-layout:fixed;}
table.err th{font-size:%(th)gpt;font-weight:700;text-align:left;line-height:%(thls)gpt;
             padding:0 %(cellright)gmm %(cellbot)gmm 0;border-bottom:.8pt solid #000;}
table.err td{vertical-align:top;padding:%(celltop)gmm %(cellright)gmm %(cellbot)gmm 0;
             border-bottom:.35pt solid #9E9E9E;text-align:left;}
table.err td.no{font-size:%(err)gpt;line-height:%(errls)gpt;color:#444;}
table.err td.or,table.err td.fx{font-size:%(err)gpt;line-height:%(errls)gpt;}
table.err td.wh{font-size:%(why)gpt;line-height:%(whyls)gpt;color:#222;}

/* 原文 */
.orig{font-size:%(ori)gpt;line-height:%(orils)gpt;color:#5A5A5A;
      border-left:1.9pt solid #8C8C8C;margin:0 0 1.5mm;text-align:justify;
      padding-left:11.2mm;text-indent:-8.6mm;}
.orig b{font-size:%(orilb)gpt;font-weight:700;color:#444;padding-right:1.4mm;}

/* 润色 */
.fix{font-size:%(fix)gpt;line-height:%(fixls)gpt;text-align:justify;margin:0 0 %(para)gmm;}
.fix .stem{color:#707070;}
.fix u{text-decoration:underline;text-decoration-style:wavy;text-underline-offset:1.2pt;}
.fix sup{font-size:%(sup)gpt;}
.fix .note{font-size:%(note)gpt;color:#555;font-style:normal;}

/* 对照 */
.cmp-h{font-size:%(cmph)gpt;font-weight:700;margin:1.1mm 0 1.1mm;}
.cmp-h em{font-size:%(note)gpt;font-style:normal;font-weight:400;color:#444;margin-left:1.6mm;}
.cmp{font-size:%(cmp)gpt;line-height:%(cmpls)gpt;margin:0 0 %(cmpaft)gmm;
     padding-left:%(cmpind)gmm;text-indent:-%(cmpind)gmm;text-align:justify;}
.cmp .o{font-style:italic;color:#222;}
.cmp .f{font-weight:700;}
.cmp .w{color:#444;}

/* 页脚 */
.ft{position:absolute;left:%(pad)gmm;right:%(pad)gmm;bottom:%(padf)gmm;
    text-align:center;font-size:%(foot)gpt;color:#5A5A5A;}
"""


def build():
    d = D
    css = CSS % dict(
        pw=L.PAGE_W, ph=L.PAGE_H, pad=L.PAD, padf=L.PAD - L.FOOTER_GAP,
        avail=L.AVAIL_W, name=L.NAME_PT, score=L.SCORE_PT, sclb=L.SCORE_LB_PT,
        scfull=L.SCORE_FULL_PT, meta=L.META_PT,
        sec=L.SEC_PT, secnote=L.SEC_NOTE_PT, seclh=L.SEC_LH,
        secbef=mm(L.SEC_BEFORE), secaft=mm(L.SEC_AFTER),
        dim=L.DIM_PT, dimls=L.DIM_LS, dimaft=mm(L.DIM_AFTER), dimind=L.DIM_INDENT,
        th=L.TH_PT, thls=L.TH_LS, err=L.ERR_PT, errls=L.ERR_LS,
        why=L.WHY_PT, whyls=L.WHY_LS,
        celltop=L.CELL_TOP, cellbot=L.CELL_BOTTOM, cellright=L.CELL_RIGHT,
        ori=L.ORI_PT, orils=L.ORI_LS, orilb=L.ORI_LB_PT,
        fix=L.FIX_PT, fixls=L.FIX_LS, sup=L.FIX_SUP_PT, note=L.FIX_NOTE_PT,
        para=L.PARA_AFTER,
        cmph=L.CMP_H_PT, cmp=L.CMP_PT, cmpls=L.CMP_LS, cmpaft=L.CMP_AFTER,
        cmpind=L.CMP_INDENT, foot=L.FOOT_PT)

    h = ['<!DOCTYPE html><html lang="zh-CN"><head><meta charset="utf-8">',
         "<title>%s 读后续写批改单（两页）</title><style>%s</style></head><body>"
         % (d["name"], css)]

    # ── 第 1 页 ──
    h.append('<div class="pg">')
    h.append('<div class="hd"><div class="nm">%s</div>' % esc(d["name"]))
    h.append('<div class="sc"><span>得分 </span>%d<i>／%d</i></div>' % (d["mine"], d["full"]))
    h.append('<div class="rt">阅卷老师 %g ／ 我判 %g</div></div>'
             % (d["pen"], d["mine"]))

    h.append('<div class="sec first">一、评分维度</div>')
    for i, (nm, sc, fu, txt) in enumerate(d["dims"]):
        h.append('<div class="dim">%s <b>%s %g/%d</b>　%s</div>'
                 % (CIRC[i], esc(nm), sc, fu, esc(txt)))

    h.append('<div class="sec">二、错句清单<em>%d 条</em></div>' % len(d["rows"]))
    h.append('<table class="err"><colgroup>%s</colgroup>'
             % "".join('<col style="width:%gmm">' % w for w in L.COL_W))
    h.append('<tr><th>#</th><th>原　句</th><th>改　正</th><th>问题</th></tr>')
    for i, (o, f, why) in enumerate(d["rows"], 1):
        h.append('<tr><td class="no">%d</td><td class="or">%s</td>'
                 '<td class="fx">%s</td><td class="wh">%s</td></tr>'
                 % (i, esc(o), esc(f), esc(why)))
    h.append("</table>")
    h.append('<div class="ft">%s　读后续写批改单　　第 1 页 ／ 共 2 页</div>' % esc(d["name"]))
    h.append("</div>")

    # ── 第 2 页 ──
    h.append('<div class="pg">')
    h.append('<div class="sec first">三、全文润色<em>%d 词（不含提示句）</em></div>'
             % d["fix_words"])
    for blk in d["paras"]:
        h.append('<div class="orig"><b>原文</b>%s</div>' % esc(blk["orig"]))
        h.append('<div class="fix"><span class="stem">%s</span> %s</div>'
                 % (esc(blk["stem"]), rich(blk["text"])))

    h.append('<div class="cmp-h">改动对照<em>（圈号与上文波浪线对应）</em></div>')
    for i, (o, f, why) in enumerate(d["cmp"]):
        h.append('<div class="cmp">%s <span class="o">%s</span> → '
                 '<span class="f">%s</span>　<span class="w">%s</span></div>'
                 % (CIRC[i], esc(o), esc(f), esc(why)))
    h.append('<div class="ft">%s　读后续写批改单　　第 2 页 ／ 共 2 页</div>' % esc(d["name"]))
    h.append("</div>")

    h.append("</body></html>")
    out = sys.argv[1] if len(sys.argv) > 1 else "校样.html"
    open(out, "w", encoding="utf-8").write("".join(h))
    print("saved", out)


if __name__ == "__main__":
    build()
