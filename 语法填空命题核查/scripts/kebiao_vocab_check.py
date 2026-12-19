# -*- coding: utf-8 -*-
"""语法填空命题核查器（课标表 + 译林教材表 双表）
口径：
  ★ 2026-09-23 晚用户新规：提示词/答案词**落在任一表即可**（不要求同时命中两表）；
    **选用时教材优先**（同义或同档候选，先取译林教材词，再看课标词）。
  生词率上限：**6%**（原 3%，同日放宽）；词数目标 **180—240**（原 200—210）。
  严格口径 = 表内原词 + 屈折变化（复数/-ed/-ing/-er/-est/不规则动词形）
  高考通行口径 = 严格 + 常见词缀派生 + 复合词；专有名词/数词量词/拼音借词单列不计
用法：
  python kebiao_vocab_check.py --build <课标docx> <译林docx>      # 重建词库
  python kebiao_vocab_check.py --text <file.txt> [--tag 标记]      # 核查文本
  python kebiao_vocab_check.py --html <file.html> [--tag en]       # 核查 HTML 里某标签段落
  python kebiao_vocab_check.py --words "combination,typically,emit"  # 定点查候选词落在哪张表
"""
import json, re, sys, os, argparse
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))
def _load(name):
    f = os.path.join(HERE, name)
    return set(json.load(open(f))) if os.path.exists(f) else set()

KB = _load('kb.json')      # 课标词汇表
YL = _load('yl.json')      # 译林教材词汇表
WORDS = KB | YL

# ---------- 屈折变化（严格口径内）----------
IRR = {}
for line in """be:be,am,is,are,was,were,been,being|have:have,has,had,having|do:do,does,did,done,doing
go:go,goes,went,gone,going|say:say,says,said,saying|make:make,makes,made,making|take:take,takes,took,taken,taking
come:come,comes,came,coming|see:see,sees,saw,seen,seeing|know:know,knows,knew,known,knowing|get:get,gets,got,gotten,getting
give:give,gives,gave,given,giving|find:find,finds,found,finding|think:think,thinks,thought,thinking|tell:tell,tells,told,telling
become:become,becomes,became,become,becoming|show:show,shows,showed,shown,showing|leave:leave,leaves,left,leaving
feel:feel,feels,felt,feeling|bring:bring,brings,brought,bringing|begin:begin,begins,began,begun,beginning
keep:keep,keeps,kept,keeping|hold:hold,holds,held,holding|write:write,writes,wrote,written,writing|stand:stand,stands,stood,standing
hear:hear,hears,heard,hearing|let:let,lets,let,letting|mean:mean,means,meant,meaning|set:set,sets,set,setting
meet:meet,meets,met,meeting|run:run,runs,ran,run,running|pay:pay,pays,paid,paying|sit:sit,sits,sat,sitting
speak:speak,speaks,spoke,spoken,speaking|lie:lie,lies,lay,lain,lying|lead:lead,leads,led,leading|read:read,reads,read,reading
grow:grow,grows,grew,grown,growing|lose:lose,loses,lost,losing|fall:fall,falls,fell,fallen,falling|send:send,sends,sent,sending
build:build,builds,built,building|understand:understand,understands,understood,understanding|draw:draw,draws,drew,drawn,drawing
break:break,breaks,broke,broken,breaking|spend:spend,spends,spent,spending|cut:cut,cuts,cut,cutting|rise:rise,rises,rose,risen,rising
drive:drive,drives,drove,driven,driving|buy:buy,buys,bought,buying|wear:wear,wears,wore,worn,wearing|choose:choose,chooses,chose,chosen,choosing
seek:seek,seeks,sought,seeking|hide:hide,hides,hid,hidden,hiding|throw:throw,throws,threw,thrown,throwing|catch:catch,catches,caught,catching
teach:teach,teaches,taught,teaching|fight:fight,fights,fought,fighting|strike:strike,strikes,struck,striking|stick:stick,sticks,stuck,sticking
sweep:sweep,sweeps,swept,sweeping|shine:shine,shines,shone,shining|shake:shake,shakes,shook,shaken,shaking|steal:steal,steals,stole,stolen,stealing
swim:swim,swims,swam,swum,swimming|wake:wake,wakes,woke,woken,waking|win:win,wins,won,winning|sell:sell,sells,sold,selling
sing:sing,sings,sang,sung,singing|sink:sink,sinks,sank,sunk,sinking|ring:ring,rings,rang,rung,ringing|shut:shut,shuts,shut,shutting
spread:spread,spreads,spread,spreading|split:split,splits,split,splitting|shed:shed,sheds,shed,shedding|feed:feed,feeds,fed,feeding
forget:forget,forgets,forgot,forgotten,forgetting|freeze:freeze,freezes,froze,frozen,freezing|hit:hit,hits,hit,hitting|hurt:hurt,hurts,hurt,hurting
put:put,puts,put,putting|cost:cost,costs,cost,costing|blow:blow,blows,blew,blown,blowing|bear:bear,bears,bore,borne,bearing
lie2:lie,lies,lied,lying|lie3:lie,lies,lay,lain,lying|lay:lay,lays,laid,laying|hang:hang,hangs,hung,hanging
bite:bite,bites,bit,bitten,biting|beat:beat,beats,beat,beaten,beating|bend:bend,bends,bent,bending|bleed:bleed,bleeds,bled,bleeding
deal:deal,deals,dealt,dealing|dig:dig,digs,dug,digging|dream:dream,dreams,dreamt,dreamed,dreaming|eat:eat,eats,ate,eaten,eating
fly:fly,flies,flew,flown,flying|forbid:forbid,forbids,forbade,forbidden,forbidding|forgive:forgive,forgives,forgave,forgiven,forgiving
lend:lend,lends,lent,lending|ligh:light,lights,lit,lighted,lighting|quit:quit,quits,quit,quitting|rid:rid,rids,rid,ridding
sew:sew,sews,sewed,sewn,sewing|spell:spell,spells,spelt,spelled,spelling|spill:spill,spills,spilt,spilled,spilling
drink:drink,drinks,drank,drunk,drinking|spring:spring,springs,sprang,sprung,springing|sting:sting,stings,stung,stinging|tear:tear,tears,tore,torn,tearing
sink2:sink,sinks,sank,sunk,sinking|wake2:wake,wakes,woke,woken,waking|weave:weave,weaves,wove,woven,weaving|weep:weep,weeps,wept,weeping
""" .split('|'):
    if ':' not in line: continue
    base, forms = line.split(':', 1)
    base = base.rstrip('0123456789')
    for f in forms.split(','):
        IRR[f.strip()] = base

INFL_SUF = [('ies','y'),('ied','y'),('ier','y'),('iest','y'),('ies','y'),
            ('es',''),('es','e'),('s',''),('ed',''),('ed','e'),('ed','y'),
            ('ing',''),('ing','e'),('ing','y'),('er',''),('er','e'),('est',''),('est','e'),
            ('s',''),("'s",'')]

def infl_base(w):
    """屈折还原（严格口径）"""
    if w in IRR: return IRR[w]
    for suf, rep in INFL_SUF:
        if w.endswith(suf) and len(w) - len(suf) >= 2:
            cand = w[:-len(suf)] + rep
            if cand in WORDS: return cand
            if len(cand) > 2 and cand[-1] == cand[-2] and cand[:-1] in WORDS: return cand[:-1]
            if cand.endswith('i') and cand[:-1] + 'y' in WORDS: return cand[:-1] + 'y'
    return None

# ---------- 常见词缀派生（高考通行口径内）----------
DER_SUF = ['ly','ally','ally','less','lessly','lessness','ness','ment','ments','ion','ions','tion','tions','ation','ations',
           'ances','ences','ancy','encies','ance','ence','ency','ancy',
           'ive','ively','ity','ities','al','ally','ic','ical','ically','ous','ously','ful','fully','able','ably','ible','ibly',
           'er','or','ers','ors','ist','ists','ism','ship','hood','dom','ward','wards','en','ish','ary','ory','y','ize','ise','ised','ized']
DER_PRE = ['un','in','im','ir','il','non','dis','mis','re','over','under','pre','post','sub','inter','super','anti','auto','co','de','en','fore','mid','out','semi','up']

def der_base(w):
    """派生还原（宽口径）"""
    for suf in sorted(DER_SUF, key=len, reverse=True):
        if w.endswith(suf) and len(w) - len(suf) >= 2:
            stem = w[:-len(suf)]
            for cand in (stem, stem + 'e', stem + 'y', stem[:-1] if len(stem) > 2 and stem[-1] == stem[-2] else None):
                if cand and cand in WORDS: return (cand, suf)
    for pre in sorted(DER_PRE, key=len, reverse=True):
        if w.startswith(pre) and len(w) - len(pre) >= 2:
            if w[len(pre):] in WORDS: return (w[len(pre):], pre)
    return None

def is_compound(w):
    if '-' in w:
        segs = [s for s in w.split('-') if s]
        if segs and all(s in WORDS or s.isdigit() or infl_base(s) or w2ok(s) for s in segs): return True
    if len(w) > 5 and w.isalpha():
        for i in range(3, len(w) - 2):
            a, b = w[:i], w[i:]
            if (a in WORDS or infl_base(a) or der_base(a)) and (b in WORDS or der_base(b)): return True
    return False

NUM = set('zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen '
          'twenty thirty forty fifty sixty seventy eighty ninety hundred thousand million billion first second third fourth fifth sixth '
          'seventh eighth ninth tenth eleventh twelfth thirteenth twentieth half quarter double triple twice'.split())
LOAN = {'yuan','liangcha','yaoshi','tongyuan','jiao','fen','qipao','hanfu','kungfu','tofu','dimsum','wushu','tai','chi','qi'}
STOP_DFLT = set('a an the'.split())

def w2ok(w):
    return bool(infl_base(w) or der_base(w) or is_compound(w))

def classify(w):
    lw = w.lower().strip("'")
    core = re.sub(r"'s$", "", lw)
    if core in WORDS: return ('表内原词', core)
    if core in NUM: return ('数词量词', core)
    if core in LOAN: return ('拼音借词', core)
    if core in IRR: return ('屈折', IRR[core])
    b = infl_base(core)
    if b: return ('屈折', b)
    if re.fullmatch(r'[A-Z][a-zA-Z]+', w): return ('专有名词', core)
    d = der_base(core)
    if d: return ('派生', d[0])
    if is_compound(core): return ('复合', core)
    return ('超纲', None)


CONTRACT = {"isn't":"is not","aren't":"are not","wasn't":"was not","weren't":"were not","don't":"do not",
 "doesn't":"does not","didn't":"did not","can't":"can not","couldn't":"could not","won't":"will not",
 "wouldn't":"would not","shouldn't":"should not","hasn't":"has not","haven't":"have not","hadn't":"had not",
 "mustn't":"must not","it's":"it is","that's":"that is","he's":"he is","she's":"she is","there's":"there is",
 "we're":"we are","they're":"they are","you're":"you are","I'm":"I am","I've":"I have","we've":"we have",
 "they've":"they have","he's been":"he has been"}

def expand_contractions(text):
    for k, v in CONTRACT.items():
        text = re.sub(re.escape(k), v, text, flags=re.I)
    return re.sub(r"(\w+)n't\b", r"\1 not", text)

def count(tokens):
    c = Counter(); strict = Counter(); kat = Counter(); strict_n = 0
    for t in tokens:
        k, b = classify(t)
        kat[k] += 1
        if k in ('超纲', '派生', '复合'):
            strict_n += 1
            if k == '超纲': strict[t.lower()] += 1
            else: c[t.lower()] += 1
        c['__total__'] += 0
    return kat, strict, strict_n

def report(tokens, label=''):
    n = len(tokens)
    kat = Counter(); wide = Counter(); strict = Counter()
    for t in tokens:
        k, b = classify(t)
        kat[k] += 1
        if k == '超纲':
            strict[t.lower()] += 1; wide[t.lower()] += 1
        elif k in ('派生', '复合'):
            strict[t.lower()] += 1          # 严格口径：派生/复合也算超纲
    ws, ww = sum(strict.values()), sum(wide.values())
    print(f'===== {label} =====  总词数 {n}')
    for k in ('表内原词','屈折','派生','复合','专有名词','数词量词','拼音借词','超纲'):
        if kat[k]: print(f'   {k}: {kat[k]}')
    print(f'   ★ 严格口径（表内原词＋屈折以外都算超纲）: {ws} 词次 = {100*ws/n:.2f}%')
    print(f'   ★ 高考通行口径（承认常见词缀派生/复合，仅真超纲计入）: {ww} 词次 = {100*ww/n:.2f}%')
    if ww:
        print('   通行口径下的超纲词：')
        for w, c in wide.most_common(): print(f'      · {w} ×{c}')
    if ws - ww:
        extra = {k: v for k, v in strict.items() if k not in wide}
        print('   （严格口径额外计入的派生/复合词：' + ', '.join(f'{w}×{c}' for w, c in
              Counter(extra).most_common()) + '）')
    return ws, ww, n

def table_of(w):
    """判断候选词落在哪张表（新规：两表**任一**即可，**教材优先**）
    返回 (来源, 命中形式)：'教材' / '课标' / '两表' / '表外'"""
    c = w.lower().strip(".,;:!?\"'()")
    cands = [c]
    b = infl_base(c)
    if b: cands.append(b)
    d = der_base(c)
    if d: cands.append(d[0] if isinstance(d, tuple) else d)
    for x in cands:
        in_k, in_y = x in KB, x in YL
        if in_k and in_y: return ('两表', x)
        if in_y: return ('教材', x)
        if in_k: return ('课标', x)
    return ('表外', None)


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--build', nargs=2, metavar=('KB_DOCX','YL_DOCX'))
    ap.add_argument('--text'); ap.add_argument('--html')
    ap.add_argument('--words', help='逗号分隔的候选词（提示词/答案词），逐个报表来源；教材优先')
    ap.add_argument('--tag', default='en')
    a = ap.parse_args()
    if a.build:
        import subprocess
        subprocess.run([sys.executable, os.path.join(HERE, 'kb_parse.py'), a.build[0], a.build[1],
                        os.path.join(HERE, 'kb.json'), os.path.join(HERE, 'yl.json')])
        sys.exit()
    if a.words:
        print('===== 候选词双表定点核查（新规：任一表即可，教材优先）=====')
        ok = bad = 0
        for w in [x.strip() for x in a.words.split(',') if x.strip()]:
            src, form = table_of(w)
            if src == '表外':
                bad += 1
                print(f'   ✗ {w:<18} 两表皆无 → 不可作提示词/答案词（留在正文里只算生词）')
            else:
                ok += 1
                mark = '★教材优先' if src == '教材' else ('两表都有，直接用' if src == '两表'
                                                    else '仅课标表（教材未收）')
                print(f'   ✓ {w:<18} 来源＝{src}（命中 {form}）　{mark}')
        print(f'   —— 合计 {len([x for x in a.words.split(",") if x.strip()])} 个：可用 {ok} ／ 不可用 {bad}')
        sys.exit(0 if bad == 0 else 1)
    if a.text:
        raw = open(a.text, encoding='utf-8').read()
        raw = re.sub(r'<<\d+:[^>]*>>', ' ', raw); raw = re.sub(r'\([a-z]+\)', ' ', raw)
        raw = expand_contractions(raw)
        toks = [t for t in re.findall(r"[A-Za-z][A-Za-z'\-]*", raw) if not t.isupper()]
        report(toks, a.text)
