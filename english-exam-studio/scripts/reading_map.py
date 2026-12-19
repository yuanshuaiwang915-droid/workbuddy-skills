"""Validate the data that actually renders the close-reading mind map."""
import re
from collections import Counter

def audit_reading_maps(d,profile='full'):
    errors=[];checked=0;nodes=0
    required=profile=='full' and bool(d.get('teaching_edition'))
    for s in d.get('sections',[]):
        if s.get('kind') not in {'reading','seven','cloze','grammar'}:continue
        sid=s['id'];overview=s.get('reading_overview');rows=s.get('paragraph_analysis')
        def need(ok,msg):
            if not ok:errors.append(sid+': '+msg)
        if required or overview or rows:
            need(isinstance(overview,dict),'大意与导图缺少 reading_overview；structure 和顶部 flow 不能替代导图数据')
            for field in ['gist','logic']:
                value=overview.get(field) if isinstance(overview,dict) else None
                need(isinstance(value,str) and bool(value.strip()),'reading_overview 缺少 '+field)
            need(isinstance(rows,list) and bool(rows),'大意与导图缺少 paragraph_analysis 节点')
            pars={p['id'] for p in s.get('paragraphs',[])};seen=set();summaries=[]
            for row in rows if isinstance(rows,list) else []:
                if not isinstance(row,dict):need(False,'导图节点必须为对象');continue
                pid=row.get('paragraph_id');need(pid in pars,'导图节点没有对应原段落');need(pid not in seen,'导图重复使用同一主定位段落');seen.add(pid)
                for field in ['title','summary','link']:
                    value=row.get(field);need(isinstance(value,str) and bool(value.strip()),'导图节点缺少 '+field)
                if isinstance(row.get('summary'),str):summaries.append(row['summary'].strip())
                nodes+=1
            if len(summaries)>1:need(len(set(summaries))==len(summaries),'导图节点重复使用相同大意，须分别概括实际段落')
            checked+=1
        # Catch copied explanations that only replace the section heading.
        normalized=[]
        for row in s.get('structure',[]):
            text=str(row.get('analysis',''));title=str(row.get('title',''))
            if title:text=text.replace(title,'')
            text=re.sub(r'[\W_]+','',text)
            if len(text)>=12:normalized.append(text)
        duplicates=Counter(normalized)
        need(not any(n>=3 for n in duplicates.values()),'篇章结构套用同一解释，仅替换标题；须说明各部分的具体内容和推进作用')
    if errors:raise ValueError('大意与导图校验未通过：\n'+'\n'.join(errors))
    return {'status':'passed','sections':checked,'nodes':nodes,'scope':'检查导图所需字段、节点锚点及明显重复，不替代逐篇语义审阅。'}
