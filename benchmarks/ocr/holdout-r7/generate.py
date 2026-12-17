"""Author three independent synthetic R7 Word documents, without recognition."""
import argparse
import json
from pathlib import Path
from xml.sax.saxutils import escape
from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_TAB_ALIGNMENT
from docx.oxml import parse_xml
from docx.shared import Pt, Inches

M='http://schemas.openxmlformats.org/officeDocument/2006/math'
FONT=['Times New Roman','Arial','Calibri','JetBrains Mono']
DATA={
 'truyen-am': ('Đo truyền âm trong phòng', ('Ống giấy','Màng rung','Tiếng vọng','Khoảng nghe'), (163,167,173,179,181,191,193,197,199,211,223,227)),
 'vuon-truong': ('Đo đạc vườn trường mùa mưa', ('Luống cải','Bờ đất','Mực nước','Diện tích'), (229,233,239,241,251,257,263,269,271,277,281,283)),
 'binh-nhiet': ('Thí nghiệm với bình giữ nhiệt', ('Cốc sứ','Nhiệt độ','Giọt nước','Nắp bình'), (293,307,311,313,317,331,337,347,349,353,359,367)),
}

def atom(text, latex=None):
    return f'<m:r><m:t>{escape(str(text))}</m:t></m:r>', str(text) if latex is None else latex

def series(*parts):
    return ''.join(x[0] for x in parts), ''.join(x[1] for x in parts)

def slot(name, part):
    return f'<m:{name}>{part[0]}</m:{name}>'

def frac(a,b):
    return '<m:f>'+slot('num',a)+slot('den',b)+'</m:f>', r'\frac{'+a[1]+'}{'+b[1]+'}'

def sup(a,b):
    return '<m:sSup>'+slot('e',a)+slot('sup',b)+'</m:sSup>', a[1]+'^{'+b[1]+'}'

def sub(a,b):
    return '<m:sSub>'+slot('e',a)+slot('sub',b)+'</m:sSub>', a[1]+'_{'+b[1]+'}'

def root(a):
    return '<m:rad><m:radPr><m:degHide m:val="1"/></m:radPr><m:deg/>'+slot('e',a)+'</m:rad>', r'\sqrt{'+a[1]+'}'

def vector(a):
    return '<m:acc><m:accPr><m:chr m:val="&#x20d7;"/></m:accPr>'+slot('e',a)+'</m:acc>',r'\vec{'+a[1]+'}'


def group(a):
    return ('<m:d><m:dPr><m:begChr m:val="("/><m:endChr m:val=")"/></m:dPr>'+slot('e',a)+'</m:d>',
            r'\left('+a[1]+r'\right)')

def paired(parts, name):
    return [(xml,latex,name+'-'+str(i+1)) for i,(xml,latex) in enumerate(parts)]

def value(pdf,p):
    a,b,c=map(atom,pdf[p*3:p*3+3])
    x=atom(['R','s','q','t'][p]); n=atom(p+3); one=atom(1)
    plus=atom('+'); minus=atom('−','-'); times=atom('×',r'\times ')
    d=atom(f'{p+11},{b[1]}')
    greek=atom(['λ','θ','φ','μ'][p], ['\\lambda','\\theta','\\phi','\\mu'][p])
    f=frac(a,b)
    pair=[
        paired((sup(group(f),n),frac(sup(a,n),b)),'mu-phan-so')+
        paired((series(minus,sup(x,n)),sup(group(series(minus,x)),n)),'dau-am')+
        [(o,l,None) for o,l in (sub(x,series(n,plus,one)),frac(d,c))],
        paired((root(series(a,plus,x)),series(root(a),plus,x)),'pham-vi-can')+
        paired((sub(x,series(n,plus,one)),series(sub(x,n),plus,one)),'pham-vi-chi-so')+
        [(o,l,None) for o,l in (vector(x),sub(greek,c))],
        paired((series(n,frac(one,c)),series(n,times,frac(one,c))),'hon-so-va-tich')+
        [(o,l,None) for o,l in (series(greek,atom('='),d),frac(c,series(a,plus,b)),
                                sub(x,c),series(atom(0),f))],
        [(o,l,None) for o,l in (series(greek,atom('='),d),frac(frac(a,c),b),
                                sup(x,n),frac(series(a,minus,b),c),vector(x),root(sup(x,n)))],
    ][p]
    return pair


def author(out):
    out.mkdir()
    result={}
    for slug,(title,subjects,numbers) in DATA.items():
        doc=Document()
        doc.core_properties.title=title
        sec=doc.sections[0]
        sec.page_width=Inches(8.5); sec.page_height=Inches(11)
        for name in ('top_margin','bottom_margin','left_margin','right_margin'):
            setattr(sec,name,Inches(1))
        pages=[]
        for i,font in enumerate(FONT):
            page=i+1
            h=doc.add_paragraph()
            h.paragraph_format.page_break_before=i>0
            h.paragraph_format.line_spacing=Pt(30)
            h.paragraph_format.space_before=Pt(0); h.paragraph_format.space_after=Pt(15)
            title_text=f'{title}: {subjects[i]}.'
            run=h.add_run(title_text)
            run.font.name=font; run.font.size=Pt(12)
            labels=[dict(id=f'{slug}-{page}-title',kind='text',text=title_text,window=[65,68,549,112])]
            for j,(xml,latex,pair) in enumerate(value(numbers,i)):
                p=doc.add_paragraph()
                f=p.paragraph_format
                f.line_spacing=Pt(74); f.space_before=Pt(0); f.space_after=Pt(12)
                inline=j in (0,1,4)
                if inline:
                    plain=f'{subjects[i]} ' if j==0 else ('Ghi nhận ' if j==1 else 'Khi xét ')
                    f.tab_stops.add_tab_stop(Pt(140),WD_TAB_ALIGNMENT.RIGHT)
                    f.tab_stops.add_tab_stop(Pt(146),WD_TAB_ALIGNMENT.LEFT)
                    r=p.add_run('\t'+plain+'\t'); r.font.name=font; r.font.size=Pt(11)
                else:
                    p.alignment=WD_ALIGN_PARAGRAPH.CENTER
                p._p.append(parse_xml(f'<m:oMath xmlns:m="{M}">{xml}</m:oMath>'))
                y=117+j*86
                if inline:
                    labels.append(dict(id=f'{slug}-{page}-text-{j}',kind='text',text=plain.strip(),window=[65,y,215,y+74]))
                labels.append(dict(id=f'{slug}-{page}-m{j}',kind='formula',placement='inline' if inline else 'display',
                    latex=latex,control=pair,window=[215 if inline else 65,y,549,y+74]))
            pages.append(dict(page=page,body_font=font,expected_text_source='text-layer',regions=labels))
        doc.save(out/(slug+'.docx'))
        result[slug]=pages
    (out/'expected-author.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf8')

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('dest',type=Path)
    author(p.parse_args().dest)
