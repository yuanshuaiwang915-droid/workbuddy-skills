# -*- coding: utf-8 -*-
"""词条释义 / 词形变化 的构建逻辑（词汇短语闯关网页用）

数据源：dict2.json（有道 jsonapi 抓取的富词典数据）
  ipa   音标
  trs   ec 简明释义（按词性分组）
  ind   individual.trs —— 考点向简明释义（首选，词条释义用它）
  wfs   屈折形式表（三单/复数/过去式/过去分词/现在分词/比较级/最高级）—— 用于排除三单等
  deriv 柯林斯派生词（带中文+词性）

规则（按用户 2026-09-27 的四点要求）：
  ★ 词形变化 = 与词条不同的派生词（加前后缀），排除三单/复数等屈折形式、排除词条本身；
    没有词形变化就不显示该栏。
  ★ 词条释义只用词条自身词性，且只保留词典确有释义的词性（不再出现光秃秃的 "adj."）。
  ★ 词形变化词给音标 + 汉语。
"""
import json,re
from collections import OrderedDict
POS_ORDER={'n.':0,'v.':1,'adj.':2,'adv.':3,'prep.':4,'pron.':5,'conj.':6,'num.':7,'int.':8,'art.':9}
# ★ 长词性必须排在短词性之前，否则 'vt. 使延长' 会被拆成 v + 't. 使延长'
_POS_ALT=r'(vt|vi|num|n|v|adj|adv|prep|pron|conj|int|art)'
POS_RE=re.compile(r'^'+_POS_ALT+r'\.?\s*(.*)$')
TOKEN=re.compile(r"[A-Za-z]+(?:['’\-][A-Za-z]+)*")
ANN=re.compile(r'（\s*([A-Za-z][A-Za-z\-\' ]{1,30}?)\s+(n|v|vt|vi|adj|adv|prep)\.?\s*）')
BADSUB=re.compile(r'[<【]|（[^）]*形式[^）]*）')
def norm(s): return (s or '').replace('’',"'").lower().strip()
def pos_norm(p):
    p=(p or '').strip().rstrip('.')
    if p in ('vt','vi','v'): return 'v.'
    return (p+'.') if p else ''
def common(a,b):
    k=0
    while k<min(len(a),len(b)) and a[k]==b[k]: k+=1
    return k
def related(w,t):
    w,t=norm(w),norm(t)
    if not w or not t: return False
    if w==t: return True
    if len(w)<3 or len(t)<3: return False
    return w.startswith(t) or t.startswith(w) or common(w,t)>=4
def related_strong(w,t):
    """词性分组首词/括号注记：放宽到共同前缀>=3（如 base→basic/basis）"""
    w,t=norm(w),norm(t)
    if not w or not t: return False
    if w==t: return True
    if len(w)<3 or len(t)<3: return False
    return w.startswith(t) or t.startswith(w) or common(w,t)>=3
def best_in_phrase(w,ph,strict=True):
    best=None;bk=-1
    for t in TOKEN.findall(ph or ''):
        if (related if strict else related_strong)(w,t):
            k=common(norm(w),norm(t))
            if k>bk: bk,best=k,t
    return best
def variants(word): return set(norm(p) for p in re.split(r'/',word) if p.strip())
def clean_sub(s):
    s=s.strip()
    s=re.sub(r'^\d+\s*[、.．]\s*','',s)
    s=re.sub(r'^\s*(?:um|vt|vi|num|n|v|adj|adv|prep|pron|conj)\.\s*','',s)
    s=s.replace('[','').replace(']','')
    if '：' in s: s=s.split('：')[0]
    if s.startswith('（') and '）' in s: s=s[s.index('）')+1:]
    if '（' in s and s.index('（')>0 and len(s)>12: s=s[:s.index('（')]
    return s.strip('，。；、 ')
def shorten(t,maxn=2,maxlen=22):
    subs=[clean_sub(x) for x in re.split(r'[；;]',t or '')]
    subs=[x for x in subs if x]
    keep=[s for s in subs if not BADSUB.search(s)]
    if not keep: return ''
    out='；'.join(keep[:maxn])
    if len(out)>maxlen:
        cut=out[:maxlen]
        p=max(cut.rfind('，'),cut.rfind('；'))
        if p>=4: cut=cut[:p]
        out=cut
    return out
def first_per_pos(pairs):
    d=OrderedDict()
    for p,t in pairs:
        if p not in d: d[p]=t
    return d
def ec_segments(trs):
    out=[]
    for chunk in (trs or []):
        cur=None
        for seg in str(chunk).split('；'):
            seg=seg.strip()
            if not seg: continue
            mm=POS_RE.match(seg)
            if mm: cur=pos_norm(mm.group(1)); out.append([cur,mm.group(2).strip()])
            elif cur: out.append([cur,seg])
            elif not out: out.append(['',seg])   # 无词性（成语）
    if not out and trs: out=[['',str(trs[0])]]
    return [x for x in out if x[1]]
def ind_pairs(w,D):
    return [(pos_norm(p),t) for p,t in ((D.get(w) or {}).get('ind') or [])]
def ec_pairs(w,D): return ec_segments((D.get(w) or {}).get('trs'))
def gloss_fill(word,tgt,D,prefer_ind=True):
    ind=ind_pairs(word,D); ec=ec_pairs(word,D)
    first,second=(ind,ec) if prefer_ind else (ec,ind)
    res=OrderedDict()
    for p in tgt:
        for p2,t in first:
            if p2==p: res[p]=t; break
    for p in tgt:
        if p in res: continue
        for p2,t in second:
            if p2==p: res[p]=t; break
    if not res: res=first_per_pos(first) or first_per_pos(second)
    return res
def inf_set(word,D):
    s=set()
    for name,val in ((D.get(word) or {}).get('wfs') or []):
        for v in re.split(r'或',val):
            if v.strip(): s.add(norm(v))
    return s
def own_pos_ordered(word,rows_idx,rows,D):
    """词条自身词性（按源数据顺序）：短语组里用的是本词本身或其屈折形式"""
    fv=variants(word); own=[]; inf=inf_set(word,D)
    if ' ' not in word:
        for i in rows_idx:
            pos=pos_norm(rows[i].get('pos',''))
            if not pos or pos in own: continue
            h=best_in_phrase(word,rows[i]['ph'],strict=False)
            if not h: continue
            hn=norm(h)
            if hn in fv: own.append(pos); continue
            # 短语里用的是本词的复数（如 advance→advances、material→materials）
            if hn.endswith('s') and not hn.endswith(('ss','us','is','ous','ess')):
                cands=[h[:-3]+'y',h[:-3]+'ie'] if hn.endswith('ies') else [h[:-2],h[:-1]]
                if any(norm(c) in fv for c in cands): own.append(pos)
    if not own:
        p=form_pos(word,'',D)
        if p: own.append(p)
    return own
def build_hzh(word,rows_idx,rows,D,override=None):
    if override: return sanitize_zh(override)
    tgt=[]
    for p in own_pos_ordered(word,rows_idx,rows,D):
        if p not in tgt: tgt.append(p)
    if not tgt:
        for p,tt in ind_pairs(word,D):
            if p not in tgt: tgt.append(p)
    if not tgt:
        for p,tt in ec_pairs(word,D):
            if p not in tgt: tgt.append(p)
    g=gloss_fill(word,tgt,D)
    if not g:  # 成语：无词性
        ec=ec_pairs(word,D) or ind_pairs(word,D)
        if ec:
            s=shorten(ec[0][1])
            return s
        return ''
    out=[]
    for p,t in g.items():
        s=shorten(t)
        if s: out.append((p,s))
    out.sort(key=lambda x:POS_ORDER.get(x[0],99))
    return sanitize_zh('；'.join((f"{p} {s}" if p else s) for p,s in out))
def singularize(f,D):
    fl=norm(f)
    if fl.endswith(('ss','us','is','ous','ess')) or not fl.endswith('s'): return f
    cands=[f[:-3]+'y',f[:-3]+'ie'] if fl.endswith('ies') else [f[:-2],f[:-1]]
    for c in cands:
        if c and c!=f and D.get(c) and (D[c].get('ind') or D[c].get('trs')): return c
    return f
def form_pos(f,spos,D):
    ec=ec_pairs(f,D); ind=ind_pairs(f,D)
    have=[]
    for p,t in ec+ind:
        if p and p not in have: have.append(p)
    if spos and spos in have: return spos     # 源标注词性，词典可印证 → 采信
    if have: return have[0]                   # 否则以词典首个词性为准
    return spos or ''
def form_gloss(f,pos,D):
    ec=ec_pairs(f,D); ind=ind_pairs(f,D)
    for p,t in ec:
        if p==pos: return t
    for p,t in ind:
        if p==pos: return t
    if ec: return ec[0][1]
    if ind: return ind[0][1]
    return ''
def dp_translate(dp):
    return {'noun':'n.','verb':'v.','adjective':'adj.','adverb':'adv.','preposition':'prep.'}.get((dp or '').lower(),'')
SUFFIX=set('''ly ness ment tion sion ation ition er or ist ism ive al ial ical ic ful less able ible
ous ious eous y en ify ize ise ance ence ant ent ity ty th hood ship ward wise ing ed ate cy ry age dom
ern some ee eer ard an ian ese ish ion sion tion ation'''.split())
def suffix_ok(rem):
    return rem in SUFFIX or any(rem.endswith(s) and len(rem)<=len(s)+2 for s in SUFFIX)
def build_wf(word,rows_idx,rows,D,drop=()):
    fv=variants(word)
    d=D.get(word) or {}
    inf=set()
    for name,val in (d.get('wfs') or []):
        for v in re.split(r'或',val):
            if v.strip(): inf.add(norm(v))
    own=set(own_pos_ordered(word,rows_idx,rows,D))
    cands=OrderedDict()          # form -> (spos, strong)
    if ' ' not in word:
        for i in rows_idx:
            r=rows[i]; pos=pos_norm(r.get('pos',''))
            for m in ANN.finditer(r['cn']):
                f=m.group(1).strip()
                if norm(f) not in fv and related_strong(word,f): cands.setdefault(f,(pos_norm(m.group(2)),True))
            h=best_in_phrase(word,r['ph'],strict=False)
            if h and norm(h) not in fv and related_strong(word,h):
                cands.setdefault(h,(pos,bool(pos)))
        for dw,dp,dz in (d.get('deriv') or []):
            if dw and norm(dw) not in fv and related(word,dw): cands.setdefault(dw,(dp_translate(dp),True))
    wn=norm(word); out=[]; seen=set()
    dropn=set(norm(x) for x in drop)
    for f,(spos,strong) in cands.items():
        if ' ' in f or '-' in f: continue
        f2=singularize(f,D)
        k=norm(f2)
        if k in fv or k in seen or k in dropn: continue
        fd=D.get(f2) or {}
        if not (fd.get('ind') or fd.get('trs')): continue
        p=form_pos(f2,spos,D)
        if k in inf:
            # 屈折形式：与词条同词性（三单/复数/同形动词形式）→ 丢
            if not p or not own or p in own: continue
            # 非词性组扫出的，只有词典判定为形容词/副词才留（如 alarmed/concerned），
            # 动名词/同形名词（如 frying）不留
            if not strong and p not in ('adj.','adv.'): continue
        if not strong and k.startswith(wn) and len(k)>len(wn):
            rems=set()
            for r0 in (k[len(wn):], k[max(0,len(wn)-1):]):
                if r0 and r0[0]!='' and r0[0]==wn[-1] and r0[0] not in 'aeiou': r0=r0[1:]   # 双写辅音
                rems.add(r0)
            if not any(suffix_ok(r) for r in rems): continue   # 复合词（如 steakhouse）→ 丢
        if not p: continue
        zh=sanitize_zh(shorten(form_gloss(f2,p,D)))
        ov=WF_GLOSS.get(k) or WF_GLOSS.get(norm(f))
        if ov:
            op,oz=ov.split('|',1)
            if op: p=op
            zh=sanitize_zh(oz.replace('|',''))
        if not zh: continue                     # ★ 词典无中文 → 宁缺毋滥
        seen.add(k)
        out.append({'lab':f2,'pos':p,'zh':zh,'ipa':fd.get('ipa','')})
    return out

def sanitize_zh(s):
    """统一标点：ASCII 省略号 → 中文省略号；去掉多余的半角逗号空格"""
    s=s or ''
    s=s.replace('......','……').replace('...','……')
    s=re.sub(r'，\s+','，',s)
    return s.strip()

# ==================== 人工校订 ====================
# 词条释义：词典首选义项与本教材不符的，逐条订正
HZH_OVERRIDE = {
 'thinking': 'n. 思维，思考；想法',
 'advance': 'n. 前进；进步，进展；v. 前进，推进；发展；adj. 预先的，事先的',
 'senior': 'adj. 年长的；级别高的；n. 较年长的人；毕业班学生',
 'secondary': 'adj. 中学的；次要的',
 'argument': 'n. 争论，争吵；论点，论据',
 'rough': 'adj. 粗糙的；不平的；艰难的；adv. 粗略地',
 'emotion': 'n. 情感，情绪',
 'sour': 'adj. 酸的，酸味的；v. （使）变糟，变坏',
 'teller': 'n. 讲述者；（银行）出纳员',
 'power': 'n. 力量；电力；权力',
 'staff': 'n. 全体职工，工作人员；v. 为……配备人员',
 'saucer': 'n. 茶托，茶碟',
 'digest': 'v. 消化；领会；n. 摘要',
 'blues': 'n. 布鲁斯音乐（蓝调）',
 'column': 'n. 柱，圆柱；专栏',
 'combination': 'n. 结合体，混合物；组合',
 'genius': 'n. 天才；天赋',
 'filling': 'n. 填料，馅',
 'flavour/flavor': 'n. 味道，风味；v. 给……调味',
 'chilli/chili': 'n. 辣椒',
 'disc/disk': 'n. 磁盘；圆盘',
 'see eye to eye with sb (on sth)': '与某人（在某事上）看法一致',
 'be on sb’s back about sth': '不断烦扰某人（要求其做某事）',
 'draw sth out of sth': '从……中引出（某物）',
 'let sth loose': '释放，放开',
 'get down to (doing) sth': '开始认真做（某事）',
 # —— 第二轮校订（2026-09-27，修残缺/串义/与教材不符）——
 'junior': 'adj. 级别（或地位）较低的；n. （中学或大学的）三年级学生',
 'cheer up': 'v. 使振作起来；高兴起来',
 'microorganism': 'n. 微生物',
 'possess': 'v. 拥有，持有；具有（品质或能力）',
 'hit the spot': '正合口味；恰到好处',
 'bond': 'n. 纽带，联系；债券；v. （使）建立亲密关系；（使）黏合',
 'relief': 'n. 宽慰，轻松；（疼痛或不快的）减轻，缓解',
 'former': 'adj. 以前的，从前的；前任的',
 'poison': 'n. 毒药；毒素；v. 污染；毒害',
 'security': 'n. 安全；保障；保护措施',
 'plain': 'adj. 朴素的，无装饰的；清楚的，明白的；n. 平原',
 'shark': 'n. 鲨鱼',
 'vary': 'v. 变化，不同；（使）呈现差异',
 'variety': 'n. 多样化，变化；不同种类；多种式样',
 'stuff': 'n. 东西，物品；v. 填满，塞满',
 'gifted': 'adj. 有天赋的，有才华的',
 'composer': 'n. 作曲家；创作者',
 'volume': 'n. 音量；卷，册；体积',
 'breath': 'n. 气息；呼吸的空气；呼吸',
 'lower': 'adj. 较低的，低下的；v. 降低，减少',
 'cattle': 'n. 牛（总称）',
 'committee': 'n. 委员会；委员',
 'species': 'n. 物种；种',
 'length': 'n. 长度；（时间的）长短',
 'adaptation': 'n. 适应；改编作品',
 'reaction': 'n. 反应；回应',
 'reputation': 'n. 名声，名誉',
 'expectation': 'n. 预料，预期；期望',
 'sorrow': 'n. 悲痛，悲伤',
 'compose': 'v. 作曲；组成，构成',
 'pole': 'n. （行星的）极；地极；柱，杆；v. 用篙撑（船）',
 'locate': 'v. 定位；找出……的准确位置',
 'battle': 'n. 战斗，战役；v. 与……搏斗；与……较量',
 'far and wide': '到处；四处；广泛地',
 'time': 'n. 时间；次数；v. 计时',
 'gently': 'adv. 温柔地；轻轻地，轻柔地',   # 词典原文误作「轻轻滴」
 'fry': 'v. 油煎，油炸；n. 油炸食品',
 'roof': 'n. 屋顶；顶部',
 'stair': 'n. 梯级；楼梯',
 'lap': 'n. 大腿部（腰以下到膝为止）；一圈',
}
# 词形变化：剔除个别由分词/构词误入的项
WF_DROP = {
 'rate': ['rated'],
 'compose': ['composed'],
 'poster': ['post'],
 'desire': ['desired'],
 'estimate': ['estimated'],
 'buffet': ['buffeted'],
 'greet': ['greeted'],
 'staff': ['staffed'],
 'anger': ['angered'],
 # —— 第二轮（2026-09-27）：非派生（只是原词/构词错挂）或过于生僻 → 剔除
 'breakdown': ['break'],        # breakdown 并非 break 的派生词
 'unearth': ['unearthed'],      # 「未接地的」与教材义项无关
 'column': ['columnar'],        # 过于生僻
}
# 词形变化释义：词典义项与教材不符/残缺时逐条订正（键为词形本身，小写）
WF_GLOSS = {
 'potentially': 'adv.|可能地，潜在地',
 'positively': 'adv.|积极地；肯定地；确实',
 'acquired': 'adj.|后天获得的',
 'biological': 'adj.|生物的，生物学的',
 'biologist': 'n.|生物学家',
 'improvement': 'n.|改进，改善',
 'advanced': 'adj.|先进的，高级的',
 'advancement': 'n.|前进，进展；提升',
 'challenging': 'adj.|富于挑战性的',
 'characteristic': 'adj.|典型的，独特的；n. 特征，特点',
 'characterize': 'v.|描述，刻画；具有……的特征',
 'resourceful': 'adj.|足智多谋的',
 'secondly': 'adv.|其次，第二',
 'secondarily': 'adv.|其次地，次要地',
 'contribute': 'v.|贡献；投稿；有助于',
 'contributor': 'n.|投稿人；贡献者',
 'possession': 'n.|拥有；所有物，财产',
 'strategic': 'adj.|战略的，战略性的',
 'gift': 'n.|天赋，才能；礼物',
 'brilliantly': 'adv.|出色地，卓越地',
 'unusually': 'adv.|不寻常地，异乎寻常地',
 'economically': 'adv.|在经济上；经济地',
 'smoggy': 'adj.|烟雾弥漫的',
 'dampness': 'n.|潮湿，湿气',
 'dampen': 'v.|使潮湿；（使）减弱',
 'saltiness': 'n.|咸味，咸度',
 'sourness': 'n.|酸味',
 'toughness': 'n.|坚韧；韧性',
 'roughness': 'n.|粗糙（度）；粗暴',
 'uniqueness': 'n.|独特性',
 'eagerness': 'n.|渴望，热切',
 'gentleness': 'n.|温柔，温和',
 'powerless': 'adj.|无力的，无能为力的',
 'aimless': 'adj.|没有目标的，无目的的',
 'spotless': 'adj.|无污点的，一尘不染的',
 'nutritious': 'adj.|有营养的，营养丰富的',
 'lengthen': 'v.|（使）变长，加长',
 'shorten': 'v.|（使）变短，缩短',
 'flatten': 'v.|（使）变平',
 'loosen': 'v.|（使）变松，松开',
 'chemically': 'adv.|用化学方法，从化学角度',
 'procedural': 'adj.|程序上的，程序性的',
 'documentation': 'n.|（证明）文件，凭证',
 'generation': 'n.|一代（人）；产生',
 'generator': 'n.|发电机；生成器',
 'multiply': 'v.|乘；大大增加，倍增',
 'expansion': 'n.|扩大，扩张',
 'expansive': 'adj.|广阔的；扩张的',
 'rainfall': 'n.|降雨量',
 'gentle': 'adj.|温柔的；轻柔的，和缓的',
 'secure': 'adj.|安全的；牢固的，可靠的',
 'concerned': 'adj.|担心的，忧虑的；有关的',
 'informed': 'adj.|知情的，了解情况的',
 'greedy': 'adj.|贪婪的，贪心的',
 'greed': 'n.|贪婪，贪欲',
 'fog': 'n.|雾',
 'salt': 'n.|盐，食盐',
 'mix': 'v.|混合，（使）调和；n. 混合物',
 'fill': 'v.|装满，充满；填塞',
 'wrap': 'v.|包，裹，包装；n. 包装材料',
 'tell': 'v.|告诉，告知；讲述',
 'edit': 'v.|编辑，校订',
 'break': 'v.|打破，折断；n.|休息',
}
