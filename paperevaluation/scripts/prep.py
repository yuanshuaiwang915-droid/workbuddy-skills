import sys, re
from bs4 import BeautifulSoup, NavigableString, Tag

INLINE = {'b','strong','i','em','u','span','a','code','br','sup','sub','small','mark','font','q','abbr'}

def fix_divs(soup):
    # 把 div 里的直排文本/行内标签打包成 <p class="nf">
    for div in soup.find_all('div'):
        if div.find(['p','table','ul','ol','h1','h2','h3','h4','h5','h6']):
            continue  # 含块级子元素的 div 交给 walk 递归
        buf = []
        def flush():
            if not buf: return
            p = soup.new_tag('p', attrs={'class':'nf'})
            for n in buf:
                n.extract()
                p.append(n if isinstance(n, Tag) else NavigableString(str(n)))
            div.append(p)
            buf.clear()
        for child in list(div.children):
            if isinstance(child, Tag) and child.name in INLINE:
                buf.append(child)
            elif isinstance(child, NavigableString) and child.strip():
                buf.append(child)
            elif isinstance(child, NavigableString):
                # 纯空白：保留在 buf 里当作分隔
                if buf: buf.append(child)
            else:
                flush()
        flush()
    return soup

def audit(soup):
    BLOCKS = {'h1','h2','h3','h4','h5','h6','p','table','blockquote','ul','ol','hr','td','th','li','body','html'}
    bad = [n for n in soup.find_all(string=True) if n.strip() and
           not any(isinstance(a, Tag) and a.name in BLOCKS for a in n.parents)]
    return bad

for f in sys.argv[1:]:
    s = open(f, encoding='utf-8').read()
    s = re.sub(r'\s+data-page-node-id="[^"]*"', '', s)
    soup = BeautifulSoup(s, 'html.parser')
    fix_divs(soup)
    bad = audit(soup)
    out = f.replace('.html', '_prep.html')
    open(out, 'w', encoding='utf-8').write(str(soup))
    print(f, '->', out, '| 孤儿文本节点:', len(bad), [str(b)[:30] for b in bad[:3]])
