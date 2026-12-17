"""Sinh hai bộ PDF tổng hợp mới; không gọi bất kỳ engine lấy chữ/OCR nào."""
from __future__ import annotations

import argparse
import hashlib
import json
import random
import sys
from pathlib import Path

import pymupdf as pdf

FONT_SHA = "edfbd22a3d088fc2f5d7c79b8c9c732df6dc878a60f0a80be0f92a3c7a634404"
W, H = 595, 842
INK = (.11, .15, .21)
ACCENT = (.16, .35, .54)
PAPER = (.92, .96, .98)

# title, left high, left low, right high, right low, table headers/data, caption.
LAYOUT = (
    ("Sự thoát hơi quanh lá",
     "Đặt hai cốc nước giống nhau cạnh cửa sổ. Cốc thứ nhất có một cành lá; cốc thứ hai chỉ có nước.",
     "Đánh dấu mực nước trước khi bắt đầu. Sau mỗi giờ, đọc mực nước ngang với mắt để tránh nhìn lệch.",
     "Bọc miệng cả hai cốc bằng màng mỏng. Chừa một lỗ vừa thân cành để giảm nước bay hơi trực tiếp.",
     "So sánh lượng nước giảm sau ba giờ. Nêu một yếu tố môi trường cần giữ giống nhau giữa hai cốc.",
     (("Giờ", "Có lá", "Không lá"), ("1", "82 mL", "83 mL"), ("3", "74 mL", "81 mL")),
     "Hình 1. Mực nước giảm theo thời gian."),
    ("Sóng phản xạ ở mép khay",
     "Tạo một gợn ngắn ở mép trái khay nước. Quan sát gợn đi tới thanh gỗ đặt gần mép đối diện.",
     "Vẽ lại hướng tới và hướng trở về bằng hai mũi tên. Đặt chúng chung một điểm trên bề mặt thanh.",
     "Xoay thanh gỗ sang góc khác rồi lặp lại. Không thay đổi mực nước giữa hai lượt quan sát.",
     "Đo góc so với đường vuông góc mặt gỗ. Kiểm tra sự khác biệt có vượt quá độ chia của thước không.",
     (("Lượt", "Góc tới", "Góc về"), ("A", "24°", "25°"), ("B", "41°", "40°")),
     "Hình 2. Hai hướng đo của gợn phản xạ."),
    ("Chọn vật liệu giữ nhiệt",
     "Rót nước ấm vào ba bình cùng kích thước. Chỉ khác lớp bọc bên ngoài: vải, giấy hoặc để trần.",
     "Đặt đầu nhiệt kế ở giữa phần nước. Tránh để đầu đo chạm thành bình, vì số đọc sẽ thay đổi.",
     "Chọn thời điểm đọc chung cho cả ba bình. Đợi nhiệt kế ổn định rồi mới viết vào phiếu theo dõi.",
     "So sánh mức giảm nhiệt giữa các bình, không chỉ nhìn nhiệt độ cuối. Nêu vì sao cần làm như vậy.",
     (("Bình", "Lúc đầu", "Phút 8"), ("Vải", "47,0 °C", "43,5 °C"), ("Trần", "46,8 °C", "39,1 °C")),
     "Hình 3. So sánh hai đường nguội."),
    ("Đo chiều cao vật theo bóng",
     "Cắm một que thẳng đứng trên sân phẳng. Dùng dây dọi kiểm tra que không nghiêng về phía bóng.",
     "Đo từ chân que tới đầu bóng. Đánh dấu đầu bóng trước khi chuyển thước sang vật thứ hai.",
     "Đo bóng cây ngay sau khi đo bóng que. Nếu mây che nắng, chờ thấy rõ mép bóng rồi mới đo tiếp.",
     "Giải thích vì sao có thể so sánh hai hình tam giác. Ghi riêng sai số nếu mặt sân có độ dốc.",
     (("Vật", "Bóng", "Cao"), ("Que", "68 cm", "52 cm"), ("Cây", "257 cm", "?")),
     "Hình 4. Dấu mốc ở các đầu bóng."),
    ("Mức sáng qua tấm mờ",
     "Cố định một đèn và cảm biến trên giá. Đặt lần lượt các tấm mờ vào cùng một vị trí giữa hai vật.",
     "Che ánh sáng từ cửa lớp bằng một tấm bìa. Đo một lượt khi tắt đèn để biết mức nền của phòng.",
     "Không đổi hướng của cảm biến trong lúc thay tấm. Lấy ba số đọc cho mỗi độ dày được chọn.",
     "Nêu cách nhận biết một số đọc bất thường. Kiểm tra xem mức sáng có giảm đều khi thêm từng lớp.",
     (("Lớp", "Lượt 1", "Lượt 2"), ("1", "165 lx", "171 lx"), ("3", "99 lx", "105 lx")),
     "Hình 5. Mức sáng ở hai số lớp."),
    ("Nước dâng trong ống hẹp",
     "Cắm hai ống thủy tinh sạch vào một đĩa nước màu. Hai ống có đường kính khác nhau và đều thẳng đứng.",
     "Chờ mặt nước ổn định trong cả hai ống. Đọc chiều cao từ mặt nước trong đĩa lên phần lõm của mặt cong.",
     "Đo lại khi dùng một đĩa rộng hơn. Giữ khoảng cách từ đầu dưới của ống đến đáy đĩa không đổi.",
     "Dựa vào bảng để trả lời ống nào dâng nước cao hơn. Nêu một cách giảm sai lệch khi đọc thước.",
     (("Ống", "Đường kính", "Nước dâng"), ("Hẹp", "2 mm", "16 mm"), ("Rộng", "4 mm", "9 mm")),
     "Hình 6. Hai mức nước trong ống."),
    ("Bước lấy mẫu của đồng hồ",
     "Quan sát một xe đồ chơi chạy giữa hai vạch. Đồng hồ thứ nhất chỉ ghi được đến một phần mười giây.",
     "Cho xe chạy năm lượt từ cùng một vạch. Ghi số đo gốc, chưa làm tròn lần nữa trong bảng.",
     "Dùng một đồng hồ có độ chia nhỏ hơn để đo lại. Hai bạn thống nhất lúc xe đi qua vạch cuối.",
     "Thảo luận chênh lệch do người bấm hay do độ chia. Chọn cách viết kết quả không vượt khả năng đo.",
     (("Lượt", "Đồng hồ A", "Đồng hồ B"), ("2", "2,8 s", "2,77 s"), ("4", "2,9 s", "2,86 s")),
     "Hình 7. Các mốc thời gian đã ghi."),
    ("Lực kéo trên đường dốc",
     "Gắn lực kế vào một xe nhỏ. Kéo chậm dọc theo máng và giữ dây gần song song với mặt máng.",
     "Đọc vạch lực kế khi xe chuyển động đều. Ghi riêng giá trị ngay lúc xe bắt đầu chuyển động.",
     "Kê đầu máng cao hơn rồi thử lại. Giữ nguyên xe, lực kế và cách nối dây trong cả hai lượt.",
     "Mô tả ảnh hưởng của độ cao đầu máng. Chỉ so sánh số đọc ở các đoạn xe đã chuyển động đều.",
     (("Máng", "Đầu máng", "Lực kéo"), ("A", "7 cm", "1,8 N"), ("B", "12 cm", "2,4 N")),
     "Hình 8. Hai mức lực kéo đo được."),
)

SCAN = (
    ("Tách cát khỏi nước đục",
     ("Chuẩn bị một phễu nhỏ, giấy lọc và hai cốc có nhãn.",
      "Khuấy cốc nước lẫn cát, rồi rót chậm vào phễu.",
      "Không để mực nước vượt mép của giấy lọc.",
      "Mô tả vật còn lại trên giấy và nước đi qua phễu.",
      "Nêu lí do một phần bột mịn vẫn có thể đi qua.")),
    ("Thử cân bằng với thước",
     ("Đặt tâm thước lên trên một giá hẹp có mặt phẳng.",
      "Treo hai túi hạt ở gần hai đầu thước.",
      "Thêm hạt từng ít một đến khi hai đầu ngang nhau.",
      "Ghi lại khoảng cách của các túi tới tâm thước.",
      "Giải thích vì sao số hạt hai bên không nhất thiết bằng nhau.")),
    ("Độ mở của chiếc kẹp",
     ("Dùng giấy kẻ ô để đánh dấu độ mở ban đầu của kẹp.",
      "Bóp nhẹ hai tay cầm và đọc số ô giữa hai đầu kẹp.",
      "Lặp lại ba lần với cùng một vị trí đặt ngón tay.",
      "Khoanh tròn số đo lớn nhất nhưng đừng bỏ hai số còn lại.",
      "Đề xuất một cách đo không cần nhìn trực tiếp vào đầu kẹp.")),
    ("Vẽ đường đi khi trời mưa",
     ("Trên tấm bìa dốc, chấm một giọt nước gần cạnh trên.",
      "Đánh dấu nơi giọt dừng lại trước khi bìa khô.",
      "Đổi góc của tấm bìa và tiếp tục với một giọt cùng cỡ.",
      "Mô tả vị trí giọt dừng theo chiều nghiêng của bìa.",
      "Giữ giấy thấm ở cạnh dưới để nước không tràn xuống bàn.")),
    ("Đếm lượt dao động",
     ("Treo một vòng kim loại nhỏ vào sợi chỉ mềm.",
      "Kéo vòng ra khỏi vị trí nghỉ một đoạn vừa đủ.",
      "Thả tay không đẩy và đếm khi vòng trở lại đúng mốc.",
      "Cần đo nhiều lượt để giảm ảnh hưởng của thao tác bấm giờ.",
      "Thử đổi chiều dài sợi chỉ rồi viết lại số đo mới.")),
    ("Vạch chia trên cốc đo",
     ("Đặt cốc đo rỗng trên mặt bàn phẳng.",
      "Rót nước đến ngay dưới một vạch chia rồi dừng.",
      "Hạ mắt xuống ngang mặt nước và nhìn phần lõm ở giữa.",
      "Đọc và ghi lại thể tích, kèm đơn vị trên thành cốc.",
      "So sánh với số đọc khi nhìn chếch từ trên xuống.")),
    ("Nhận ra tiếng vang ngắn",
     ("Đứng cách tấm vách phẳng một khoảng đã biết.",
      "Vỗ tay một lần; nghe tiếng trở lại sau tiếng đầu.",
      "Bước xa thêm rồi thử lại ở chỗ không có người qua lại.",
      "Mô tả thay đổi về khoảng ngắt giữa hai tiếng nghe được.",
      "Trao đổi xem tai có dễ tách hai tiếng ở cả hai vị trí.")),
    ("Mẫu khối lượng riêng",
     ("Cân một khối sáp nhỏ đã được lau khô.",
      "Nhấn khối sáp dưới nước bằng một que mảnh.",
      "Đọc thể tích nước dâng thêm trước khi nhấc que ra.",
      "Ghi cả khối lượng và thể tích với đơn vị phù hợp.",
      "Giải thích vì sao cần đo riêng phần nước chiếm chỗ bởi que.")),
)


def sha256(blob):
    return hashlib.sha256(blob).hexdigest()


def write_new(path, blob):
    with path.open("xb") as stream:
        stream.write(blob)


def line(page, font, x, baseline, text, size, color=INK):
    missing = set(ch for ch in text if not font.has_glyph(ord(ch)))
    if missing:
        raise ValueError(f"Thiếu glyph: {missing}")
    width = font.text_length(text, fontsize=size)
    writer = pdf.TextWriter(page.rect)
    writer.append((x, baseline), text, font=font, fontsize=size)
    writer.write_text(page, color=color)
    return [round(x, 2), round(baseline - 1.06 * size, 2),
            round(x + width, 2), round(baseline + .35 * size, 2)]


def paragraph(page, font, x, y, text, max_width=230, size=12):
    words, rows, current = text.split(), [], ""
    for word in words:
        trial = f"{current} {word}" if current else word
        if current and font.text_length(trial, fontsize=size) > max_width:
            rows.append(current)
            current = word
        else:
            current = trial
    if current:
        rows.append(current)
    if not rows or any(font.text_length(row, fontsize=size) > max_width for row in rows):
        raise ValueError("Dòng quá rộng")
    boxes = [line(page, font, x, y + i * (size + 6), row, size) for i, row in enumerate(rows)]
    box = [min(b[0] for b in boxes), min(b[1] for b in boxes),
           max(b[2] for b in boxes), max(b[3] for b in boxes)]
    return {"type": "text", "bbox_pt": box, "text": "\n".join(rows)}


def label(box, text):
    return {"type": "text", "bbox_pt": box, "text": text}


def display_table(page, font, x, y, rows):
    d, row_h = 77, 26
    for i, row in enumerate(rows):
        for j, value in enumerate(row):
            cell = pdf.Rect(x+j*d, y+i*row_h, x+(j+1)*d, y+(i+1)*row_h)
            page.draw_rect(cell, color=ACCENT, width=.6, fill=PAPER if i == 0 else None)
            pos = line(page, font, cell.x0+6, cell.y0+16, value, 10)
            if pos[2] > cell.x1-2:
                raise ValueError("Chữ bảng quá rộng")
    return {"type": "table", "bbox_pt": [x, y, x+3*d, y+len(rows)*row_h],
            "text": "\n".join(" ".join(row) for row in rows),
            "cells": rows}


def display_diagram(page, rect, i):
    page.draw_rect(rect, color=ACCENT, fill=PAPER, width=.7)
    x, y, w, h = rect.x0, rect.y0, rect.width, rect.height
    if i in {1, 3}:
        origin = (x+.49*w, y+.73*h)
        page.draw_line((x+.12*w, y+.74*h), (x+.88*w, y+.74*h), color=ACCENT, width=1)
        page.draw_line((origin[0], y+.2*h), origin, color=ACCENT, dashes="[3 3]", width=1)
        for end in ((x+.15*w,y+.4*h), (x+.81*w,y+.35*h)):
            page.draw_line(origin, end, color=ACCENT, width=2)
            page.draw_circle(end, 3, fill=ACCENT, color=ACCENT)
    elif i in {4, 5, 7}:
        for j, v in enumerate((.64-.02*i, .29+.018*i)):
            px = x + w*(.2+j*.37)
            page.draw_rect(pdf.Rect(px,y+h*(.85-v),px+.19*w,y+.85*h),
                           color=ACCENT, fill=(.34,.58,.72), width=1)
        page.draw_line((x+.1*w,y+.85*h), (x+.88*w,y+.85*h), color=ACCENT, width=1)
    else:
        for off, ys in ((0, (.3,.4,.48,.57)), (.14, (.3,.47,.60,.77))):
            points = [(x+w*(.14+j*.22), y+h*(v+off/3)) for j,v in enumerate(ys)]
            page.draw_polyline(points, color=ACCENT if not off else (.17,.48,.31), width=1.7)
            for pt in points:
                page.draw_circle(pt, 2, fill=INK, color=INK)
    return {"type": "image", "bbox_pt": list(rect)}


def page_data(number, regions, source):
    for region in regions:
        region["source"] = "image" if region["type"] == "image" else source
    return {"page": number, "width_pt": W, "height_pt": H,
            "source": source, "regions": regions}


def layout_pdf(font):
    doc, pages = pdf.open(), []
    for i, (title, a, b, c, d, rows, caption) in enumerate(LAYOUT):
        page = doc.new_page(width=W, height=H)
        page.draw_rect(pdf.Rect(42, 48, 553, 116), color=None, fill=PAPER)
        header = label(line(page, font, 56, 79, title, 22, ACCENT), title)
        page.draw_line((296, 137), (296, 723), color=(.72, .79, .85), width=.7)
        left_x, right_x = 49, 319
        y = 170 + (i % 3) * 7
        # Cố ý vẽ xen hai cột theo hàng. Nhãn không theo content-stream.
        left_a = paragraph(page, font, left_x, y+4, a, max_width=225)
        right_c = paragraph(page, font, right_x, y, c, max_width=225)
        left_b = paragraph(page, font, left_x, y+111, b, max_width=225)
        right_d = paragraph(page, font, right_x, y+119, d, max_width=225)
        left_table = i % 2 == 0
        tx = left_x if left_table else right_x
        ix = right_x if left_table else left_x
        box = pdf.Rect(ix, 440+(i%2)*6, ix+228, 596+(i%2)*6)
        tbl = display_table(page, font, tx, 427+(i%3)*11, rows)
        image = display_diagram(page, box, i)
        cap = paragraph(page, font, ix, box.y1+23, caption, max_width=225, size=10)
        tail = f"Phiếu thực hành  ·  {i+1:02d}"
        footer = label(line(page, font, 48, 774, tail, 10, ACCENT), tail)
        left_extra = [tbl] if left_table else [image, cap]
        right_extra = [image, cap] if left_table else [tbl]
        regions = [header, left_a, left_b, *left_extra, right_c, right_d, *right_extra, footer]
        pages.append(page_data(i+1, regions, "text-layer"))
    doc.subset_fonts()
    blob = doc.tobytes(garbage=4, deflate=True, no_new_id=True)
    doc.close()
    return blob, pages


def scan_pdf(font):
    doc, source, pages = pdf.open(), pdf.open(), []
    for i, (title, rows) in enumerate(SCAN):
        page = source.new_page(width=W, height=H)
        page.draw_rect(pdf.Rect(43, 53, 550, 124), color=None, fill=(.94,.94,.94))
        header = label(line(page, font, 56, 94, title, 23), title)
        regions = [header]
        for j, row in enumerate(rows):
            regions.append(paragraph(page, font, 56, 191+(j*65), row, max_width=476, size=14))
        note = f"Phiếu quan sát {i+1:02d}"
        regions.append(label(line(page, font, 56, 754, note, 11), note))
        # Hình hóa toàn bộ trang; không sao chép font hay content-stream chữ.
        dpi = 132 if i % 2 == 0 else 166
        gray = page.get_pixmap(dpi=dpi, colorspace=pdf.csGRAY, alpha=False)
        rng = random.Random(40108+i)
        tone = bytes(round(28+k*.85) for k in range(256))
        pixels = bytearray(gray.samples.translate(tone))
        # Vệt scan nhẹ và hạt thưa; xác định bởi chỉ số trang và seed cố định.
        pitch = gray.width
        for r in range(0, gray.height, 47+i):
            start = r*pitch
            for k in range(start, start+pitch):
                pixels[k] = max(0, pixels[k]-4)
        for _ in range(len(pixels)//110):
            k = rng.randrange(len(pixels))
            pixels[k] = max(0, pixels[k]-rng.randint(3,24))
        raster = pdf.Pixmap(pdf.csGRAY, gray.width, gray.height, bytes(pixels), False)
        scan_page = doc.new_page(width=W, height=H)
        scan_page.insert_image(scan_page.rect, pixmap=raster, keep_proportion=False)
        pages.append(page_data(i+1, regions, "ocr-text"))
    blob = doc.tobytes(garbage=4, deflate=True, no_new_id=True)
    source.close()
    doc.close()
    return blob, pages


def verify(blob, pages, group, preview=None):
    with pdf.open(stream=blob, filetype="pdf") as doc:
        if len(doc) != 8:
            raise ValueError("Bộ phải có 8 trang")
        for page, expected in zip(doc, pages, strict=True):
            if list(page.rect) != [0, 0, W, H]:
                raise ValueError("Khổ trang sai")
            for region in expected["regions"]:
                if not page.rect.contains(pdf.Rect(region["bbox_pt"])):
                    raise ValueError("Vùng nằm ngoài trang")
            if group == "scan" and (page.get_fonts() or len(page.get_images()) != 1):
                raise ValueError("Scan phải có đúng một ảnh và không có font")
            if group == "scan" and b"BT" in page.read_contents().split():
                raise ValueError("Scan có toán tử vẽ chữ")
            if group == "layout" and (not page.get_fonts() or not page.get_drawings()):
                raise ValueError("Thiếu lớp chữ hoặc nét vẽ trên trang bố cục")
            pm = page.get_pixmap(matrix=pdf.Matrix(.6,.6), colorspace=pdf.csGRAY, alpha=False)
            if min(pm.samples) > 150 or max(pm.samples) < 200:
                raise ValueError("Trang rỗng hoặc raster quá tối")
            if preview is not None:
                write_new(preview / f"{group}-{page.number+1:02d}.png", pm.tobytes("png"))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--font", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True,
                        help="Thư mục mới; không ghi đè")
    parser.add_argument("--preview", type=Path,
                        help="Thư mục PNG mới, chỉ để kiểm tra trực quan")
    args = parser.parse_args()
    data = args.font.read_bytes()
    if sha256(data) != FONT_SHA:
        parser.error("SHA-256 phông không khớp")
    if pdf.VersionBind != "2.1":
        parser.error("Trình sinh yêu cầu PyMuPDF 2.1")
    args.out.mkdir()
    if args.preview is not None:
        args.preview.mkdir()
    docs = []
    for name, group, make in (("two-columns.pdf", "layout", layout_pdf),
                               ("simulated-scan.pdf", "scan", scan_pdf)):
        blob, pages = make(pdf.Font(fontbuffer=data))
        verify(blob, pages, group, args.preview)
        write_new(args.out / name, blob)
        ref = f"layout-scan/{name}" if group == "scan" else f"benchmarks/ocr/holdout-r4/layout-scan/target/sealed/{name}"
        docs.append({"file": ref, "sha256": sha256(blob), "retention": "tracked" if group == "scan" else "local-only",
                     "group": group, "pages": pages})
    manifest = json.dumps({"documents": docs}, ensure_ascii=False, indent=2) + "\n"
    write_new(args.out / "expected.json", manifest.encode("utf-8"))
    print(f"Python {sys.version.split()[0]}; PyMuPDF {pdf.VersionBind}; MuPDF {pdf.VersionFitz}")
    for spec in docs:
        print(f'{spec["sha256"]}  {spec["file"]}')


if __name__ == "__main__":
    main()
