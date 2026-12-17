"""A six-shape Word DEV contrast, separate from the frozen R6 corpus."""
import argparse
import json
from pathlib import Path
from docx import Document
from docx.oxml import parse_xml
from docx.shared import Pt

M='http://schemas.openxmlformats.org/officeDocument/2006/math'
def g(t):return f'<m:r><m:t>{t}</m:t></m:r>'
def e(tag,v):return f'<m:{tag}>{v}</m:{tag}>'
def f(n,d):return e('f',e('num',n)+e('den',d))
def s(base,sym,script):return e('sSup' if sym=='sup' else 'sSub',e('e',base)+e(sym,script))
SAMPLES=[
    (f(g(36),g(41)),r'\frac{36}{41}'),
    (g(7)+f(g(4),g(53)),r'7\frac{4}{53}'),
    (f(f(g(6),g(11)),g(17)),r'\frac{\frac{6}{11}}{17}'),
    (s(g('z'),'sup',g(7)),r'z^{7}'),
    (s(g('z'),'sub',g(15)),r'z_{15}'),
    ('<m:rad><m:radPr><m:degHide m:val="1"/></m:radPr><m:deg/>'+e('e',g(85))+'</m:rad>',None),
]
def author(dst):
    dst.mkdir()
    doc=Document()
    h=doc.add_paragraph('Kiểm chứng bố cục: đối chứng DEV được soạn riêng.')
    h.runs[0].font.name='Times New Roman'
    for i,(math,_) in enumerate(SAMPLES):
        p=doc.add_paragraph()
        p.paragraph_format.line_spacing=Pt(66)
        run=p.add_run('Minh họa ' if i==1 else '')
        run.font.name='Times New Roman'
        p._p.append(parse_xml(f'<m:oMath xmlns:m="{M}">{math}</m:oMath>'))
    doc.save(dst/'geometry-dev.docx')
    (dst/'source-labels.json').write_text(json.dumps([v for _,v in SAMPLES])+'\n',encoding='utf8')
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('dest',type=Path)
    author(p.parse_args().dest)
