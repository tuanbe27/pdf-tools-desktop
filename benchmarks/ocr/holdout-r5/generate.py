"""Make matching synthetic Word sources; do not run a PDF text extractor here."""
import json,sys
from pathlib import Path
from xml.sax.saxutils import escape
from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import parse_xml
from docx.oxml.ns import qn
from docx.shared import Pt, Inches
from docx.opc.part import Part
from docx.opc.packuri import PackURI
from docx.opc.constants import RELATIONSHIP_TYPE as RT

X='http://schemas.openxmlformats.org/wordprocessingml/2006/main'
M='http://schemas.openxmlformats.org/officeDocument/2006/math'
V='urn:schemas-microsoft-com:vml'
PAGES=[
('Phòng thí nghiệm của lớp','Đổ 18,4 mL dung dịch vào ống.','Nhiệt kế chỉ 23,7 °C.','ống','18,4 mL'),
('Dọc bờ hồ buổi sớm','Lá bèo dịch sang mép trái.','Mặt nước phản chiếu ánh bạc.','mây','gió'),
('Những phép thử nhỏ','Giữ cốc thẳng khi rót.','Đặt mẫu cạnh đèn bàn.','đỏ','vàng'),
('Góc quan sát thiên văn','Đĩa giấy xoay qua vạch xanh.','Chấm sáng nằm sát đường tròn.','đĩa','chấm'),
('Một vòng dây dẫn','Đổi chiều dòng điện sau ba lượt.','Đồng hồ chỉ 0,35 A.','dây','đồng hồ'),
('Mô hình cửa sông','Dòng nước đục tiến về phía đông.','Tháng chín có hai ngày gió lớn.','đông','tây'),
('Sổ tay đo ma sát','Vật trượt qua dải nỉ mỏng.','Giữ nguyên góc nghiêng.','nỉ','gỗ'),
('Vệt sáng dưới mái hiên','Ô kính phủ một lớp bụi mờ.','Đốm sáng dịch về góc cửa.','kính','cửa'),
]
FORM=[('13','16'),('8','21'),('11','24'),('5','18'),('17','29'),('12','31'),('19','34'),('23','37')]
ROOT=Path(sys.argv[1]); ROOT.mkdir(exist_ok=False)

def tag(x): return qn('w:'+x)
def math(p,a,b,display):
 xml=f'<m:oMath xmlns:m="{M}"><m:f><m:num><m:r><m:t>{a}</m:t></m:r></m:num><m:den><m:r><m:t>{b}</m:t></m:r></m:den></m:f></m:oMath>'
 if display: xml=f'<m:oMathPara xmlns:m="{M}">{xml}</m:oMathPara>'
 p._p.append(parse_xml(xml))
def symbol(p,font,value):
 p.add_run()._r.append(parse_xml(f'<w:sym xmlns:w="{X}" w:font="{font}" w:char="{value}"/>'))
def source(group,fonts):
 d=Document(); d.core_properties.title='Gon PDF R5 synthetic blind validation'
 h=d.sections[0].header.paragraphs[0]; h.add_run('Tập quan sát tự soạn').font.name=fonts[0]
 ft=d.sections[0].footer.paragraphs[0]; ft.add_run('Gọn PDF — bản kiểm định R5').font.name=fonts[0]
 footnote=f'<w:footnotes xmlns:w="{X}"><w:footnote w:id="1"><w:p><w:r><w:t>Chú thích: không dùng số liệu thật.</w:t></w:r></w:p></w:footnote></w:footnotes>'
 f=Part(PackURI('/word/footnotes.xml'),'application/vnd.openxmlformats-officedocument.wordprocessingml.footnotes+xml',footnote.encode(),d.part.package)
 d.part.relate_to(f,RT.FOOTNOTES)
 pages=[]
 for i,(title,left,right,extra1,extra2) in enumerate(PAGES):
  sec=d.sections[0] if i==0 else d.add_section(WD_SECTION.NEW_PAGE)
  sec.page_width=Inches(8.5); sec.page_height=Inches(11)
  for prop in ('left_margin','right_margin','top_margin','bottom_margin'): setattr(sec,prop,Inches(1))
  sec._sectPr.find(tag('cols')).set(tag('num'),'2' if i in (1,5) else '1')
  font=fonts[i%len(fonts)]
  labels=[dict(id=f'p{i+1:02}-head',kind='text',text='Tập quan sát tự soạn')]
  def ptext(s,kind='text'):
   p=d.add_paragraph()
   p.paragraph_format.space_after=Pt(8)
   p.paragraph_format.space_before=Pt(0)
   r=p.add_run(s);r.font.name=font;r.font.size=Pt(11)
   if s: labels.append(dict(id=f'p{i+1:02}-{len(labels):02}',kind=kind,text=s))
   return p
  ptext(f'{i+1:02}. {title}')
  ptext(left)
  if i in (1,5):
   br=ptext('');br._p.append(parse_xml(f'<w:r xmlns:w="{X}"><w:br w:type="column"/></w:r>'))
  ptext(right)
  if i==0:
   t=d.add_table(rows=2,cols=2);t.style='Table Grid'
   for row,values in zip(t.rows,[('Mẫu','Số đo'),(extra1,extra2)]):
    for c,s in zip(row.cells,values):
     c.text=s
     for r in c.paragraphs[0].runs:r.font.name=font
     labels.append(dict(id=f'p{i+1:02}-{len(labels):02}',kind='text',text=s))
   pp=ptext('Điều kiện: nhiệt độ ổn định.')
   pp.add_run()._r.append(parse_xml(f'<w:footnoteReference xmlns:w="{X}" w:id="1"/>'))
   labels.append(dict(id=f'p{i+1:02}-note',kind='text',text='Chú thích: không dùng số liệu thật.'))
  if i==2:
   for sf,value,desc in [('Symbol','F0B7','Adobe Symbol bullet'),('Wingdings','F0A8','Wingdings'),(font,'','PUA U+E011')]:
    p=ptext('')
    if value:symbol(p,sf,value)
    else: p.add_run('\uE011').font.name=sf
    words=' Mẫu đánh dấu '+str(len(labels))+'.'
    p.add_run(words).font.name=font
    labels.append(dict(id=f'p{i+1:02}-{len(labels):02}',kind='symbol',symbol=desc,text=words.strip()))
   ptext('1. Quan sát trước khi ghi.')
  if i==3:
   text='Ghi chú trong hộp: chỉ đo ban ngày.'
   p=ptext('')
   p._p.append(parse_xml(f'<w:r xmlns:w="{X}" xmlns:v="{V}"><w:pict><v:rect id="r5-note" style="width:265pt;height:24pt" fillcolor="#edf5ff"><v:textbox><w:txbxContent><w:p><w:r><w:rPr><w:rFonts w:ascii="{font}" w:hAnsi="{font}"/></w:rPr><w:t>{escape(text)}</w:t></w:r></w:p></w:txbxContent></v:textbox></v:rect></w:pict></w:r>'))
   labels.append(dict(id=f'p{i+1:02}-box',kind='text',text=text))
  if i==4:ptext('Ghép chữ: filter, affiche, flux.')
  a,b=FORM[i]
  p=ptext('Tỷ phần bằng ' if i%2 else '')
  math(p,a,b,not(i%2))
  if not i%2:p.alignment=WD_ALIGN_PARAGRAPH.CENTER
  labels.append(dict(id=f'p{i+1:02}-formula',kind='formula',placement='inline' if i%2 else 'display',latex='\\frac{'+a+'}{'+b+'}'))
  labels.append(dict(id=f'p{i+1:02}-foot',kind='text',text='Gọn PDF — bản kiểm định R5'))
  pages.append(dict(page=i+1,body_font=font,columns=2 if i in (1,5) else 1,expected_text_source='text-layer',regions=labels))
 d.save(ROOT/f'{group}.docx')
 return pages

out={'free':source('free',['JetBrains Mono']),'windows':source('windows',['Times New Roman','Arial','Calibri','Cambria'])}
(ROOT/'expected-author.json').write_text(json.dumps(out,indent=2,ensure_ascii=False),encoding='utf8')
