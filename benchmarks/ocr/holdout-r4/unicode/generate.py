"""Build the Word/OMML portion of the R4 holdout; no OCR, no network."""
import hashlib
import json
from pathlib import Path
import sys

from docx import Document
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Pt

OUT = Path(sys.argv[2])
OUT.mkdir(exist_ok=True, parents=True)
ROWS = [
    ("Đốm sáng bên cửa",
     "Một tấm bìa chắn bớt ánh sáng rọi qua ô cửa sổ phía tây.",
     "Gọi bề rộng của hai dải sáng trên nền là a và b.",
     ("frac", ("a",), ("b",), "≤", "3"), r"\frac{a}{b}\leq 3",
     "Ghi bề rộng theo xăng-ti-mét rồi giải thích cách so sánh."),
    ("Bánh xe của mô hình",
     "Nhóm đặt một vạch mực ở mép bánh xe để đếm vòng quay.",
     "Kí hiệu R là bán kính, còn n là số vòng quay trọn vẹn.",
     ("seq", "s", "=", "2", "π", "R", "n"), r"s=2\pi Rn",
     "Trình bày kết quả khi mô hình lăn trên một mặt bàn phẳng."),
    ("Đường chéo trên tấm kính",
     "Hai cạnh vuông góc của tấm kính được đo bằng cùng một thước.",
     "Đặt tên hai cạnh là p và q, rồi tính chiều dài đường chéo.",
     ("rad", ("√", ("sup","p","2"), "+", ("sup","q","2"))), r"\sqrt{p^2+q^2}",
     "Đối chiếu biểu thức đã in với phép đo và mô tả kết quả."),
    ("Độ dốc ở sân trường",
     "Một đoạn dốc nối bậc thềm với con đường lát gạch.",
     "Dùng độ tăng cao h và độ dài theo phương ngang d.",
     ("frac", ("−", "h"), ("d",), "=", "m"), r"\frac{-h}{d}=m",
     "Nêu hướng quan sát tương ứng với dấu của độ dốc."),
    ("Thẻ số trong chiếc hộp",
     "Các thẻ được xếp thành hai chồng trên bàn thí nghiệm.",
     "Ghi mối liên hệ giữa số thẻ ở hai chồng đã đánh dấu.",
     ("seq", ("sub","n","A"), "−", ("sub","n","B"), "=", "7"), r"n_A-n_B=7",
     "Tìm một cặp số thẻ phù hợp và nêu cách kiểm tra."),
    ("Quãng nghỉ của con lắc",
     "Đặt đồng hồ ở bên phải và lấy một vị trí làm mốc.",
     "Dùng hai thời điểm ghi được để tính khoảng thời gian.",
     ("seq", "Δ", "t", "=", ("sub","t","s"), "−", ("sub","t","đ")), r"\Delta t=t_s-t_{\text{đ}}",
     "Đừng đổi thứ tự hai mốc khi ghi lại phép trừ."),
    ("Khối gỗ nổi trên nước",
     "Một phần của khối gỗ nhô lên khỏi mặt nước trong chậu.",
     "So sánh thể tích phần chìm với thể tích toàn khối.",
     ("frac", (("sub","V","c"),), (("sub","V","k"),), "=", "0", ",", "4"), r"\frac{V_c}{V_k}=0{,}4",
     "Diễn đạt lại tỉ lệ bằng lời, không đổi dấu phẩy thập phân."),
    ("Đồ thị của đoạn đường",
     "Cả lớp đánh dấu hai vị trí của xe trên giấy kẻ ô.",
     "Kí hiệu x là vị trí còn u là giá trị cần xác định.",
     ("seq", ("sup","x","2"), "−", "5", "x", "+", "6", "=", "u"), r"x^2-5x+6=u",
     "Nêu đơn vị đã dùng trên trục ngang của đồ thị."),
]

def omml(tag, *children):
    elem = OxmlElement("m:" + tag)
    for node in children:
        elem.append(node)
    return elem

def expr(item):
    if isinstance(item, str):
        txt = omml("t")
        txt.text = item
        return omml("r", txt)
    kind, *args = item
    if kind in ("sup","sub"):
        base, exponent = args
        return omml("sSup" if kind == "sup" else "sSub", omml("e", expr(base)),
                    omml(kind, expr(exponent)))
    if kind == "frac":
        num, den, *tail = args
        return omml("e", omml("f", omml("num", *map(expr, num)),
                            omml("den", *map(expr, den))), *map(expr, tail))
    if kind == "rad":
        _, power, *more = args[0]
        hidden = omml("degHide")
        hidden.set(qn("m:val"), "1")
        return omml("e", omml("rad", omml("radPr", hidden),
                       omml("deg"), omml("e", *map(expr, (power, *more)))))
    if kind == "seq":
        return omml("e", *map(expr, args))
    raise ValueError(kind)

def create():
    doc = Document()
    section = doc.sections[0]
    for name, number in (("page_width",595), ("page_height",842),
                         ("top_margin",61), ("bottom_margin",61),
                         ("left_margin",56), ("right_margin",56)):
        setattr(section, name, Pt(number))
    style = doc.styles["Normal"]
    style.font.name = "Cambria"
    style.font.size = Pt(13)
    style.paragraph_format.space_after = Pt(12)
    style.paragraph_format.line_spacing = 1.2
    doc.core_properties.title = "Phiếu Toán–Lý tổng hợp R4"
    doc.core_properties.author = "Gọn PDF"
    for idx, (title, first, second, math, _, last) in enumerate(ROWS):
        if idx:
            doc.add_page_break()
        p = doc.add_paragraph()
        run = p.add_run(title)
        run.bold = True
        run.font.size = Pt(21)
        doc.add_paragraph(first)
        doc.add_paragraph(second)
        eq = expr(math)
        doc.add_paragraph()._p.append(omml("oMathPara", omml("oMath", *list(eq))))
        doc.add_paragraph(last)
    with (OUT / "word-omml.docx").open("xb") as f:
        doc.save(f)

def seal():
    # Existing local viewer is used solely for verifying the authored PDF and
    # locating label rectangles. The reference strings come from ROWS above.
    import pymupdf as pdf
    source = OUT / "word-omml.pdf"
    pages = []
    with pdf.open(source) as doc:
        if len(doc) != len(ROWS):
            raise ValueError(f"Wrong page count: {len(doc)}")
        for i, (page, (title, first, second, _, latex, last)) in enumerate(zip(doc, ROWS), 1):
            def bounds(line):
                matches = page.search_for(line)
                if len(matches) != 1:
                    raise ValueError(f"Page {i}: expected one match for {line!r}, got {matches!r}")
                return matches[0]
            a, b, c, e = map(bounds, (title, first, second, last))
            math = pdf.Rect()
            for block in page.get_text("dict", flags=pdf.TEXTFLAGS_TEXT)["blocks"]:
                for line in block.get("lines", []):
                    for span in line["spans"]:
                        rect = pdf.Rect(span["bbox"])
                        if c.y1 < rect.y0 and rect.y1 < e.y0 and span["text"].strip():
                            math |= rect
            if math.is_empty:
                raise ValueError(f"No visible equation bounds on page {i}")
            def coords(rect):
                return [round(x, 4) for x in rect]
            def text(t, r):
                return {"type":"text","text":t,"bbox_pt":coords(r),"source":"text-layer"}
            ordered = [text(t,r) for t,r in zip((title,first,second),(a,b,c))]
            ordered.append({"type":"formula","latex":latex,"bbox_pt":coords(math),
                            "source":"formula-candidate"})
            ordered.append(text(last,e))
            pages.append({"page":i, "source":"text-layer",
                          "width_pt":page.rect.width, "height_pt":page.rect.height,
                          "regions":ordered})
            with (OUT / f"check-{i:02}.png").open("xb") as img:
                img.write(page.get_pixmap(matrix=pdf.Matrix(1.1,1.1)).tobytes("png"))
    manifest = {"file":source.name, "sha256":hashlib.sha256(source.read_bytes()).hexdigest(),
                "group":"unicode", "pages":pages}
    with (OUT / "expected-unicode.json").open("x",encoding="utf-8",newline="\n") as f:
        json.dump(manifest, f, ensure_ascii=False, indent=2)
        f.write("\n")

if sys.argv[1] == "create":
    create()
elif sys.argv[1] == "seal":
    seal()
else:
    raise SystemExit("Usage: python generate.py {create|seal} new-dir")
