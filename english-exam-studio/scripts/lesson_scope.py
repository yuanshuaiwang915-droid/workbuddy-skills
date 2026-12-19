"""Label the actual requested subset without demanding other exam sections."""
MODES={'listening':('听力',['listening']),'reading-seven':('阅读理解＋七选五',['reading','seven']),'reading':('阅读理解',['reading']),'seven':('七选五',['seven']),'cloze':('完形填空',['cloze']),'grammar':('语法填空',['grammar']),'writing':('作文',['writing'])}
ALL_KINDS={'listening','reading','seven','cloze','grammar','writing'}

def apply_scope(data,locked=None):
    actual={s.get('kind') for s in data.get('sections',[])}
    if locked and not actual.issubset(set(locked['kinds'])):
        raise ValueError('本专项只接收'+locked['label']+'；请先按独立原件台账筛选章节。')
    # Existing profiles may describe a broader allowed family (reading + seven).
    # Label by what is actually present, never fabricate missing sections.
    if not actual or actual==ALL_KINDS:
        data.pop('section_profile',None);return
    mode=next((m for m,(_,kinds) in MODES.items() if actual==set(kinds)),None)
    label,kinds=MODES[mode] if mode else ('所选板块',sorted(actual))
    data['section_profile']={'id':mode or 'selected','label':label,'kinds':kinds,'section_count':len(data['sections']),'count_policy':'只校验本次所选内容；按原件实际篇数和题号'}
