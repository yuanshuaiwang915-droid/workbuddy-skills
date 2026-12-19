"""Attach supplied-list membership to curated words without altering source quotes or definitions."""
import re,unicodedata
STOP=set('a an the of to in on at for and or with as is be it that this my your their'.split())
def reference(term,ref):
 def lookup(value):
  text=unicodedata.normalize('NFKC',value).lower().replace('’',"'");text=' '.join(text.split())
  if text in ref['entries']:return [dict(form=text,lemma=text,lists=ref['entries'][text])]
  return [dict(form=text,lemma=base,lists=ref['entries'][base]) for base in ref.get('inflections',{}).get(text,[]) if base in ref['entries']]
 matches=lookup(term);scope='term' if matches else 'unmatched'
 if not matches:
  tokens=dict.fromkeys(x.lower() for x in re.findall(r"[A-Za-z]+(?:['’-][A-Za-z]+)*",term))
  matches=[row for token in tokens if token not in STOP for row in lookup(token)]
  if matches:scope='components'
 return dict(scope=scope,matches=matches)
def attach_word_references(d):
 ref=d.get('vocabulary_reference');counts={'teaching_marks':0,'quick_words':0,'vocabulary':0};added=0
 if not ref:return {'status':'unavailable','counts':counts}
 for s in d.get('sections',[]):
  # Source highlights also belong in the teacher's vocabulary collection.
  quick=s.setdefault('quick_words',[])
  known={(str(v.get('word','')).casefold(),v.get('paragraph_id') or v.get('source_paragraph')) for v in quick}
  pars={p['id']:p['text'] for p in s.get('paragraphs',[])}
  for mark in s.get('teaching_marks',[]):
   key=(mark.get('quote','').casefold(),mark.get('paragraph_id'))
   if mark.get('kind') not in {'word','phrase'} or key in known:continue
   pattern=r'(?<![A-Za-z])'+re.escape(mark['quote'])+r'(?![A-Za-z])'
   quick.append(dict(word=mark['quote'],meaning=mark['meaning'],paragraph_id=mark['paragraph_id'],note=mark['why'],occurrences=sum(len(re.findall(pattern,p,flags=re.I)) for p in pars.values()),curation_source='source_highlight'))
   known.add(key);added+=1
  for field in counts:
   for row in s.get(field,[]):
    term=row.get('quote') if field=='teaching_marks' else row.get('word')
    if not term:continue
    row['word_reference']=reference(term,ref);counts[field]+=1
 return {'status':'attached','counts':counts,'highlighted_words_added_to_collection':added,'scope':'已选重点词纳入生词整理；词表归属及登记词形还原；短语匹配其组成词，不更改原文或已核语境释义。'}
