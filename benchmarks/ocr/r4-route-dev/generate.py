"""Author independent synthetic PDFs for the R4 routing dev checks, never holdout."""
import argparse
import hashlib
import json
from pathlib import Path

import pymupdf as pdf

W, H = 420, 595


def sha(blob):
    return hashlib.sha256(blob).hexdigest()


def put(path, blob):
    with path.open("xb") as f:
        f.write(blob)


def line(page, text, x, baseline, size=15, fontname="helv", font=None):
    page.insert_text((x, baseline), text, fontsize=size, fontname=fontname)
    width = (font.text_length(text, fontsize=size) if font else
             pdf.get_text_length(text, fontname=fontname, fontsize=size))
    return [x-1, baseline-size*1.05, x+width+1, baseline+size*.34]


def symbol_equation(page,x,y,size=21):
    # Built-in Symbol maps PDF character codes 0x61/0x62/0x67 to alpha/beta/gamma.
    # Writing those codes directly avoids encoding a Unicode glyph through WinAnsi.
    page.insert_font(fontname="symb")
    doc=page.parent
    contents=page.get_contents()
    stream=doc.get_new_xref()
    doc.update_object(stream,"<<>>")
    doc.update_stream(stream,f"q BT /symb {size} Tf {x} {H-y} Td (a+b=g) Tj ET Q\n".encode("ascii"))
    doc.xref_set_key(page.xref,"Contents","["+" ".join(f"{i} 0 R" for i in [*contents,stream])+"]")
    return [x-1,y-size*1.05,x+size*3+1,y+size*.34]


def prose(page, text, y, size=15, fontname="helv", font=None):
    return {"type":"text","text":text,"bbox_pt":line(page,text,42,y,size,fontname,font)}


def main():
    p=argparse.ArgumentParser()
    p.add_argument("--out",type=Path,required=True)
    p.add_argument("--font",type=Path,required=True)
    a=p.parse_args()
    a.out.mkdir()
    arial=a.font.read_bytes()
    font=pdf.Font(fontbuffer=arial)
    doc=pdf.open()

    page=doc.new_page(width=W,height=H)
    rows=[
        ("text-layer",[
            prose(page,"Glass bead in a shallow tray",85),
            prose(page,"Turn the tray one notch to the left.",143),
            prose(page,"Count how many beads touch the blue line.",201),
        ])
    ]
    page=doc.new_page(width=W,height=H)
    sec=[
        prose(page,"Separate the calculation from the instructions.",75),
        {"type":"formula","latex":"I=V/R+2","bbox_pt":line(page,"I=V/R+2",147,153,21)},
        {"type":"formula","latex":r"\alpha+\beta=\gamma",
         "bbox_pt":symbol_equation(page,151,235)},
        prose(page,"Write the measured units beside the result.",329),
    ]
    rows.append(("text-layer",sec))

    temp=pdf.open()
    page=temp.new_page(width=W,height=H)
    page.insert_font(fontname="FixtureArial",fontbuffer=arial)
    scan=[
        prose(page,"Đặt túi hạt lên bàn cân",88,18,"FixtureArial",font),
        prose(page,"Đợi số đo ổn định rồi ghi vào bảng.",170,14,"FixtureArial",font),
        prose(page,"Gấp giấy làm đôi để đánh dấu vị trí.",246,14,"FixtureArial",font),
    ]
    image=page.get_pixmap(dpi=150,alpha=False)
    page=doc.new_page(width=W,height=H)
    page.insert_image(page.rect,pixmap=image,keep_proportion=False)
    rows.append(("ocr-text",scan))

    page=doc.new_page(width=W,height=H)
    xref=page.insert_font(fontname="FixtureBad",fontbuffer=arial)
    mixed=[
        prose(page,"This native instruction must not be OCRed.",86),
        prose(page,"Chữ mờ được đọc lại trong một vùng nhỏ.",197,14,"FixtureBad",font),
        prose(page,"This final line still uses its native text layer.",318),
    ]
    # Arial glyph geometry remains visible; remove only the semantic CMap.
    doc.xref_set_key(xref,"ToUnicode","null")
    rows.append(("text-layer",mixed))

    blob=doc.tobytes(garbage=4,deflate=True,no_new_id=True)
    put(a.out/"route-dev.pdf",blob)
    clean=pdf.open()
    clean.insert_pdf(doc,from_page=0,to_page=1)
    put(a.out/"route-no-ocr.pdf",clean.tobytes(garbage=4,deflate=True,no_new_id=True))
    expected={"group":"r4-route-dev","file":"route-dev.pdf","sha256":sha(blob),
      "pages":[{"page":i+1,"width_pt":W,"height_pt":H,"source":source,"regions":regions}
        for i,(source,regions) in enumerate(rows)]}
    rotated=pdf.open()
    page=rotated.new_page(width=W,height=H)
    symbol_equation(page,140,215)
    page.set_cropbox(pdf.Rect(20,25,380,570))
    page.set_rotation(90)
    put(a.out/"rotated-crop.pdf",rotated.tobytes(garbage=4,deflate=True,no_new_id=True))
    blank=pdf.open()
    blank.new_page(width=W,height=H)
    put(a.out/"blank.pdf",blank.tobytes(garbage=4,deflate=True,no_new_id=True))
    put(a.out/"expected.json",(json.dumps(expected,ensure_ascii=False,indent=2)+"\n").encode("utf8"))


if __name__=="__main__":
    main()
