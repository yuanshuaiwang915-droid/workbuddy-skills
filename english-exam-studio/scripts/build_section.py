"""Build one independently scoped lesson without overwriting the complete lesson."""
import argparse,copy,hashlib,json,os,re
from pathlib import Path
from build import build
from audio_wiring import wire_audio,bundle_dir
from lesson_scope import MODES

def read(p):return json.loads(Path(p).read_text(encoding='utf8'))
def write(p,d):Path(p).write_text(json.dumps(d,ensure_ascii=False,indent=2),encoding='utf8')
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def relative(value,old,new):
    if not value or re.match(r'^[a-zA-Z]+://',value):return value
    target=(old/value).resolve()
    try:return Path(os.path.relpath(target,new)).as_posix()
    except ValueError:return target.as_posix()  # Windows sources and work can be on different drives.

def prepare(src,ledger,work,mode,answer_key=None,audio_bundle=None):
    src=Path(src).resolve();ledger=Path(ledger).resolve();work=Path(work).resolve()
    if mode not in MODES:raise ValueError('未知专项')
    if work==src.parent or work==ledger.parent:raise ValueError('工作目录须另建，不能覆盖原始数据或原件台账。')
    label,kinds=MODES[mode];d=read(src);l=read(ledger)
    if 'listening' not in kinds:
        l['sources']=[s for s in l.get('sources',[]) if s.get('role') not in {'audio','asr_transcript'}]
    if not l.get('sources'):raise ValueError('请先独立读取原件并建立来源台账。')
    for source in l['sources']:
        original=ledger.parent/source['path']
        if not original.is_file() or sha(original)!=source.get('sha256'):raise ValueError('原件缺失或指纹不符：'+source['path'])
    # Derive both subsets separately. A missing requested passage cannot silently disappear.
    selected=[s for s in d['sections'] if s.get('kind') in kinds]
    expected=[s for s in l['sections'] if s.get('kind') in kinds]
    if not expected:raise ValueError('原件台账中没有'+label+'；不能虚构示例补足。')
    if [(s['id'],s['kind']) for s in selected]!=[(s['id'],s['kind']) for s in expected]:raise ValueError('专项章节与独立台账不一致；请检查漏篇、误分题型或顺序。')
    original_title=d['title'];d['sections']=copy.deepcopy(selected)
    if 'listening' in kinds:wire_audio(d,src.parent,bundle_dir(src.parent,audio_bundle))
    else:d.pop('full_audio',None)
    d['parent_title']=original_title;d['title']=original_title+' · '+label+'专项';d.pop('session_compatible_titles',None)
    qids=[str(q['id']) for s in selected for q in s['questions']];d['expected_question_ids']=qids
    d['section_profile']={'id':mode,'label':label,'kinds':kinds,'section_count':len(selected),'count_policy':'按原件实际篇数，不固定篇数或题号'}
    if 'transfer_groups' in d:
        for g in d['transfer_groups']:g['question_ids']=[str(i) for i in g['question_ids'] if str(i) in qids]
        d['transfer_groups']=[g for g in d['transfer_groups'] if g['question_ids']]
    if 'transfer_bank' in d:d['transfer_bank']=[t for t in d['transfer_bank'] if not t.get('related') or set(map(str,t['related']))&set(qids)]
    for key in ['vocabulary_reference','dictionary_release']:d.pop(key,None)
    if d.get('full_audio'):d['full_audio']=relative(d['full_audio'],src.parent,work)
    for s in d['sections']:
        if s.get('audio'):s['audio']=relative(s['audio'],src.parent,work)
        if s.get('origin',{}).get('page_image'):s['origin']['page_image']=relative(s['origin']['page_image'],src.parent,work)
        if s.get('audio_alignment',{}).get('transcript_file'):s['audio_alignment']['transcript_file']=relative(s['audio_alignment']['transcript_file'],src.parent,work)
        for q in s['questions']:
            if q.get('audio'):q['audio']=relative(q['audio'],src.parent,work)
        for p in s['paragraphs']:
            if p.get('image'):p['image']=relative(p['image'],src.parent,work)
    subledger=copy.deepcopy(l);subledger['sections']=copy.deepcopy(expected)
    for source in subledger['sources']:source['path']=relative(source['path'],ledger.parent,work)
    subledger['subset_provenance']={'parent_ledger_sha256':sha(ledger),'selected_section_ids':[s['id'] for s in expected],'method':'按已存在的独立原件台账筛选；未从成品反向创建台账'}
    work.mkdir(parents=True,exist_ok=True);write(work/'exam.json',d);write(work/'source-ledger.json',subledger)
    key=None
    if answer_key:
        key=work/'answers.json';a=read(answer_key)
        if 'answers' in a:a['answers']={k:v for k,v in a['answers'].items() if str(k) in qids}
        else:a={k:v for k,v in a.items() if str(k) in qids}
        write(key,a)
    report={'mode':mode,'label':label,'parent_exam_sha256':sha(src),'parent_ledger_sha256':sha(ledger),'section_ids':[s['id'] for s in selected],'counts':{k:sum(s['kind']==k for s in selected) for k in kinds},'question_ids':qids,'question_count':len(qids),'note':'保留原件顺序和题号；不限定阅读或七选五篇数。'}
    write(work/'分项识别核对.json',report)
    return work/'exam.json',work/'source-ledger.json',key,report

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('input');p.add_argument('output');p.add_argument('--source-ledger',required=True);p.add_argument('--answer-key');p.add_argument('--work',required=True);p.add_argument('--mode',choices=MODES);p.add_argument('--audio-bundle');a=p.parse_args()
    scope=Path(__file__).resolve().parents[1]/'assets/section-profile.json'
    locked=read(scope) if scope.exists() else None
    mode=a.mode or (locked['id'] if locked else None)
    if not mode:p.error('整卷Skill请显式给出--mode；专项Skill自动使用自身范围。')
    if locked and not set(MODES[mode][1]).issubset(set(locked['kinds'])):p.error('专项Skill不能切换到范围以外的题型。')
    output=Path(a.output).resolve()
    if output==Path(a.input).resolve().parent or (output/'index.html').exists():p.error('输出请使用新的文件夹；保留原成品。')
    exam,ledger,key,report=prepare(a.input,a.source_ledger,a.work,mode,a.answer_key,a.audio_bundle)
    build(exam,output,ledger,answer_key=key)
    write(output/'分项识别核对.json',report)
