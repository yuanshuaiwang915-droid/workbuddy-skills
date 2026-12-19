"""Merge bundled definitions and collect source-word coverage without network calls."""
from pathlib import Path
import gzip,json,re,unicodedata

WORD=re.compile(r"[A-Za-z]+(?:['’‘ʼ\-‐‑][A-Za-z]+)*")
FORM_TYPES={'p','d','i','3','r','t','s'}

def normalize(text):
    return ' '.join(unicodedata.normalize('NFKC',str(text)).lower().translate(str.maketrans({'’':"'",'‘':"'",'ʼ':"'",'‐':'-','‑':'-'})).split())

def forms(entry):
    for pair in entry.get('exchange','').split('/'):
        kind,sep,value=pair.partition(':')
        if sep and kind in FORM_TYPES:
            for form in value.split(','):
                if form.strip():yield normalize(form)

def course_texts(data):
    for section in data.get('sections',[]):
        for p in section.get('paragraphs',[]):yield p.get('text','')
        for q in section.get('questions',[]):
            yield q.get('stem','')
            options=q.get('options',{})
            for v in (options.values() if isinstance(options,dict) else options):
                yield v if isinstance(v,str) else v.get('text','')
            if isinstance(q.get('answer'),str) and len(q['answer'])>10:yield q['answer']
        for field in ['shared_options','options']:
            values=section.get(field,{})
            for v in (values.values() if isinstance(values,dict) else values):
                yield v if isinstance(v,str) else v.get('text','')
        yield section.get('teacher_model','')

def compile_dictionary(data,assets):
    """Existing lesson entries win; never replace curated section meanings."""
    assets=Path(assets)
    dictionary=json.loads((assets/'offline-dictionary.json').read_text('utf8'))
    dictionary.update({normalize(k):v for k,v in data.get('dictionary',{}).items() if v.get('meaning','').strip()})
    before=len(dictionary)
    texts=list(course_texts(data))
    tokens={normalize(w) for text in texts for w in WORD.findall(text)}
    needed=set(tokens)
    for word in list(needed):
        if word.endswith("'s"):needed.add(word[:-2])
        if '-' in word:needed.update(word.split('-'));needed.add(word.replace('-',' '))
    for section in data.get('sections',[]):
        for field in ['teaching_marks','quick_words','vocabulary']:
            for row in section.get(field,[]):
                value=normalize(row.get('word',row.get('quote','')))
                if value and len(value)<=100:needed.add(value)
    catalogue=assets/'dictionary-catalog.jsonl.gz'
    if not catalogue.is_file():raise FileNotFoundError('完整Skill缺少 assets/dictionary-catalog.jsonl.gz，请重新提供完整包。')
    # Stream the large preparation catalogue. The browser receives only the common
    # dictionary plus entries used by this exam, not the whole catalogue.
    with gzip.open(catalogue,'rt',encoding='utf8') as handle:
        for line in handle:
            word,phonetic,meaning,exchange=json.loads(line)
            current=dictionary.get(word)
            if current is not None:
                # 已有条目保留自己的释义，只在音标为空时补一个，避免课件音标大片空白
                if phonetic and not current.get('phonetic'):current['phonetic']=phonetic
                continue
            entry={'phonetic':phonetic,'meaning':meaning,'exchange':exchange,'source':'ECDICT · 离线释义'}
            if word in needed or any(form in needed for form in forms(entry)):
                dictionary[word]=entry
    # All form maps are backed by the dictionary's recorded exchange field.
    index={}
    for lemma,entry in dictionary.items():
        for form in forms(entry):index.setdefault(form,set()).add(lemma)
    def resolved(word):
        if word in dictionary:return 'exact'
        if word in index:return 'registered_form'
        if word.endswith("'s") and (word[:-2] in dictionary or word[:-2] in index):return 'apostrophe_s_base'
        return None
    missing=sorted(w for w in tokens if not resolved(w))
    report={'status':'coverage_measured','token_count':len(tokens),'resolved_count':len(tokens)-len(missing),'unresolved_count':len(missing),'unresolved':missing,'entry_count':len(dictionary),'course_entries_added':len(dictionary)-before,'note':'统计原文、题干、选项及参考范文的不同词形。专名、新词、临时组合词可能未收录；命中不代表已核准本篇词义。'}
    data['dictionary']=dictionary
    data['dictionary_release']='2026-09-19-coverage.1'
    return report
