"""Build a small PDF testing PDF text geometry, without embedding a font."""
from pathlib import Path

content = br"""BT /T 12 Tf 1 0 0 1 30 150 Tm (Compare) Tj ET
BT /M 12 Tf 1 0 0 1 90 150 Tm (va) Tj ET
BT /T 12 Tf 1 0 0 1 30 110 Tm (Compare) Tj ET
BT /M 12 Tf 1 0 0 1 90 110 Tm (m) Tj ET
BT /M 7 Tf 1 0 0 1 98 105 Tm (2) Tj ET
BT /T 12 Tf 1 0 0 1 30 55 Tm (Keep note) Tj ET
BT /N 12 Tf 1 0 0 1 98 55 Tm (1) Tj ET"""
cmap = br"""/CIDInit /ProcSet findresource begin
12 dict begin begincmap
/CMapName /InlineFixture def /CMapType 2 def
1 begincodespacerange
<00> <FF>
endcodespacerange
4 beginbfchar
<76> <0076>
<61> <20D7>
<6D> <006D>
<32> <0032>
endbfchar
endcmap CMapName currentdict /CMap defineresource pop end end"""
def stream(data):
    return b'<< /Length %d >>\nstream\n'%len(data)+data+b'\nendstream'

objects = [
    b'<< /Type /Catalog /Pages 2 0 R >>',
    b'<< /Type /Pages /Kids [3 0 R] /Count 1 >>',
    b'<< /Type /Page /Parent 2 0 R /MediaBox [0 0 225 200] /Contents 4 0 R /Resources << /Font << /T 5 0 R /M 6 0 R /N 8 0 R >> >> >>',
    stream(content),
    b'<< /Type /Font /Subtype /Type1 /BaseFont /Times-Roman /Encoding /WinAnsiEncoding >>',
    b'<< /Type /Font /Subtype /Type1 /BaseFont /STIXTwoMath /Encoding /WinAnsiEncoding /ToUnicode 7 0 R >>',
    stream(cmap),
    b'<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica /Encoding /WinAnsiEncoding >>',
]
pdf=bytearray(b'%PDF-1.4\n')
offsets=[]
for i,obj in enumerate(objects,1):
    offsets.append(len(pdf))
    pdf.extend(b'%d 0 obj\n'%i+obj+b'\nendobj\n')
xref=len(pdf)
pdf.extend(b'xref\n0 %d\n0000000000 65535 f \n'%(len(objects)+1))
for n in offsets:
    pdf.extend(b'%010d 00000 n \n'%n)
pdf.extend(b'trailer\n<< /Root 1 0 R /Size %d >>\nstartxref\n%d\n%%%%EOF\n'%(len(objects)+1,xref))
Path(__file__).with_name('r7-inline-notation.pdf').write_bytes(pdf)
