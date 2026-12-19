"""Validate reusable teaching overlays against immutable source text and options."""
import json,sys
from pathlib import Path
from reading_map import audit_reading_maps

def audit_teaching(d,profile='full'):
    reading_maps=audit_reading_maps(d,profile)
    enhanced=bool(d.get('teaching_edition'))
    counts={'marks':0,'questions':0,'comparisons':0,'display_gaps':0,'selected_sentences':0,'seven_logic_cards':0}
    errors=[]
    def need(ok,msg):
        if not ok:errors.append(msg)
    for s in d.get('sections',[]):
        sid=s['id'];pars={p['id']:p['text'] for p in s.get('paragraphs',[])};qids={q['id'] for q in s.get('questions',[])}
        def exact(row,context,unique=False):
            text=pars.get(row.get('paragraph_id'),'');q=row.get('quote','')
            need(isinstance(q,str) and bool(q) and q in text,context+': 引文必须逐字匹配指定原文')
            if unique and q:need(text.count(q)==1,context+': 引文范围不唯一，请指定更完整表达')
        supported=s.get('kind') in {'reading','seven','cloze','grammar'}
        if str(d.get('teaching_edition',{}).get('version','')).startswith('1.7.') and s.get('kind')=='seven':
            need(bool(s.get('seven_logic_version')),sid+': 本版七选五须声明逻辑增强字段')
        overview=s.get('teaching_overview')
        if enhanced and supported:need(bool(overview),sid+': 缺少体裁、话题与结构');need('teaching_marks' in s,sid+': 缺少词句标注字段（允许空数组）')
        if overview:
            for k in ['genre','topic','methods']:need(isinstance(overview.get(k),str) and bool(overview[k].strip()),sid+': 缺少 '+k)
            need(bool(overview.get('flow')),sid+': 缺少篇章流程')
            for x in overview.get('flow',[]):need(x.get('paragraph_id') in pars and bool(x.get('label')),sid+': 结构节点无效')
        ranges={}
        if s.get('sentence_selection'):
            policy=s['sentence_selection']
            need(policy.get('reviewed') is True and bool(policy.get('reason')) and bool(policy.get('policy')),sid+': 选句审阅说明不完整')
            rows=s.get('sentences',[])
            need(rows==s.get('close_reading_sentences'),sid+': 两个长难句入口的数据不一致')
            for a in rows:
                exact(a,sid+'长难句')
                for k in ['difficulty','teaching_prompt','backbone','logic','answer_connection','translation']:
                    need(isinstance(a.get(k),str) and bool(a[k].strip()),sid+': 长难句缺少 '+k)
                need(bool(a.get('question_ids')) and all(q in qids for q in a.get('question_ids',[])),sid+': 长难句关联题号无效')
                need(bool(a.get('expansions')),sid+': 长难句缺少修饰依附拆解')
                for x in a.get('expansions',[]):
                    need(bool(x.get('quote')) and x['quote'] in a.get('quote',''),sid+': 拆解片段不在原句中')
                    need(all(isinstance(x.get(k),str) and bool(x[k].strip()) for k in ['target','role','explanation']),sid+': 拆解依附说明不完整')
                if a.get('imitation'):
                    need(all(a['imitation'].get(k) for k in ['prompt','chinese','frame','example','check']),sid+': 可选仿写字段不完整')
                counts['selected_sentences']+=1
        for a in s.get('writing_practice',[]):
            need(isinstance(a.get('chinese'),str) and bool(a['chinese'].strip()),sid+': 汉译英缺少中文题目')
            need(a.get('chinese','')!='结合本篇主题，用该句式写一句表达建议、行动或变化的句子。',sid+': 不能用泛化任务代替汉译英题目')
        for m in s.get('teaching_marks',[]):
            exact(m,sid+'标注',True);need(m.get('kind') in {'word','phrase','sentence'},sid+': 标注类型无效')
            need(bool(m.get('meaning')) and bool(m.get('why')),sid+': 标注缺少语境义或选择理由')
            text=pars.get(m.get('paragraph_id'),'');a=text.find(m.get('quote',''));b=a+len(m.get('quote',''))
            if a>=0:
                prior=ranges.setdefault(m['paragraph_id'],[]);need(not any(a<y and b>x for x,y in prior),sid+': 重点词句范围重叠');prior.append((a,b))
            counts['marks']+=1
        for g in s.get('display_gaps',[]):
            exact(g,sid+'空位',True);need(g.get('qid') in qids,sid+': 空位题号不属于本节')
            need('{{'+g.get('qid','')+'}}' not in pars.get(g.get('paragraph_id'),''),sid+': 已有标准空位，不得重复映射');counts['display_gaps']+=1
        for q in s.get('questions',[]):
            label=sid+'/'+q['id'];t=q.get('teaching')
            if enhanced and supported:need(bool(t),label+': 缺少精简教学字段')
            if not t:continue
            counts['questions']+=1
            logic=t.get('seven_logic')
            if s.get('seven_logic_version'):need(isinstance(logic,dict),label+': 缺少双向衔接讲评')
            if logic:
                need(s['kind']=='seven',label+': 双向衔接字段仅用于七选五')
                for key in ['position','boundary','relation','check']:need(isinstance(logic.get(key),str) and bool(logic[key].strip()),label+': 缺少衔接说明 '+key)
                for side in ['before','after','parallels']:
                    if side!='parallels':need(isinstance(logic.get(side),list),label+': 缺少 '+side+' 数组；无该侧时用空数组并说明边界')
                    for row in logic.get(side,[]):
                        exact(row,label+' '+side);need(bool(row.get('note')),label+': 线索未说明作用')
                need(bool(logic.get('before') or logic.get('after')),label+': 两侧不能都没有原文证据')
                checks=logic.get('option_checks',{})
                need(set(checks)==set(q.get('options',{})) and all(isinstance(v,str) and v.strip() for v in checks.values()),label+': 候选项辨析未覆盖全部选项')
                for sig in logic.get('signals',[]):
                    need(('paragraph_id' in sig)!=('option' in sig),label+': 标志词须定位原文或选项之一')
                    source=pars.get(sig.get('paragraph_id'),'') if 'paragraph_id' in sig else q.get('options',{}).get(sig.get('option'),'')
                    need(bool(sig.get('text')) and sig['text'] in source,label+': 标志词未逐字出现在指定出处')
                    need(sig.get('category') in {'contrast','cause','addition','example','restate','time','summary','concession','condition','stance','cohesion'},label+': 逻辑词分类无效')
                    need(bool(sig.get('note')) and bool(sig.get('scope')),label+': 标志词需解释实际作用及范围')
                counts['seven_logic_cards']+=1
            need(bool(t.get('type')) and bool(t.get('summary')),label+': 题型或精简解析为空')
            need(isinstance(t.get('abilities'),list) and bool(t['abilities']) and all(isinstance(x,str) and x.strip() for x in t['abilities']),label+': 能力标签为空')
            kw=t.get('keywords',[]);kr=[]
            for k in kw:
                need(isinstance(k,str) and k in q.get('stem','') and bool(k),label+': 关键词必须原样出现在题干')
                if isinstance(k,str) and k:
                    a=q.get('stem','').find(k);b=a+len(k);need(not any(a<y and b>x for x,y in kr),label+': 题干关键词范围重叠');kr.append((a,b))
            if 'keyword_evidence' in t:
                ix=t['keyword_evidence'];need(isinstance(ix,list) and len(ix)==len(kw),label+': 关键词证据映射长度不符')
                need(all(isinstance(i,int) and 0<=i<len(q.get('evidence',[])) for i in ix),label+': 关键词证据索引越界')
            need(bool(t.get('comparison')),label+': 缺少原文对照表')
            for row in t.get('comparison',[]):
                exact(row,label+'对照');need(bool(row.get('expression')) and bool(row.get('meaning')),label+': 对照表缺少表达或关系说明');counts['comparisons']+=1
            if s['kind']=='reading':need(bool(kw),label+': 阅读题缺少可点击题干关键词')
            if s['kind']=='seven':need(bool(t.get('label')),label+': 七选五缺少中文关系提示')
            if s['kind']=='cloze':
                for k in ['glosses','option_reasons']:
                    need(isinstance(t.get(k),dict) and set(t[k])==set(q.get('options',{})) and all(isinstance(v,str) and v.strip() for v in t[k].values()),label+': '+k+' 未完整覆盖选项')
    if errors:raise ValueError('教学增强校验未通过：\n'+'\n'.join(errors))
    return {'status':'passed' if enhanced else 'legacy','counts':counts,'reading_maps':reading_maps,'scope':'验证字段和文本锚点，不证明教学判断或答案唯一性。'}

if __name__=='__main__':
    print(json.dumps(audit_teaching(json.loads(Path(sys.argv[1]).read_text(encoding='utf8'))),ensure_ascii=False,indent=2))
