"""Generate synthetic R5 DEV DOCX and independent expected lines."""
import json, sys
from pathlib import Path
from docx import Document
from docx.enum.section import WD_SECTION
from docx.oxml import parse_xml
from docx.oxml.ns import qn
from docx.shared import Pt
from xml.sax.saxutils import escape

W="http://schemas.openxmlformats.org/wordprocessingml/2006/main"
M="http://schemas.openxmlformats.org/officeDocument/2006/math"
V="urn:schemas-microsoft-com:vml"

root=Path(sys.argv[1]); root.mkdir(parents=False, exist_ok=False)
for key,font in (("free","JetBrains Mono"),("windows","Arial")):
    d=Document()
    d.core_properties.title="Gon PDF R5 synthetic DEV"
    d.styles["Normal"].font.name=font
    d.styles["Normal"].font.size=Pt(11)
    d.styles["List Bullet"].font.name=font
    d.styles["List Bullet"].font.size=Pt(11)
    def add(s,style=None):
        p=d.add_paragraph(s,style)
        for r in p.runs: r.font.name=font
        return p
    add("D01 Đo độ dài ở vườn trường.")
    add("D02 office offline: fi fl; 6,25 m.")
    add("D03 Bình hứng nước.", "List Bullet")
    add("D04 Thước có vạch chia.", "List Bullet")
    t=d.add_table(rows=2,cols=2)
    t.style="Table Grid"
    for row,vals in zip(t.rows,[("D05 Mẫu","D06 Giá trị"),("D07 Dây đỏ","D08 17,2 cm")]):
        for cell,s in zip(row.cells,vals):
            cell.text=s
            for r in cell.paragraphs[0].runs: r.font.name=font
    s="D09 Hộp ghi chú màu xanh."
    p=d.add_paragraph()
    p._p.append(parse_xml(f'<w:r xmlns:w="{W}" xmlns:v="{V}"><w:pict><v:rect id="note1" style="width:245pt;height:25pt" fillcolor="#edefff"><v:textbox><w:txbxContent><w:p><w:r><w:rPr><w:rFonts w:ascii="{font}" w:hAnsi="{font}"/></w:rPr><w:t>{escape(s)}</w:t></w:r></w:p></w:txbxContent></v:textbox></v:rect></w:pict></w:r>'))
    p=add("D10 Tỷ số: ")
    p._p.append(parse_xml(f'<m:oMath xmlns:m="{M}"><m:f><m:num><m:r><m:t>7</m:t></m:r></m:num><m:den><m:r><m:t>9</m:t></m:r></m:den></m:f></m:oMath>'))
    d.sections[0].footer.paragraphs[0].add_run("D11 Chân trang mẫu.").font.name=font
    s=d.add_section(WD_SECTION.NEW_PAGE)
    s._sectPr.find(qn("w:cols")).set(qn("w:num"),"2")
    add("D12 Cột trái: Sương sớm.")
    add("D13 Nhiệt kế: 16,8 °C.")
    p=d.add_paragraph()
    p._p.append(parse_xml(f'<w:r xmlns:w="{W}"><w:br w:type="column"/></w:r>'))
    add("D14 Cột phải: Trời quang.")
    add("D15 Điện trở: 32 Ω.")
    d.save(root/f"{key}.docx")
expected=[
    ["D01 Đo độ dài ở vườn trường.","D02 office offline: fi fl; 6,25 m.","D03 Bình hứng nước.","D04 Thước có vạch chia.","D05 Mẫu","D06 Giá trị","D07 Dây đỏ","D08 17,2 cm","D09 Hộp ghi chú màu xanh.","D10 Tỷ số:","D11 Chân trang mẫu."],
    ["D12 Cột trái: Sương sớm.","D13 Nhiệt kế: 16,8 °C.","D14 Cột phải: Trời quang.","D15 Điện trở: 32 Ω.","D11 Chân trang mẫu."],
]
(root/"expected.json").write_text(json.dumps(expected,ensure_ascii=False,indent=2),encoding="utf-8")
