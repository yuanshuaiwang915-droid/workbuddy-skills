"""Name the teacher-facing lesson after the supplied exam, with a stable legacy alias."""
import re

def lesson_filename(exam):
    name=str(exam.get('exam_name') or exam.get('title') or '英语试卷').strip()
    # Display variants are not part of the source exam name.
    name=re.split(r'\s+[·|]\s+',name,maxsplit=1)[0]
    name=re.sub(r'[<>:"/\\|?*\x00-\x1f]','_',name).strip(' .')[:90].rstrip(' .') or '英语试卷'
    if re.fullmatch(r'(CON|PRN|AUX|NUL|COM[1-9]|LPT[1-9])',name,re.I):name='试卷_'+name
    scope=str(exam.get('section_profile',{}).get('label') or '整卷')
    scope=re.sub(r'[<>:"/\\|?*\x00-\x1f]','_',scope).strip(' .')[:30] or '整卷'
    return name+'—英语'+scope+'.html'
