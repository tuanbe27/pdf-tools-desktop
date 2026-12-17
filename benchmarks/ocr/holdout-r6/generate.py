"""Author three independent synthetic R6 Word documents, without recognition."""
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
 'quang-hoc': ('Sổ quan sát ánh sáng', ('Độ dài','Chùm sáng','Từ lăng kính','Mặt kính'), (47,59,67,73,79,83,89,97,101,103,107,109)),
 'chuyen-dong': ('Đo chuyển động của xe giấy', ('Vận tốc','Đường thử','Góc nghiêng','Mốc giờ'), (43,53,61,71,113,127,131,137,139,149,151,157)),
 'hinh-hoc': ('Đo chiều dài trên hình vẽ', ('Diện tích','Kích thước','Cạnh bên','Chu vi'), (41,51,63,75,81,91,93,99,111,117,121,123)),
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

def value(pdf,p):
    a,b,c=map(atom,pdf[p*3:p*3+3])
    x=atom('v' if p%2 else 'm')
    f=frac(a,b)
    mixed=series(atom(p+2),frac(atom(p+1),c))
    dec=atom(f'{p+6},{int(b[1])}')
    greek=atom(['α','β','γ','δ'][p], '\\'+['alpha','beta','gamma','delta'][p])
    minus=atom('−','-')
    choices=(f,mixed,frac(frac(a,c),b),sup(x,atom(p+2)),sub(x,b),root(a),
        series(greek,atom('='),dec),vector(x),series(minus,frac(a,c)),sup(frac(b,c),atom(2)),
        series(sub(x,atom(p+3)),atom('='),dec),series(atom(0),frac(a,c)),
        frac(a,series(b,atom('+'),c)),series(minus,dec),sub(greek,c),root(sup(x,b)))
    ids=(
      [0,1,3,2,4,9],
      [13,0,6,1,7,4],
      [8,2,5,10,0,14],
      [12,1,15,6,8,11],
    )[p]
    return [choices[i] for i in ids]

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
            for j,(xml,latex) in enumerate(value(numbers,i)):
                p=doc.add_paragraph()
                f=p.paragraph_format
                f.line_spacing=Pt(74); f.space_before=Pt(0); f.space_after=Pt(12)
                inline=j in (0,1,4)
                if inline:
                    plain=f'{subjects[i]} ' if j==0 else ('Giá trị ' if j==1 else 'So sánh ')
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
                    latex=latex,window=[215 if inline else 65,y,549,y+74]))
            pages.append(dict(page=page,body_font=font,expected_text_source='text-layer',regions=labels))
        doc.save(out/(slug+'.docx'))
        result[slug]=pages
    (out/'expected-author.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf8')

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('dest',type=Path)
    author(p.parse_args().dest)
