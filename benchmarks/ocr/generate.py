"""Generate the local Gọn PDF OCR kit from original exercises. No web calls."""
import argparse
import io
import json
import math
import struct
from hashlib import sha256
from pathlib import Path

from PIL import Image, ImageFilter
from pypdf import PdfReader
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.utils import ImageReader
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen.canvas import Canvas
import pypdfium2 as pdfium

ROOT = Path(__file__).resolve().parent
W, H = A4
FONT = "DejaVuSans"
INK, GRAY, LINE = "#112F39", "#3B5663", "#CBD9DC"
CLEAR_DPI, SCAN_DPI = 216, 108


# Superscripts, subscripts and fraction bars are real typography.
def up(s):
    return ("up", s)


def down(s):
    return ("down", s)


def fraction(numerator, denominator):
    return ("frac", numerator, denominator)


def root(s):
    return ("root", s)


def limit(s):
    return ("lim", s)


def integral(a, b):
    return ("int", a, b)


PAGES = [
    ("M", "TOÁN  •  THCS", "Đại số và hình học", "Phân số, căn thức, số mũ và các dấu so sánh.",
     "#006C60", "#E4F4EB", [
        ("Phân số", "Quy đồng mẫu số rồi tính tổng hai phân số dưới đây.",
         r"\frac{5}{8}+\frac{7}{12}", [fraction("5","8"), " + ", fraction("7","12")]),
        ("Căn bậc hai", "Tính độ dài cạnh huyền của tam giác vuông, biết hai cạnh góc vuông dài 6 cm và 8 cm.",
         r"c=\sqrt{6^{2}+8^{2}}", ["c = ", root(["6", up("2"), " + 8", up("2")])]),
        ("Đa thức", "Thu gọn biểu thức rồi tính giá trị của nó tại x bằng âm ba.",
         r"(x-2)^{2}-x^{2}", ["(x − 2)", up("2"), " − x", up("2")]),
        ("Phương trình", "Tìm nghiệm của phương trình bằng cách phân tích vế trái thành nhân tử.",
         r"x^{2}-5x+6=0", ["x", up("2"), " − 5x + 6 = 0"]),
        ("Bất phương trình", "Liệt kê các số nguyên thỏa mãn cả hai điều kiện sau.",
         r"-2\leq x<3", ["−2 ≤ x < 3"]),
        ("Đường tròn", "Tính diện tích hình tròn có bán kính 3,5 cm. Giữ nguyên số pi trong kết quả.",
         r"S=\pi r^{2}", ["S = πr", up("2")]),
     ]),
    ("P", "VẬT LÍ  •  THPT", "Từ chuyển động đến sóng", "Chỉ số dưới, chữ cái Hy Lạp, đơn vị và dấu phẩy thập phân.",
     "#2A5499", "#EAF0FC", [
        ("Chuyển động", "Một xe đạp khởi hành từ trạng thái nghỉ với gia tốc không đổi. Tính vận tốc sau 6 giây.",
         r"v=v_{0}+at,\quad a=1{,}5\,\mathrm{m/s^{2}}",
         ["v = v", down("0"), " + at,   a = 1,5 m/s", up("2")]),
        ("Động năng", "Quả bóng có khối lượng 0,25 kg, bay với tốc độ 8 m/s. Tính động năng của quả bóng.",
         r"E_{k}=\frac{mv^{2}}{2}", ["E", down("k"), " = ", fraction(["mv", up("2")],"2")]),
        ("Con lắc lò xo", "Vật nhỏ có khối lượng 0,4 kg gắn vào lò xo có độ cứng 40 N/m. Tính chu kì dao động điều hòa.",
         r"T=2\pi\sqrt{\frac{m}{k}}", ["T = 2π", root([fraction("m","k")])]),
        ("Định luật Ôm", "Hiệu điện thế giữa hai đầu điện trở là 6 V. Tính cường độ dòng điện chạy qua điện trở.",
         r"I=\frac{U}{R},\quad R=30\,\Omega", ["I = ", fraction("U","R"), ",   R = 30 Ω"]),
        ("Sóng trên dây", "Một sóng truyền trên dây với tốc độ 24 m/s và tần số 6 Hz. Bước sóng dài bao nhiêu mét?",
         r"\lambda=\frac{v}{f}", ["λ = ", fraction("v","f")]),
        ("Năng lượng ánh sáng", "Biết tần số của ánh sáng, hãy viết đơn vị của năng lượng một phôtôn trong hệ SI.",
         r"E=hf,\quad h\approx6{,}63\times10^{-34}\,\mathrm{J\,s}",
         ["E = hf,   h ≈ 6,63 × 10", up("−34"), " J s"]),
     ]),
    ("A", "TOÁN  •  THPT", "Đọc những kí hiệu dễ nhầm", "Giới hạn, tích phân, trị tuyệt đối và điều kiện xác định.",
     "#864023", "#FBECDD", [
        ("Giới hạn", "Tính giới hạn sau bằng cách rút gọn phân thức trước khi thay số.",
         r"\lim_{x\to2}\frac{x^{2}-4}{x-2}", [limit("x → 2"), "  ", fraction(["x",up("2"), " − 4"],"x − 2")]),
        ("Tích phân", "Tính diện tích hình phẳng giới hạn bởi đồ thị hàm số dưới dấu tích phân, trục hoành và hai cận đã cho.",
         r"\int_{0}^{2}(x^{2}+1)\,dx", [integral("0","2"), " (x",up("2"), " + 1) dx"]),
        ("Lôgarit", "Nêu điều kiện xác định trước khi giải phương trình lôgarit.",
         r"\log_{2}(x-1)=3", ["log",down("2"),"(x − 1) = 3"]),
        ("Lượng giác", "Tính giá trị của biểu thức sau với mọi góc thực. Chú ý vị trí số mũ.",
         r"\sin^{2}\alpha+\cos^{2}\alpha", ["sin",up("2")," α + cos",up("2")," α"]),
        ("Trị tuyệt đối", "Viết tập nghiệm dưới dạng một đoạn trên trục số thực.",
         r"|2x-1|\leq5", ["|2x − 1| ≤ 5"]),
        ("Dãy số", "Tính số hạng thứ năm của dãy số được cho bởi công thức tổng quát.",
         r"u_{n}=\frac{2n+1}{n^{2}+1}", ["u",down("n")," = ",fraction("2n + 1",["n", up("2"), " + 1"])]),
     ]),
]



def width(text, size):
    return pdfmetrics.stringWidth(text, FONT, size)


def put(c, x, y, text, size, color=INK, *, bold=False, anchor="left"):
    """Coordinates in PDF points with y up, baseline origin."""
    for ch in text:
        if ord(ch) not in pdfmetrics.getFont(FONT).face.charToGlyph:
            raise ValueError("Missing glyph: " + ch)
    if c is None:
        return
    c.saveState()
    c.setFillColor(colors.HexColor(color))
    c.setStrokeColor(colors.HexColor(color))
    if anchor == "center":
        x -= width(text, size) / 2
    elif anchor == "right":
        x -= width(text, size)
    t = c.beginText(x,y)
    t.setFont(FONT, size)
    if bold:
        c.setLineWidth(0.024*size)
        t.setTextRenderMode(2)
    t.textOut(text)
    c.drawText(t)
    c.restoreState()


def box(c, x, y, w, h, color, radius=0):
    c.setFillColor(colors.HexColor(color))
    c.roundRect(x, y, w, h, radius, fill=1, stroke=0)


def rule(c, x, y, x2, y2, color=INK, weight=0.9):
    if c is not None:
        c.setStrokeColor(colors.HexColor(color))
        c.setLineWidth(weight)
        c.line(x, y, x2, y2)


def math_run(c, x, y, seq, size):
    """Draw and/or measure this small subset of mathematical notation."""
    start = x
    for part in ([seq] if isinstance(seq, str) else seq):
        if isinstance(part, str):
            put(c, x, y, part, size)
            x += width(part, size)
            continue
        kind, value, *args = part
        if kind in ("up","down"):
            shift = 0.51 if kind == "up" else -0.23
            x += math_run(c, x, y + size*shift, value, size*.64)
        elif kind == "frac":
            sub = size*.79
            top_w = math_run(None, 0, 0, value, sub)
            bottom_w = math_run(None, 0, 0, args[0], sub)
            w = max(top_w,bottom_w)+5
            math_run(c, x+(w-top_w)/2, y + size*.51, value, sub)
            math_run(c, x+(w-bottom_w)/2, y - size*.52, args[0], sub)
            rule(c, x, y+size*.3, x+w, y+size*.3)
            x += w
        elif kind == "root":
            deep = any(isinstance(p,tuple) and p[0] == "frac" for p in value)
            top = y + size*1.33
            low = y - size*(.66 if deep else .14)
            w = math_run(None,0,0,value,size*.97)
            for seg in [(x, y+.37*size, x+3, y+.46*size), (x+3, y+.46*size, x+8, low),
                        (x+8,low,x+14,top), (x+14,top,x+19+w,top)]:
                rule(c,*seg,weight=1.25)
            math_run(c,x+17,y,value,size*.97)
            x += w+19
        elif kind == "lim":
            w = max(width("lim",size),width(value,size*.58))
            put(c,x+w/2,y,"lim",size,anchor="center")
            put(c,x+w/2,y-size*.68,value,size*.58,anchor="center")
            x += w
        elif kind == "int":
            put(c,x,y-size*.3,"∫",size*1.75)
            put(c,x+size*.89,y+size*.91,args[0],size*.59)
            put(c,x+size*.58,y-size*.6,value,size*.59)
            x += size*1.27
        else:
            raise ValueError(kind)
    return x - start


def draw_page(c, page, spec):
    prefix, course, title, desc, accent, tint, exercises = spec
    regions = []
    margin = 34
    gap = 17
    col_width = (W - 2*margin-gap)/2
    box(c,margin,H-38,13,13,accent,3)
    box(c,margin+3,H-35,7,2,"#FFFFFF",1)
    box(c,margin+3,H-31,5,2,"#FFFFFF",1)
    put(c,margin+20,H-35,"GỌN PDF     /     PHIẾU LUYỆN TẬP",9,accent,bold=True)
    put(c,W-margin,H-35,course,9,accent,bold=True,anchor="right")
    put(c,margin,H-75,title,25,INK,bold=True)
    put(c,margin,H-99,desc,11,GRAY)
    rule(c,margin,H-117,W-margin,H-117,accent,1.3)
    for index, (topic, text, latex, formula) in enumerate(exercises):
        column, row = divmod(index,3)
        x = margin + column*(col_width + gap)
        y = H-138-row*217
        key = f"{prefix}{index+1:02d}"
        box(c,x,y-17,33,18,accent,5)
        put(c,x+16.5,y-12,key,9,"#FFFFFF",bold=True,anchor="center")
        put(c,x+42,y-12,topic,11.5,accent,bold=True)
        lines = []
        for word in text.split():
            if not lines or width(lines[-1]+" "+word,11.5)>col_width-8:
                lines.append(word)
            else:
                lines[-1] += " "+word
        assert len(lines)<=4, lines
        for j, line in enumerate(lines):
            put(c,x+4,y-40-j*16,line,11.5)
        box(c,x,y-158,col_width,60,tint,7)
        size=17
        while math_run(None,0,0,formula,size)>col_width-12:
            size -= .5
        assert size>=13.5, (key,size)
        mw = math_run(None,0,0,formula,size)
        math_run(c,x+(col_width-mw)/2,y-133,formula,size)
        put(c,x+4,y-185,"Đáp số",9,GRAY)
        rule(c,x+48,y-187,x+col_width-4,y-187,LINE,.9)
        # Crop bounds exclude the topic, question ID and blank dotted answer.
        for kind, target, rect in [
            ("text",text,(x,H-y+23,x+col_width,H-y+47+16*(len(lines)-1))),
            ("formula",latex,(x+col_width/2-mw/2-6,H-y+100,x+col_width/2+mw/2+6,H-y+156))]:
            regions.append({"zone":key+"-"+kind,"page":page,"column":column+1,"row":row+1,
                            "type":kind,"bbox_pt":[round(i,3) for i in rect],"expected":target})
    rule(c,W/2,54,W/2,H-135,LINE,.7)
    rule(c,margin,46,W-margin,46,LINE,.8)
    put(c,margin,26,"Đọc hết cột trái rồi chuyển sang cột phải.",9,GRAY)
    put(c,W-margin,26,f"PHIẾU    {page}  /  {len(PAGES)}",9,accent,bold=True,anchor="right")
    c.showPage()
    return regions


def license_copy(font):
    raw = font.read_bytes()
    n = struct.unpack_from(">H",raw,4)[0]
    names = next(off for tag, _, off, _ in struct.iter_unpack(">4sIII",raw[12:12+n*16])
                 if tag == b"name")
    _,count,storage = struct.unpack_from(">3H",raw,names)
    base = names+storage
    fields = {k:raw[base+o:base+o+l].decode("utf-16-be")
              for p,e,lang,k,l,o in struct.iter_unpack(">6H",raw[names+6:names+6+count*12])
              if p==3 and lang==1033 and k in (0,5,13)}
    (ROOT/"FONT-LICENSE.txt").write_text("DejaVu Sans " + fields[5] + "\n"+fields[0]+"\n"+fields[13]+"\n",
                                        encoding="utf-8")


def dump(filename,data):
    (ROOT/filename).write_text(json.dumps(data,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")


def generate(font):
    pdfmetrics.registerFont(TTFont(FONT,str(font)))
    license_copy(font)
    (ROOT/"crops").mkdir(exist_ok=True)
    pdf = ROOT/"01-phieu-luyen-tap.pdf"
    raster = ROOT/"02-phieu-scan.pdf"
    c = Canvas(str(pdf),pagesize=A4,invariant=1,initialFontName=FONT)
    c.setTitle("Gọn PDF | Ba phiếu luyện tập Toán và Vật lí")
    c.setAuthor("Gọn PDF")
    zones=[]
    for page, spec in enumerate(PAGES,1):
        zones.extend(draw_page(c,page,spec))
    c.save()
    scan = Canvas(str(raster),pagesize=A4,invariant=1,pageCompression=1)
    scan.setTitle("Gọn PDF | Bản quét mô phỏng, không có lớp chữ")
    scan.setAuthor("Gọn PDF")
    cases=[]
    with pdfium.PdfDocument(str(pdf)) as doc:
        for n in range(len(doc)):
            page=doc[n]
            pixmap=page.render(scale=CLEAR_DPI/72)
            clear=pixmap.to_pil().convert("RGB")
            pixmap.close()
            page.close()
            scaled=clear.convert("L").resize((round(W*SCAN_DPI/72),round(H*SCAN_DPI/72)),
                                             Image.Resampling.LANCZOS)
            scanned=scaled.filter(ImageFilter.GaussianBlur(.65)).point(lambda x: 32+x*.83)
            buf=io.BytesIO()
            scanned.save(buf,format="JPEG",quality=47,optimize=True)
            # The crop source is the very JPEG placed in the raster-only PDF.
            scan.drawImage(ImageReader(io.BytesIO(buf.getvalue())),0,0,width=W,height=H)
            scan.showPage()
            for quality,image in [("clear",clear),("scan",Image.open(io.BytesIO(buf.getvalue())))]:
                for zone in (z for z in zones if z["page"]==n+1):
                    x0,y0,x1,y1=zone["bbox_pt"]
                    rect=(math.floor(x0*image.width/W),math.floor(y0*image.height/H),
                          math.ceil(x1*image.width/W),math.ceil(y1*image.height/H))
                    case_id=zone["zone"]+"-"+quality
                    path="crops/"+case_id+".png"
                    image.crop(rect).save(ROOT/path)
                    cases.append({"id":case_id,"quality":quality,"image":path,**zone})
    scan.save()
    dump("expected.json",{
        "version":"gon-ocr-1","source_pdf":pdf.name,"scan_pdf":raster.name,
        "font_sha256":sha256(font.read_bytes()).hexdigest(),
        "bbox":"x0,y0,x1,y1; page points, origin top left; page starts at 1",
        "size_pt":[round(W,3),round(H,3)],"dpi":{"clear":CLEAR_DPI,"scan":SCAN_DPI},
        "reading_order":{str(i):[z["zone"] for z in zones if z["page"]==i]
                         for i in range(1,len(PAGES)+1)},
        "cases":cases})
    dump("predictions.template.json",{case["id"]:"" for case in cases})
    for path in (pdf,raster):
        pages = PdfReader(path).pages
        assert len(pages)==len(PAGES)
        for num, page in enumerate(pages,1):
            text = " ".join(page.extract_text().split())
            if path == pdf:
                for z in zones:
                    if z["type"]=="text" and z["page"]==num:
                        assert z["expected"] in text, (z,text)
            else:
                assert not text
                assert len(page.images)==1
    print(f"PDF pages: {len(PAGES)} native + {len(PAGES)} raster-only | "
          f"{len(zones)} regions, {len(cases)} crops | extraction checks OK (not OCR)")


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("font",type=Path,help="Path to DejaVuSans.ttf 2.37")
    generate(p.parse_args().font)
