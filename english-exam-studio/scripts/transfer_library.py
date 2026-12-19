"""Build a compact 1-4-paper transfer bank from independently source-checked data."""
import argparse,json,hashlib,copy,re
from pathlib import Path
TYPES={'reading.detail','reading.common','reading.reference','reading.word','reading.example','reading.purpose','reading.attitude','reading.main','reading.inference','seven.cohesion','cloze.context','grammar.tense','grammar.nonfinite','grammar.wordform','grammar.function','listening.detail','writing.application','writing.continuation'}
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def norm(x):return re.sub(r'\s+',' ',str(x)).strip()
def answers(x):return sorted(norm(v) for v in (x if isinstance(x,list) else [x]))
def package_paper(exam_path,ledger_path):
    ep=Path(exam_path);lp=Path(ledger_path);d=json.loads(ep.read_text(encoding='utf8'));ledger=json.loads(lp.read_text(encoding='utf8'))
    def require(ok,msg):
        if not ok:raise ValueError(ep.name+': '+msg)
    require(d.get('title') and d.get('sections'),'需要卷名和章节')
    require(ledger.get('sources'),'缺少原件来源；台账必须先独立读取原卷建立')
    for source in ledger['sources']:
        p=lp.parent/source['path'];require(p.is_file() and sha(p)==source.get('sha256'),'原件缺失或SHA256不一致：'+source['path'])
    require([s['id'] for s in d['sections']]==[s['id'] for s in ledger['sections']],'章节顺序或覆盖与台账不一致')
    out={'title':d['title'],'source_note':d.get('subtitle','') or '用户提供原卷与答案整理；内部来源标记不等于考试机构认证。','sections':[]};pending=[];ids=set()
    for s,ls in zip(d['sections'],ledger['sections']):
        require(s['kind']==ls['kind'],'题型与原卷不同')
        require([norm(p['text']) for p in s['paragraphs']]==[norm(p['text']) for p in ls['paragraphs']],'原文段落与台账不一致：'+s['id'])
        require([str(q['id']) for q in s['questions']]==[str(q['id']) for q in ls['questions']],'题号与台账不一致：'+s['id'])
        pmap={p['id']:p['text'] for p in s['paragraphs']};section={k:copy.deepcopy(s[k]) for k in ['id','kind','title','paragraphs']};section['paragraphs']=[{k:p[k] for k in ['id','text','role'] if k in p} for p in section['paragraphs']];section['questions']=[]
        for q,lq in zip(s['questions'],ls['questions']):
            qid=str(q['id']);require(qid not in ids,'同套试卷题号重复：'+qid);ids.add(qid)
            require(norm(q['stem'])==norm(lq['stem']),'题干不同：'+qid)
            opts=q.get('options',{});require({k:norm(v) for k,v in opts.items()}=={k:norm(v) for k,v in lq.get('options',{}).items()},'选项不同：'+qid)
            require(q.get('transfer_type') in TYPES,'请逐题核对transfer_type：'+qid)
            require(isinstance(q.get('transfer_tags'),list) and all(isinstance(x,str) and x.strip() for x in q['transfer_tags']),'transfer_tags需为标签数组：'+qid)
            status=q.get('answer_status','unresolved');answer=q.get('answer','')
            require(status in ['official','provided','inferred','unresolved'],'未知答案状态：'+qid)
            require(q['transfer_type'].split('.')[0]==s['kind'],'迁移题型与章节类型不符：'+qid)
            if status in ['official','provided']:
                require('answer' in lq and answers(answer)==answers(lq['answer']),'答案与台账不符：'+qid)
                require(lq.get('answer_reference'),'缺少答案位置依据：'+qid)
                require(any(x.get('role')=='answers' for x in ledger['sources']),'已提供答案必须关联答案原件，可与原卷同文件')
            else:pending.append({'question':qid,'status':status,'note':'答案待核或仅为推断'})
            if opts and answer:require(all(a in opts for a in (answer if isinstance(answer,list) else [answer])),'答案不在选项中：'+qid)
            for e in q.get('evidence',[]):require(e.get('quote') and e['quote'] in pmap.get(e.get('paragraph_id'),''),'依据不是原文连续子串：'+qid)
            item={k:copy.deepcopy(q[k]) for k in ['id','stem','options','answer','answer_status','analysis','question_type','transfer_type','transfer_tags','evidence','answer_source'] if k in q};item['id']=qid;item['type_confirmed']=True;item['answer_status']=status;item['answer']=answer
            section['questions'].append(item)
        out['sections'].append(section)
    return out,{'title':out['title'],'questions':len(ids),'source_ledger_sha256':sha(lp),'source_files':[{'role':x['role'],'filename':Path(x['path']).name,'sha256':x['sha256']} for x in ledger['sources']],'pending':pending}
def build_library(exams,ledgers,out):
    if not 1<=len(exams)<=4 or len(exams)!=len(ledgers):raise ValueError('需1—4套试卷，每套对应一个独立原件台账。')
    papers=[];reports=[]
    for e,l in zip(exams,ledgers):p,r=package_paper(e,l);papers.append(p);reports.append(r)
    if len(set(p['title'] for p in papers))!=len(papers):raise ValueError('卷名重复，请补上年份或地区。')
    path=Path(out);path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(json.dumps({'format':'english-exam-transfer-library','version':1,'exams':papers},ensure_ascii=False,indent=2),encoding='utf8')
    report={'status':'source_ledger_consistent','papers':reports,'scope':'仅核对原件指纹、台账一致性与结构；不替代台账抄录准确性和题型判断复核。'}
    path.with_suffix('.audit.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf8');return report
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--exam',nargs='+',required=True);p.add_argument('--ledger',nargs='+',required=True);p.add_argument('--out',required=True);a=p.parse_args()
    print(json.dumps(build_library(a.exam,a.ledger,a.out),ensure_ascii=False,indent=2))
