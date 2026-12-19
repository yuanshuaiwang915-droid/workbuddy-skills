# -*- coding: utf-8 -*-
"""生成与 Word 同参数的 A4 校样 HTML（用于预览与实际分页实测）"""
import sys
from base64 import b64encode
from html import escape

import layout as L
from data import D, __file__ as DATA_FILE, merged_blocks, split_fix

OUT = sys.argv[1] if len(sys.argv) > 1 else "校样.html"


def esc(t):
    return (t.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;"))


def rgb(c):
    return "#%02X%02X%02X" % c


CSS = """
@page { size: 210mm 297mm; margin: %(pad)smm }
* { box-sizing: border-box }
html, body { margin: 0; padding: 0; background: #E6E6E6 }
.pg { width: 210mm; min-height: 297mm; padding: %(pad)smm; background: #fff;
      margin: 0 auto; zoom: 1.22;
      font-family: "Times New Roman", SimSun, "Songti SC", serif;
      font-size: %(body)spt; line-height: %(bls)spt; color: %(cbody)s;
      text-align: justify; -webkit-font-smoothing: antialiased }
/* 打印时交给浏览器按版心自然分页，不能靠 div 溢出去切 */
@media print {
  html, body { background: #fff }
  .pg { width: auto; min-height: 0; padding: 0; margin: 0; zoom: 1 }
}

h1.tt { font-size: %(h1)spt; line-height: %(h1)spt; font-weight: 700; color: %(ctag)s;
        margin: 0 0 0 0; padding: 0 0 %(h1pb)spt 0; border-bottom: 0.8pt solid #B7C4D2;
        letter-spacing: 0.4pt }
.hd { display: grid; grid-template-columns: 1fr auto 1fr; align-items: baseline;
      font-size: %(hdlb)spt; line-height: %(hdline)spt; color: %(ctag)s;
      margin: 0 0 0 0; padding: 0 0 %(h1pb)spt 0; border-bottom: 0.8pt solid #B7C4D2 }
.hd .nm { font-size: %(hdname)spt; font-weight: 700 }
.hd .tt2 { font-size: %(hdtitle)spt; font-weight: 700; text-align: center }
.hd .sc { text-align: right }
.hd .lb { font-weight: 700 }
.hd .num { font-size: %(hdscore)spt; font-weight: 700 }
.hd .tail { font-size: %(hdtaile)spt; color: %(cnote)s; font-weight: 400 }
.score { margin: %(tagb)spt 0 %(taga)spt 0; line-height: %(scnum)spt }
.score .lb { font-size: %(sclb)spt; font-weight: 700 }
.score .num { font-size: %(scnum)spt; font-weight: 700; color: %(ctag)s }
.score .tail { font-size: %(sctail)spt; color: %(cnote)s }

.tag { background: %(tagbg)s; color: %(ctag)s; font-weight: 700; font-size: %(tag)spt;
       line-height: %(taglh)spt; padding: 0 0 0 %(tagpl)smm;
       margin: %(tagb)spt 0 %(taga)spt 0 }
.tag .note { font-size: %(tagn)spt; color: %(cnote)s; font-weight: 400 }

h2 { font-size: %(h2)spt; line-height: %(h2lh)spt; font-weight: 700; color: %(ch2)s;
     margin: %(h2b)spt 0 %(h2a)spt 0 }

p { margin: 0 0 %(pafter)spt 0; orphans: 2; widows: 2 }
p.pl, p.h3i { margin: 0 0 %(pafter)spt 0 }
p.pl.pair { margin: 0 0 %(pairafter)spt 0; page-break-inside: avoid }
p.pli { margin: 0 0 %(pliafter)spt 0 }
p.h3i { margin-top: %(h3b)spt }
b.lb { font-weight: 700 }
b.h3 { font-weight: 700; color: %(ch3)s }
.h3s { font-size: %(h3s)spt; font-weight: 700; color: %(ctag)s; line-height: %(h3slh)spt;
       margin: %(h3sb)spt 0 %(h3sa)spt 0 }
.note { font-size: %(note)spt; color: %(cnote)s }
p.en { font-size: %(en)spt; line-height: %(enlh)spt; margin: 0 0 %(enafter)spt 0 }
/* 与 Word 一致：不设「与下段同页」，段落自然流动 */
/* 范文整段不跨页：劈开的范文比页尾留白更难读 */
p.en { page-break-inside: avoid }
/* 原文划改：一律黑色，靠删除线与加粗区分 */
.del { text-decoration: line-through; color: %(cdel)s }
.ins { font-weight: 700; color: %(cins)s }
.tagx { font-size: %(tagx)spt; color: %(ctagx)s; border: 0.5pt solid %(tagxb)s;
        padding: 0 1pt; margin-left: 1.2pt; white-space: nowrap;
        line-height: 1; vertical-align: 0.4pt }
p.fix { page-break-inside: auto }
.photo-fixes { display: grid; grid-template-columns: %(photo_w)smm minmax(0, 1fr);
               gap: %(photo_gap)smm; align-items: start; break-inside: avoid; margin-bottom: %(pafter)spt }
.photo-fixes img { display: block; max-width: 100%%; max-height: %(photo_h)smm; margin: 0 auto }
.photo-fixes p { text-align: left; overflow-wrap: anywhere }
.photo-fixes .mark { color: #A52828 }
.answer-line { height: %(answer_pt)spt; border-bottom: 0.5pt solid #%(answer_color)s;
               margin: 0 0 %(pafter)spt; break-inside: avoid }

/* 得分维度表 */
table.dims { width: %(dimw)smm; border-collapse: collapse; table-layout: fixed; margin-top: %(dimbefore)spt;
             font-size: %(dim)spt; line-height: %(dimls)spt; margin: %(dimafter)spt 0 0 0 }
table.dims th, table.dims td { border: 0.5pt solid %(dimborder)s;
             padding: %(dimv)smm %(dimh)smm; text-align: left; vertical-align: middle;
             font-weight: 400 }
table.dims th { background: %(dimhead)s; font-weight: 700 }
table.dims th.c, table.dims td.c { text-align: center }
table.dims tr { page-break-inside: avoid }
table.dims td.sum, table.dims tr.sum td { font-weight: 700 }
""" % dict(
    pad=L.PAD, body=L.BODY_PT, bls=L.BODY_LS, cbody=rgb(L.C_BODY),
    photo_w=L.PHOTO_W, photo_gap=L.PHOTO_GAP, photo_h=L.PHOTO_MAX_H,
    answer_pt=L.ANSWER_LINE_PT, answer_color=L.ANSWER_LINE_COLOR,
    h1=L.H1_PT, ctag=rgb(L.C_TAG), h1pb=L.H1_AFTER + 3, pairafter=L.PAIR_AFTER,
    hdlb=L.HEAD_LB_PT, hdline=L.HEAD_TITLE_PT * 1.45, hdname=L.HEAD_NAME_PT,
    hdtitle=L.HEAD_TITLE_PT, hdscore=L.HEAD_SCORE_PT, hdtaile=L.HEAD_TAIL_PT,
    tagb=L.TAG_BEFORE, taga=L.TAG_AFTER, scnum=L.SCORE_NUM_PT,
    sclb=L.SCORE_LB_PT, sctail=L.SCORE_TAIL_PT, cnote=rgb(L.C_NOTE),
    tagbg="#EDF1F6", tag=L.TAG_PT, taglh=L.TAG_PT * 1.45, tagpl=L.TAG_PAD_L,
    tagn=L.TAG_NOTE_PT, h2=L.H2_PT, h2lh=L.H2_PT * 1.5, ch2=rgb(L.C_H2),
    h2b=L.H2_BEFORE, h2a=L.H2_AFTER, pafter=L.P_AFTER,
    h3b=L.H3_BEFORE, h3a=L.H3_AFTER, ch3=rgb(L.C_H3),
    h3s=L.H3_STAND_PT, h3slh=L.H3_STAND_PT * 1.4, h3sb=L.H3_STAND_BEFORE, h3sa=L.H3_STAND_AFTER,
    note=L.NOTE_PT, en=L.EN_PT, enlh=L.EN_LS, enafter=L.EN_AFTER,
    cdel=rgb(L.C_DEL), cins=rgb(L.C_INS),
    tagx=L.TAGX_PT, ctagx=rgb(L.C_TAGX), tagxb="#%s" % L.TAGX_BORDER,
    dimw=sum(L.DIM_COLS), dim=L.DIM_PT, dimls=L.DIM_LS, dimafter=L.DIM_AFTER,
    dimborder="#%s" % L.DIM_BORDER, dimhead="#%s" % L.DIM_HEAD_BG,
    dimv=L.DIM_PAD_V, dimh=L.DIM_PAD_H, dimbefore=L.DIM_BEFORE, pliafter=L.PLI_AFTER,
)


def main():
    body = []
    body.append('<div class="pg">')
    body.append('<div class="hd">'
                '<span><b class="lb">姓名：</b><span class="nm">%s</span></span>'
                '<span class="tt2">%s</span>'
                '<span class="sc"><b class="lb">得分：</b><span class="num">%s</span>'
                '<span class="tail">%s</span></span></div>'
                % (esc(D.get("name", "")), esc(D["title"]), D["score"][0], esc(D["score"][1])))

    for blk in merged_blocks():
        k = blk[0]
        if k == "tag":
            note = blk[2] if len(blk) > 2 else ""
            n = ' <span class="note">%s</span>' % esc(note) if note else ""
            body.append('<div class="tag">%s%s</div>' % (esc(blk[1]), n))
        elif k == "score":
            body.append('<div class="score"><span class="lb">得分：</span>'
                        '<span class="num">%s</span>'
                        '<span class="tail"> %s</span></div>'
                        % (D["score"][0], esc(D["score"][1])))
        elif k == "h2":
            body.append("<h2>【%s】</h2>" % esc(blk[1]))
        elif k == "dims":
            head = ("维度", "得分")
            hc = "".join('<th class="%s">%s</th>' % ("c" if j == 1 else "", esc(t))
                         for j, t in enumerate(head))
            trs = []
            for r in blk[1]:
                cls = ' class="sum"' if r[0] == "合计" else ""
                tds = "".join('<td class="%s">%s</td>' % ("c" if j == 1 else "", esc(v))
                              for j, v in enumerate(r))
                trs.append("<tr%s>%s</tr>" % (cls, tds))
            cols = "".join('<col style="width:%smm">' % w for w in L.DIM_COLS)
            body.append('<table class="dims"><colgroup>%s</colgroup>'
                        '<thead><tr>%s</tr></thead><tbody>%s</tbody></table>'
                        % (cols, hc, "".join(trs)))
        elif k == "h3":
            if len(blk) > 2:
                body.append('<p class="h3i"><b class="h3">【%s】</b>%s</p>'
                            % (esc(blk[1]), esc(blk[2])))
            else:
                body.append('<div class="h3s">%s</div>' % esc(blk[1]))
        elif k == "p":
            body.append("<p>%s</p>" % esc(blk[1]))
        elif k == "pl":
            body.append('<p class="pl"><b class="lb">%s</b>%s</p>' % (esc(blk[1]), esc(blk[2])))
        elif k == "plp":
            body.append('<p class="pl pair"><b class="lb">%s</b>%s<br><b class="lb">%s</b>%s</p>'
                        % (esc(blk[1]), esc(blk[2]), esc(blk[3]), esc(blk[4])))
        elif k == "pli":
            body.append('<p class="pli"><b class="lb">%s</b>%s</p>' % (esc(blk[1]), esc(blk[2])))
        elif k == "pn":
            body.append('<p class="pl"><b class="lb">%s</b>%s<span class="note">%s</span></p>'
                        % (esc(blk[1]), esc(blk[2]), esc(blk[3])))
        elif k == "en":
            body.append('<p class="en">%s</p>' % esc(blk[1]))
        elif k == "fix":
            buf = []
            for kind, t in split_fix(blk[1]):
                if kind == "del":
                    buf.append('<span class="del">%s</span>' % esc(t))
                elif kind == "ins":
                    buf.append('<b class="ins">%s</b>' % esc(t))
                elif kind == "tagx":
                    buf.append('<span class="tagx">%s</span>' % esc(t))
                else:
                    buf.append(esc(t))
            body.append('<p class="fix">%s</p>' % "".join(buf))
        elif k == "photo_fixes":
            _, path, alt, rows = blk
            raw, mime = L.photo_source(path, DATA_FILE)
            entries = "".join(
                '<p><b class="mark">%s.</b> <b>【%s】</b> <del class="del">%s</del> → <strong class="ins">%s</strong></p>'
                % (esc(str(n)), esc(label), esc(original), esc(replacement))
                for n, label, original, replacement in rows
            )
            body.append('<div class="photo-fixes"><img src="data:%s;base64,%s" alt="%s">'
                        '<div>%s</div></div>' % (mime, b64encode(raw).decode("ascii"), escape(alt), entries))
        elif k == "answer_line":
            body.append('<div class="answer-line" aria-hidden="true"></div>')
        else:
            raise ValueError(k)

    body.append("</div>")

    html = ("<!DOCTYPE html>\n<html lang=\"zh-CN\"><head><meta charset=\"utf-8\">"
            "<title>%s</title><style>%s</style></head><body>\n%s\n</body></html>"
            % (D["title"], CSS, "\n".join(body)))
    open(OUT, "w", encoding="utf-8").write(html)
    print("saved", OUT)


if __name__ == "__main__":
    main()
