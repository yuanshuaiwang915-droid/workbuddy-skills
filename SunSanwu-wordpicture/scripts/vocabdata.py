# -*- coding: utf-8 -*-
"""词库统一入口：技能包里不再放 Excel / Word 源表，全部收进 assets/sources/vocab.db。

为什么改
  · 源表（课标词表、增补词表、整词解说、高阶词典、口袋书）是这个技能最值钱的东西，
    以 .xlsx / .docx 摆在包里，随手一转发就流出去了。现在压成一个 SQLite 单文件，
    逐条 zlib，双击打不开、也看不出是哪张表，外传风险降到最低。
  · 顺带提速：openpyxl 每次要扫 15MB 表格（三份表合计 30MB+，一次 8–30 秒），
    改成按词查库后是毫秒级。

运行期只用标准库（sqlite3 / zlib / json），不需要 openpyxl、python-docx。
如果外部还留着旧源表，传 legacy=<路径> 仍按 xlsx / docx 读（那时才需要那两个包）。

对外接口
  pack_ok()                 词库在不在
  stats()                   各表条数（doctor 用）
  list_3100(legacy=None)    [(序号, 词, 真题派生, 其它派生)]
  list_ext(legacy=None)     [(序号, 词, 来源)]
  set_3100(legacy=None)     小写词集合（判超纲用，已去星号）
  pocket_all(docx=None)     {词头: 词条dict}（口袋书）
  notes(words, legacy=None) {词: {'def','note'}}
  dict_words(words, legacy=None) {词: 词典全词性记录}
"""
import json
import os
import re
import sqlite3
import zlib

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
SRC = os.path.join(ROOT, 'assets', 'sources')
DB = os.path.join(SRC, 'vocab.db')
LEGACY = {
    '3100': os.path.join(SRC, '课标词汇3100_含派生词.xlsx'),
    'ext': os.path.join(SRC, '课标增补词汇.xlsx'),
    'note': os.path.join(SRC, '整词解说vocabulary.xlsx'),
    'dict': os.path.join(SRC, '高阶英汉词典35.xlsx'),
    'pocket': os.path.join(SRC, '口袋书3098_短语版.docx'),
}
EXT_SHEET = '去重版（来源合并）'
POS_RE = re.compile(r'\b(n|vt|vi|v|adj|adv|prep|conj|pron|art|num|int|aux)\.')
POS_SET = {'n.', 'vt.', 'vi.', 'v.', 'adj.', 'adv.', 'prep.', 'conj.', 'pron.',
           'art.', 'num.', 'int.', 'aux.', 'abbr.', 'det.'}
IPA_MAP = {'\u2032': '\u02c8', '\u01dd': '\u0259', '\u2a1c': '\u0283',
           '\ue649': '\u0252', 'I': '\u026a', '\u0261': 'g'}

_C = None
_CACHE = {}


# ---------------------------------------------------------------- 基础清洗
def clean(t):
    t = (t or '').replace('\u3000', ' ')
    t = re.sub(r'[ \t\u00a0]+', ' ', t)
    t = re.sub(r'\s*\n\s*', ' ', t)
    return t.strip()


def clean_note(t):
    """整词解说专用：保留全角空格（原文用它分隔语段），只折叠普通空白"""
    t = (t or '').replace('\u3000', '\uF8FF')
    t = re.sub(r'\s+', ' ', t).strip()
    return t.replace('\uF8FF', '\u3000')


def fix_ipa(s):
    """高阶词典是旧式转写（Symbol 字体替换），换成标准 IPA；识别不了就退原文"""
    t = ''.join(IPA_MAP.get(ch, ch) for ch in s)
    return '' if any(0xE000 <= ord(c) <= 0xF8FF for c in t) else t


# ---------------------------------------------------------------- 词库连接
def pack_ok():
    return os.path.exists(DB)


def _conn():
    global _C
    if _C is None:
        if not os.path.exists(DB):
            raise SystemExit(
                '找不到词库：%s\n'
                '技能包必须带 assets/sources/vocab.db（由 scripts/build_pack.py 从源表生成）。' % DB)
        _C = sqlite3.connect('file:%s?mode=ro' % DB, uri=True)
    return _C


def _blob(tbl, key):
    r = _conn().execute('SELECT blob FROM %s WHERE k=?' % tbl, (key,)).fetchone()
    return json.loads(zlib.decompress(r[0]).decode('utf8')) if r else None


def stats():
    if not pack_ok():
        return {}
    c = _conn()
    out = {}
    for t in ('w3100', 'ext', 'pocket', 'note', 'dic'):
        out[t] = c.execute('SELECT COUNT(*) FROM %s' % t).fetchone()[0]
    return out


# ---------------------------------------------------------------- 运行期读取
def list_3100(legacy=None):
    """[(序号, 词, 真题派生, 其它派生)]，词已去星号"""
    if legacy:
        return _read_3100_xlsx(legacy)
    if 'w3100' not in _CACHE:
        rows = _conn().execute('SELECT seq, w, a, b FROM w3100 ORDER BY seq').fetchall()
        _CACHE['w3100'] = [(s, w, a or '', b or '') for s, w, a, b in rows]
    return _CACHE['w3100']


def list_ext(legacy=None):
    """[(序号, 词, 来源)]，只用去重版"""
    if legacy:
        return _read_ext_xlsx(legacy)
    if 'ext' not in _CACHE:
        _CACHE['ext'] = _conn().execute('SELECT seq, w, src FROM ext ORDER BY seq').fetchall()
    return _CACHE['ext']


def set_3100(legacy=None):
    if legacy:
        return {w.lower() for _, w, _, _ in _read_3100_xlsx(legacy)}
    if 'set3100' not in _CACHE:
        _CACHE['set3100'] = {w.lower() for _, w, _, _ in list_3100()}
    return _CACHE['set3100']


def pocket_all(docx=None):
    """{词头: 词条}；docx 给了就现读（需要 python-docx）"""
    if docx:
        return parse_pocket_docx(docx)
    if 'pocket' not in _CACHE:
        rows = _conn().execute('SELECT k, blob FROM pocket').fetchall()
        _CACHE['pocket'] = {k: json.loads(zlib.decompress(b).decode('utf8')) for k, b in rows}
    return _CACHE['pocket']


def notes(words, legacy=None):
    """{词: {'def','note'}}，只取命中的"""
    wanted = {w.strip().lower() for w in words}
    if legacy:
        return _read_notes_xlsx(legacy, wanted)
    out = {}
    c = _conn()
    for w in wanted:
        rec = _blob('note', w)
        if rec:
            out[w] = rec
    return out


def dict_words(words, legacy=None, raw_ipa=False):
    """{词: {w,ipa,pos[],senses[],phrases[],ders[],notes[]}}，只取命中的"""
    wanted = {w.strip().lower() for w in words}
    if legacy:
        return _read_dict_xlsx(legacy, wanted, raw_ipa=raw_ipa)
    out = {}
    for w in wanted:
        rec = _blob('dic', w)
        if rec:
            if raw_ipa:
                rec = dict(rec, ipa=rec.get('ipa_raw') or rec['ipa'])
            rec.pop('ipa_raw', None)
            out[w] = rec
    return out


# ---------------------------------------------------------------- 旧源表读取（可选）
def _read_3100_xlsx(path):
    import openpyxl
    wb = openpyxl.load_workbook(path, read_only=True, data_only=True)
    ws = wb[wb.sheetnames[0]]
    out = []
    for row in ws.iter_rows(min_row=2, values_only=True):
        if not row or len(row) < 2 or not row[1]:
            continue
        try:
            seq = int(str(row[0]).strip())
        except (TypeError, ValueError):
            seq = None
        out.append((seq, str(row[1]).strip().rstrip('*'),
                    clean(str(row[2] or '')), clean(str(row[3] or ''))))
    wb.close()
    return out


def _read_ext_xlsx(path):
    import openpyxl
    wb = openpyxl.load_workbook(path, read_only=True, data_only=True)
    ws = wb[EXT_SHEET] if EXT_SHEET in wb.sheetnames else wb[wb.sheetnames[0]]
    out = []
    for row in ws.iter_rows(min_row=2, values_only=True):
        if not row or len(row) < 2 or not row[1]:
            continue
        try:
            seq = int(str(row[0]).strip())
        except (TypeError, ValueError):
            seq = None
        out.append((seq, str(row[1]).strip(), str(row[2] or '').strip()))
    wb.close()
    return out


def _read_notes_xlsx(path, wanted):
    import openpyxl
    out, cur = {}, None
    wb = openpyxl.load_workbook(path, read_only=True, data_only=True)
    ws = wb[wb.sheetnames[0]]
    for row in ws.iter_rows(min_row=2, values_only=True):
        w = row[1]
        if w:
            cur = str(w).strip().lower()
        if not cur or (wanted is not None and cur not in wanted):
            continue
        rec = out.setdefault(cur, {'def': '', 'note': ''})
        if not rec['def'] and len(row) > 3 and row[3]:
            rec['def'] = clean(str(row[3]))
        if not rec['note'] and len(row) > 8 and row[8]:
            rec['note'] = clean_note(str(row[8]))
    wb.close()
    return out


def _read_dict_xlsx(path, wanted=None, raw_ipa=False):
    """词条 / 词性 都是向下填充语义；wanted=None 表示全收（建库用）"""
    import openpyxl
    out = {}
    wb = openpyxl.load_workbook(path, read_only=True, data_only=True)
    ws = wb[wb.sheetnames[0]]
    cur = cur_pos = None
    for row in ws.iter_rows(min_row=2, values_only=True):
        if len(row) < 10:
            continue
        head, ipa, pos, kind = row[1], row[2], row[3], row[4]
        if head:
            cur = clean(str(head)).lower()
            cur_pos = None
            if cur and cur not in out:
                out[cur] = {'w': cur, 'ipa': '', 'pos': [], 'senses': [],
                            'phrases': [], 'ders': [], 'notes': []}
        if not cur or (wanted is not None and cur not in wanted):
            continue
        rec = out[cur]
        if ipa and not rec['ipa']:
            raw = clean(str(ipa)).strip('/')
            rec['ipa_raw'] = '/' + raw + '/'
            rec['ipa'] = '/' + (raw if raw_ipa else fix_ipa(raw)) + '/'
        kind = clean(str(kind)) if kind else ''
        if pos and clean(str(pos)) in POS_SET:
            cur_pos = clean(str(pos))
            if kind != '派生' and cur_pos not in rec['pos']:
                rec['pos'].append(cur_pos)
        num = clean(str(row[5])) if row[5] else ''
        mid = clean(str(row[6] or ''))
        en = clean(str(row[7] or ''))
        zh = clean(str(row[8] or ''))
        if kind == '义项':
            if en or zh:
                rec['senses'].append({'pos': cur_pos or '', 'num': num, 'en': en, 'zh': zh})
        elif kind == '短语':
            if mid:
                rec['phrases'].append({'en': mid, 'en_def': en, 'zh': zh})
        elif kind == '派生':
            if mid:
                rec['ders'].append({'pos': cur_pos or '', 'w': mid, 'zh': zh})
        elif kind == '辨异':
            if mid:
                rec['notes'].append(mid)
    wb.close()
    return out


def parse_pocket_docx(path):
    """口袋书 docx → {词头: 词条}（建库与 --docx 覆盖共用）"""
    from docx import Document
    d = Document(path)
    out = {}
    for p in d.paragraphs:
        t = p.text.strip()
        if not t or not re.match(r'^\d+\.\s', t):
            continue
        m = re.match(r'^(\d+)\.\s+(.+?)\s+/([^/]+)/\s*(.*)$', t)
        if not m:
            continue
        num, head, ipa, tail = m.groups()
        heads = [h.strip().lower() for h in re.split(r'[,;]', head) if h.strip()]
        entry = {'num': int(num), 'head': head.strip(), 'ipa': '/' + clean(ipa) + '/'}
        body, der_s, phr_s = tail, '', ''
        if '【派生词】' in body:
            body, rest = body.split('【派生词】', 1)
            if '【短语】' in rest:
                der_s, phr_s = rest.split('【短语】', 1)
            else:
                der_s = rest
        elif '【短语】' in body:
            body, phr_s = body.split('【短语】', 1)
        entry['raw_def'] = clean(body)
        entry['pos'] = ' / '.join(dict.fromkeys(x + '.' for x in POS_RE.findall(body))) or ''
        defs = re.split(r'[①②③④⑤⑥⑦⑧⑨⑩]', re.sub(r'^[a-z]+\.\s*', '', body))
        entry['defs'] = [clean(x) for x in defs if clean(x)]
        entry['der'] = [clean(x) for x in re.split(r'\s*\|\s*', der_s) if clean(x)]
        phrases, cur_type = [], None
        for chunk in re.split(r'(\[[a-z]+\.-phrase\])', phr_s):
            chunk = chunk.strip()
            if not chunk:
                continue
            mm = re.match(r'^\[([a-z]+\.-phrase)\]$', chunk)
            if mm:
                cur_type = mm.group(1)
                continue
            for item in re.split(r'\s*[|｜]\s*', chunk):
                item = clean(item).strip('|｜ ')
                if not item:
                    continue
                en, zh = item, ''
                cm = re.search(r'[\u4e00-\u9fff]', item)
                if cm:
                    en, zh = clean(item[:cm.start()]), clean(item[cm.start():])
                phrases.append({'type': cur_type or '', 'en': en, 'zh': zh})
        entry['phrases'] = phrases
        for h in heads:
            out.setdefault(h, entry)
    return out


# ---------------------------------------------------------------- 建库
def build_pack(out=DB, src=None, verbose=True):
    """从旧源表生成 vocab.db。src 可给 dict 覆盖五个路径。"""
    src = dict(LEGACY, **(src or {}))
    for k in ('3100', 'ext', 'note', 'dict', 'pocket'):
        if not os.path.exists(src[k]):
            raise SystemExit('缺源表 %s：%s' % (k, src[k]))
    if os.path.exists(out):
        os.remove(out)
    c = sqlite3.connect(out)
    c.execute('PRAGMA journal_mode=OFF')
    c.execute('PRAGMA synchronous=OFF')
    c.executescript('''
        CREATE TABLE w3100(seq INTEGER PRIMARY KEY, w TEXT, a TEXT, b TEXT);
        CREATE TABLE ext(seq INTEGER PRIMARY KEY, w TEXT, src TEXT);
        CREATE TABLE pocket(k TEXT PRIMARY KEY, blob BLOB);
        CREATE TABLE note(k TEXT PRIMARY KEY, blob BLOB);
        CREATE TABLE dic(k TEXT PRIMARY KEY, blob BLOB);
        CREATE TABLE meta(k TEXT PRIMARY KEY, v TEXT);
    ''')

    def z(o):
        return zlib.compress(json.dumps(o, ensure_ascii=False).encode('utf8'), 9)

    rows = _read_3100_xlsx(src['3100'])
    c.executemany('INSERT INTO w3100 VALUES(?,?,?,?)',
                  [(i, w, a, b) for i, (s, w, a, b) in enumerate(rows, 1)])
    n3100 = len(rows)
    if verbose:
        print('  3100 词表  %d 条' % n3100)

    rows = _read_ext_xlsx(src['ext'])
    c.executemany('INSERT INTO ext VALUES(?,?,?)', rows)
    if verbose:
        print('  增补词表  %d 条' % len(rows))

    pk = parse_pocket_docx(src['pocket'])
    c.executemany('INSERT INTO pocket VALUES(?,?)', [(k, z(v)) for k, v in pk.items()])
    if verbose:
        print('  口袋书    %d 个词头' % len(pk))

    # 整词解说：全收
    nt = _read_notes_xlsx(src['note'], None)
    c.executemany('INSERT INTO note VALUES(?,?)', [(k, z(v)) for k, v in nt.items()])
    if verbose:
        print('  整词解说  %d 条' % len(nt))

    dc = _read_dict_xlsx(src['dict'], None)
    c.executemany('INSERT INTO dic VALUES(?,?)', [(k, z(v)) for k, v in dc.items()])
    if verbose:
        print('  高阶词典  %d 个词' % len(dc))

    c.executemany('INSERT INTO meta VALUES(?,?)', [
        ('w3100', str(n3100)), ('note', str(len(nt))), ('dic', str(len(dc))),
        ('pocket', str(len(pk))), ('built', __import__('datetime').datetime.now().isoformat(timespec='seconds')),
    ])
    c.commit()
    c.execute('VACUUM')
    c.close()
    if verbose:
        print('  → %s  %.1f MB' % (out, os.path.getsize(out) / 1e6))
    return out
