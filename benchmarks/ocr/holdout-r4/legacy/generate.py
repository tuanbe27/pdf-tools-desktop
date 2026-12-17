"""Generate authentic byte-encoded legacy PDF holdout fixtures (no candidate OCR)."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import sys
import unicodedata as ud


# Format: base letter then acute, grave, hook, tilde, dot. Original 5x7
# geometric glyph artwork below does not derive from an existing typeface.
TCVN = dict(zip(
    "àáảãạăằắẳẵặâầấẩẫậđèéẻẽẹêềếểễệìíỉĩịòóỏõọôồốổỗộơờớởỡợùúủũụưừứửữựỳýỷỹỵ",
    "µ¸¶·¹¨»¾¼½Æ©ÇÊÈÉË®ÌÐÎÏÑªÒÕÓÔÖ×ÝØÜÞßãáâä«åèæçé¬êíëìîïóñòô­õøö÷ùúýûüþ",
    strict=True,
))
FORMS = ("aáàảãạ", "ăắằẳẵặ", "âấầẩẫậ", "eéèẻẽẹ", "êếềểễệ", "iíìỉĩị",
         "oóòỏõọ", "ôốồổỗộ", "ơớờởỡợ", "uúùủũụ", "ưứừửữự", "yýỳỷỹỵ")
TONES = ("", "ù", "ø", "û", "õ", "ï")
CIRC = ("â", "á", "à", "å", "ã", "ä")
BREVE = ("ê", "é", "è", "ú", "ü", "ë")
VNI = {"đ": "ñ"}
OVER = {ord(v): ("", t) for t, v in enumerate(TONES) if t}
OVER.update({ord(v): ("circ", t) for t, v in enumerate(CIRC)})
OVER.update({ord(v): ("breve", t) for t, v in enumerate(BREVE)})
OVER.update({ord(chr(k).upper()): v for k, v in tuple(OVER.items())})
for form in FORMS:
    case = form[0]
    if case in "âêô":
        pairs = tuple(ud.normalize("NFD", case)[0] + suffix for suffix in CIRC)
    elif case == "ă":
        pairs = tuple("a" + suffix for suffix in BREVE)
    else:
        base = {"ơ": "ô", "ư": "ö"}.get(case, case)
        pairs = tuple(base + suffix for suffix in TONES)
    VNI.update(zip(form, pairs, strict=True))
# The VNI Windows byte repertoire has six standalone vowel forms, rather
# than prefix/suffix pairs. Treat them like the three other standalone glyphs.
VNI_SINGLETONS = {"í": "í", "ì": "ì", "ỉ": "æ", "ĩ": "ó", "ị": "ò", "ỵ": "î"}
VNI.update(VNI_SINGLETONS)
VNI.update({ch.upper(): enc.upper() for ch, enc in tuple(VNI.items())})
VNI_SINGLETONS.update({ch.upper(): enc.upper()
                       for ch, enc in tuple(VNI_SINGLETONS.items())})

# Independent factual code-unit reference, not a copy of converter source.
# UniKey 4.6 RC2 Build 230919 provenance is recorded in README.md. No UniKey
# file, code, or runtime dependency is distributed here.
VNI_REFERENCE = """
Á:41D9 á:61F9 À:41D8 à:61F8 Ả:41DB ả:61FB Ã:41D5 ã:61F5
Ạ:41CF ạ:61EF Â:41C2 â:61E2 Ấ:41C1 ấ:61E1 Ầ:41C0 ầ:61E0
Ẩ:41C5 ẩ:61E5 Ẫ:41C3 ẫ:61E3 Ậ:41C4 ậ:61E4 Ă:41CA ă:61EA
Ắ:41C9 ắ:61E9 Ằ:41C8 ằ:61E8 Ẳ:41DA ẳ:61FA Ẵ:41DC ẵ:61FC
Ặ:41CB ặ:61EB Đ:D1 đ:F1 É:45D9 é:65F9 È:45D8 è:65F8
Ẻ:45DB ẻ:65FB Ẽ:45D5 ẽ:65F5 Ẹ:45CF ẹ:65EF Ê:45C2 ê:65E2
Ế:45C1 ế:65E1 Ề:45C0 ề:65E0 Ể:45C5 ể:65E5 Ễ:45C3 ễ:65E3
Ệ:45C4 ệ:65E4 Í:CD í:ED Ì:CC ì:EC Ỉ:C6 ỉ:E6
Ĩ:D3 ĩ:F3 Ị:D2 ị:F2 Ó:4FD9 ó:6FF9 Ò:4FD8 ò:6FF8
Ỏ:4FDB ỏ:6FFB Õ:4FD5 õ:6FF5 Ọ:4FCF ọ:6FEF Ô:4FC2 ô:6FE2
Ố:4FC1 ố:6FE1 Ồ:4FC0 ồ:6FE0 Ổ:4FC5 ổ:6FE5 Ỗ:4FC3 ỗ:6FE3
Ộ:4FC4 ộ:6FE4 Ơ:D4 ơ:F4 Ớ:D4D9 ớ:F4F9 Ờ:D4D8 ờ:F4F8
Ở:D4DB ở:F4FB Ỡ:D4D5 ỡ:F4F5 Ợ:D4CF ợ:F4EF Ú:55D9 ú:75F9
Ù:55D8 ù:75F8 Ủ:55DB ủ:75FB Ũ:55D5 ũ:75F5 Ụ:55CF ụ:75EF
Ư:D6 ư:F6 Ứ:D6D9 ứ:F6F9 Ừ:D6D8 ừ:F6F8 Ử:D6DB ử:F6FB
Ữ:D6D5 ữ:F6F5 Ự:D6CF ự:F6EF Ý:59D9 ý:79F9 Ỳ:59D8 ỳ:79F8
Ỷ:59DB ỷ:79FB Ỹ:59D5 ỹ:79F5 Ỵ:CE ỵ:EE
"""

CAPS = {
    "A": "01110 10001 10001 11111 10001 10001 10001",
    "B": "11110 10001 10001 11110 10001 10001 11110",
    "C": "01111 10000 10000 10000 10000 10000 01111",
    "D": "11110 10001 10001 10001 10001 10001 11110",
    "E": "11111 10000 10000 11110 10000 10000 11111",
    "F": "11111 10000 10000 11110 10000 10000 10000",
    "G": "01111 10000 10000 10111 10001 10001 01111",
    "H": "10001 10001 10001 11111 10001 10001 10001",
    "I": "11111 00100 00100 00100 00100 00100 11111",
    "J": "00111 00010 00010 00010 10010 10010 01100",
    "K": "10001 10010 10100 11000 10100 10010 10001",
    "L": "10000 10000 10000 10000 10000 10000 11111",
    "M": "10001 11011 10101 10101 10001 10001 10001",
    "N": "10001 11001 10101 10011 10001 10001 10001",
    "O": "01110 10001 10001 10001 10001 10001 01110",
    "P": "11110 10001 10001 11110 10000 10000 10000",
    "Q": "01110 10001 10001 10001 10101 10010 01101",
    "R": "11110 10001 10001 11110 10100 10010 10001",
    "S": "01111 10000 10000 01110 00001 00001 11110",
    "T": "11111 00100 00100 00100 00100 00100 00100",
    "U": "10001 10001 10001 10001 10001 10001 01110",
    "V": "10001 10001 10001 10001 10001 01010 00100",
    "W": "10001 10001 10001 10101 10101 11011 10001",
    "X": "10001 10001 01010 00100 01010 10001 10001",
    "Y": "10001 10001 01010 00100 00100 00100 00100",
    "Z": "11111 00001 00010 00100 01000 10000 11111",
    "0": "01110 10001 10011 10101 11001 10001 01110",
    "1": "00100 01100 00100 00100 00100 00100 01110",
    "2": "01110 10001 00001 00010 00100 01000 11111",
    "3": "11110 00001 00001 01110 00001 00001 11110",
    "4": "00010 00110 01010 10010 11111 00010 00010",
    "5": "11111 10000 10000 11110 00001 00001 11110",
    "6": "01110 10000 10000 11110 10001 10001 01110",
    "7": "11111 00001 00010 00100 01000 01000 01000",
    "8": "01110 10001 10001 01110 10001 10001 01110",
    "9": "01110 10001 10001 01111 00001 00001 01110",
    ".": "0 0 0 0 0 0 1", ",": "0 0 0 0 0 1 1",
    ":": "0 0 1 0 0 1 0", "-": "000 000 000 111 000 000 000",
    "?": "01110 10001 00001 00010 00100 00000 00100",
    "/": "00001 00001 00010 00100 01000 10000 10000",
    " ": "",
}
LOWER = {
    "a": "00000 00000 01110 00001 01111 10001 01111",
    "b": "10000 10000 10110 11001 10001 10001 11110",
    "c": "00000 00000 01111 10000 10000 10000 01111",
    "d": "00001 00001 01101 10011 10001 10001 01111",
    "e": "00000 00000 01110 10001 11111 10000 01111",
    "f": "00111 01000 01000 11110 01000 01000 01000",
    "g": "00000 00000 01111 10001 10001 01111 00001 01110",
    "h": "10000 10000 10110 11001 10001 10001 10001",
    "i": "00100 00000 01100 00100 00100 00100 01110",
    "j": "00010 00000 00110 00010 00010 00010 10010 01100",
    "k": "10000 10000 10010 10100 11000 10100 10010",
    "l": "01100 00100 00100 00100 00100 00100 01110",
    "m": "00000 00000 11010 10101 10101 10101 10001",
    "n": "00000 00000 10110 11001 10001 10001 10001",
    "o": "00000 00000 01110 10001 10001 10001 01110",
    "p": "00000 00000 11110 10001 10001 11110 10000 10000",
    "q": "00000 00000 01111 10001 10001 01111 00001 00001",
    "r": "00000 00000 10110 11001 10000 10000 10000",
    "s": "00000 00000 01111 10000 01110 00001 11110",
    "t": "01000 01000 11110 01000 01000 01001 00110",
    "u": "00000 00000 10001 10001 10001 10011 01101",
    "v": "00000 00000 10001 10001 10001 01010 00100",
    "w": "00000 00000 10001 10001 10101 10101 01010",
    "x": "00000 00000 10001 01010 00100 01010 10001",
    "y": "00000 00000 10001 10001 10001 01111 00001 01110",
    "z": "00000 00000 11111 00010 00100 01000 11111",
}
TONE_MARKS = {"\u0301": 1, "\u0300": 2, "\u0309": 3, "\u0303": 4, "\u0323": 5}
SHAPE_MARKS = {"\u0302": "circ", "\u0306": "breve", "\u031b": "horn"}
ADV = 620
PAGE_W = 595
PAGE_H = 842

PAGES = {
    "tcvn3": [
        ("ĐỘ LỆCH CỦA THƯỚC", "Ước lượng độ rộng của vết phấn theo vạch chia.",
         "Đặt đầu thước ở mép trái rồi đọc đến mép phải.",
         "Thử đo lại khi thước bị nghiêng về phía bảng."),
        ("CHÙM SÁNG HẸP", "Đưa tấm bìa có khe nhỏ đến gần ngọn đèn.",
         "Nhận xét bề rộng vệt sáng ở hai đầu hành lang.",
         "Nếu dời màn hứng ra xa thì vệt sáng đổi thế nào?"),
        ("ĐƯỜNG ĐI CỦA NƯỚC", "Rót nước chậm vào cốc hẹp đặt trên mặt phẳng.",
         "Đánh dấu mực nước mới sau mỗi lượt rót.",
         "Hãy so độ chênh giữa hai dấu liên tiếp."),
        ("HÌNH VUÔNG LỆCH GÓC", "Vẽ hình vuông lên giấy rồi gấp qua hai đỉnh đối diện.",
         "Mở tờ giấy và nhận xét độ dài hai đoạn vừa tạo.",
         "Đổi vị trí góc gấp nhưng giữ nguyên cạnh."),
        ("KHE HỞ GIỮA HAI TẤM", "Luồn dải giấy mỏng vào khe giữa hai miếng gỗ.",
         "Thêm từng lớp giấy đến khi dải giấy không lọt.",
         "Giải thích vì sao không được đẩy quá mạnh."),
        ("ĐIỂM TỰA CỦA THANH", "Đặt vật nhẹ ở một đầu và giữ yên thanh ngang.",
         "Dịch điểm tựa về phía đầu thanh có vật nặng.",
         "Bỏ tay ra rồi nhận xét đầu nào hạ xuống."),
        ("VẠCH MÀU TRÊN ĐĨA", "Đánh dấu một vạch đỏ sát viền của chiếc đĩa.",
         "Quay đĩa đều và đếm số lần vạch đi ngang mắt.",
         "Đổi sang đĩa rộng hơn và lặp lại phép thử."),
        ("MẶT GƯƠNG ĐẶT THẤP", "Đặt gương sát sàn và hướng mặt gương về phía cửa.",
         "Hạ thấp mắt cho đến khi nhìn rõ mép cửa.",
         "Ghi độ cao mắt và khoảng cách đến gương."),
    ],
    "vni": [
        ("ĐƯỜNG GẤP TRÊN BẢN ĐỒ", "Gập góc bản đồ sao cho hai mép dọc trùng nhau.",
         "Mở bản đồ và tìm điểm nằm giữa nếp gấp mới.",
         "Hãy đánh dấu vị trí đó bằng bút chì mềm."),
        ("BỀ MẶT CỦA VIÊN SỎI", "Thả viên sỏi vào bình chia độ có sẵn nước.",
         "Đọc vạch mới khi mặt nước đã đứng yên.",
         "Lấy sỏi ra và đối chiếu với vạch ban đầu."),
        ("SỢI DÂY DƯỚI ÁNH NẮNG", "Căng một sợi dây giữa hai cọc thấp trên sân.",
         "Đo bóng của dây trước khi đổi chiều của cọc.",
         "Lặp lại vào buổi chiều và so hai kết quả."),
        ("ĐỘ DỐC CỦA MÁNG GỖ", "Nâng một đầu máng lên cao hơn đầu còn lại.",
         "Đặt viên bi sát mép trên rồi buông nhẹ tay.",
         "Giữ nguyên viên bi khi tăng độ dốc của máng."),
        ("HỘP GIẤY VÀ QUẢ CẦU", "Đặt quả cầu giấy giữa đáy hộp không có nắp.",
         "Đẩy hộp về phía trước bằng hai ngón tay.",
         "Nhận xét quả cầu dịch theo hướng nào."),
        ("KHOẢNG TRỐNG DƯỚI CẦU", "Đo khoảng trống từ mặt nước tới đáy cây cầu.",
         "Đổi vị trí thước nhưng không chạm mặt nước.",
         "Giải thích kết quả khi thước không thẳng đứng."),
        ("ĐƯỜNG VIỀN CỦA LÁ", "Trải chiếc lá lên giấy ô vuông rồi đồ lại mép.",
         "Đếm riêng những ô mà viền lá đi qua.",
         "So kết quả khi đổi sang tờ giấy ô nhỏ hơn."),
        ("HƠI NƯỚC BÁM TRÊN NẮP", "Úp nắp trong lên miệng bình có nước ấm.",
         "Đợi một lát rồi quan sát giọt nước xuất hiện.",
         "Dự đoán điều gì xảy ra khi nắp nóng hơn."),
    ],
}


def stream(content):
    return (f"<< /Length {len(content)} >>\nstream\n".encode("ascii")
            + content + b"\nendstream")


class Document:
    def __init__(self):
        self.objects = []

    def put(self, value):
        self.objects.append(value.encode("ascii") if isinstance(value, str) else value)
        return len(self.objects)

    def render(self):
        out = bytearray(b"%PDF-1.4\n%\xb5\xb6\xb7\xb8\n")
        offsets = [0]
        for index, data in enumerate(self.objects, 1):
            offsets.append(len(out))
            out.extend(f"{index} 0 obj\n".encode("ascii") + data + b"\nendobj\n")
        xref = len(out)
        out.extend(f"xref\n0 {len(offsets)}\n0000000000 65535 f \n".encode("ascii"))
        for offset in offsets[1:]:
            out.extend(f"{offset:010} 00000 n \n".encode("ascii"))
        out.extend(f"trailer\n<< /Size {len(offsets)} /Root 1 0 R >>\n"
                   f"startxref\n{xref}\n%%EOF\n".encode("ascii"))
        return bytes(out)


def polygon(vertices, dx=0, dy=0):
    x, y = vertices[0]
    lines = [f"{x + dx} {y + dy} m"]
    lines.extend(f"{x + dx} {y + dy} l" for x, y in vertices[1:])
    return " ".join(lines) + " h f\n"


def marks(shape, tone, top, dx=0):
    if shape == "circ":
        yield polygon([(130, 4), (272, 145), (322, 145), (467, 4),
                       (395, 4), (298, 85), (202, 4)], dx, top)
    elif shape == "breve":
        yield polygon([(122, 127), (186, 127), (233, 66), (365, 66),
                       (416, 126), (479, 126), (412, 4), (188, 4)], dx, top)
    elif shape == "horn":
        yield polygon([(518, -167), (565, -124), (565, -29),
                       (625, -29), (625, -140), (568, -200)], dx, top)
    y = top + (158 if shape in {"circ", "breve"} else 33)
    strokes = {
        1: [(304, 2), (404, 109), (481, 109), (374, 2)],
        2: [(121, 109), (199, 109), (305, 2), (231, 2)],
        3: [(175, 49), (200, 119), (364, 119), (419, 75), (402, 32),
            (316, 0), (244, 0), (324, 55), (332, 72), (247, 72), (235, 49)],
        4: [(107, 47), (193, 108), (255, 108), (363, 64),
            (436, 111), (497, 111), (390, 4), (338, 4),
            (222, 57), (153, 4), (99, 4)],
    }
    if tone == 5:
        yield f"{264 + dx} -112 70 67 re f\n"
    elif tone:
        yield polygon(strokes[tone], dx, y)


def glyph(ch):
    shape = ""
    tone = 0
    if ch in ("đ", "Đ"):
        base = {"đ": "d", "Đ": "D"}[ch]
        yield ("322 580 297 67 re f\n" if ch == "đ"
               else "0 326 258 69 re f\n")
    else:
        base, *combining = ud.normalize("NFD", ch)
        for mark in combining:
            if mark in TONE_MARKS:
                tone = TONE_MARKS[mark]
            elif mark in SHAPE_MARKS:
                shape = SHAPE_MARKS[mark]
            else:
                raise ValueError(f"Unknown glyph mark U+{ord(mark):04X}")
    rows = (LOWER[base] if base in LOWER else CAPS[base]).split()
    for y, row in enumerate(rows):
        if base == "i" and tone and y == 0:
            continue
        for x, filled in enumerate(row):
            if filled == "1":
                yield f"{40 + x * 102} {(6 - y) * 98} 102 98 re f\n"
    top = 730 if base.isupper() or base in "dblhkf" else 520
    yield from marks(shape, tone, top)


def encode(text, group):
    if group == "vni":
        return bytes(ord(c) for ch in text for c in VNI.get(ch, ch))
    return bytes(ord(TCVN.get(ch.lower(), ch)) if ord(ch) >= 128 else ord(ch) for ch in text)


def font_runs(text, group):
    if group != "tcvn3":
        return [(0, text)]
    # TCVN3 fonts including the H face use the same encoded accent bytes;
    # uppercase Unicode in mixed case still needs the H face for those bytes.
    from itertools import groupby
    uppercase_line = not any(ch.islower() for ch in text)
    return [(int(caps), "".join(run)) for caps, run in groupby(
        text, lambda ch: uppercase_line or (ch.isupper() and ch.lower() in TCVN))]


def add_font(pdf, name, needed, group, caps=False):
    inverse = {ord(encoded): ch for ch, encoded in TCVN.items()}
    fixed = dict(zip(map(ord, "ñÑôÔöÖ"), "đĐơƠưƯ", strict=True))
    fixed.update({ord(enc): ch for ch, enc in VNI_SINGLETONS.items()})
    procs, differences, widths = [], [], {}
    for byte in sorted(needed):
        ch = (inverse.get(byte, chr(byte)) if group == "tcvn3"
              else fixed.get(byte, chr(byte)))
        if caps:
            ch = ch.upper()
        advance = ADV
        if group == "vni" and byte in OVER and byte not in fixed:
            advance = 0
            shape, tone = OVER[byte]
            # Both lower- and upper-case overlays clear even tall glyphs,
            # e.g. Ĩ and ề. Their ink must reach left of their origin.
            art = marks(shape, tone, 732, -ADV)
        else:
            art = glyph(ch)
        body = f"{advance} 0 -650 -200 645 1120 d1\n" + "".join(art)
        ref = pdf.put(stream(body.encode("ascii")))
        code = f"raw{byte:02X}"
        procs.append(f"/{code} {ref} 0 R")
        differences.append(f"{byte} /{code}")
        widths[byte] = advance
    first, last = min(needed), max(needed)
    width_list = " ".join(str(widths.get(c, 0)) for c in range(first, last + 1))
    ref = pdf.put(f"<< /Type /Font /Subtype /Type3 /Name /{name} /BaseFont /{name} "
                  "/FontBBox [-650 -200 645 1120] /FontMatrix [.001 0 0 .001 0 0] "
                  f"/CharProcs << {' '.join(procs)} >> "
                  f"/Encoding << /Type /Encoding /BaseEncoding /WinAnsiEncoding "
                  f"/Differences [{' '.join(differences)}] >> "
                  f"/FirstChar {first} /LastChar {last} /Widths [{width_list}] "
                  "/Resources << >> >>")
    return ref, widths


def create(group):
    pdf = Document()
    assert pdf.put("<< /Type /Catalog /Pages 2 0 R >>") == 1
    pdf.put("")
    lines = PAGES[group]
    sets = [set(), set()]
    for page in lines:
        for text in page:
            assert text == ud.normalize("NFC", text)
            for caps, run in font_runs(text, group):
                sets[caps].update(encode(run, group))
    base, widths = add_font(pdf, ".VnR4Grid" if group == "tcvn3" else "VNI-R4Grid",
                            sets[0], group)
    heading, head_widths = (add_font(pdf, ".VnR4GridH", sets[1], group, caps=True)
                            if group == "tcvn3" else (base, widths))
    pages, ids = [], []
    for page_index, page in enumerate(lines, 1):
        contents, regions = [], []
        for i, text in enumerate(page):
            if i == 0:
                size, baseline, color = 18, 119, "0.12 0.27 0.38"
            else:
                size, baseline, color = 14, 143 + i * 27, "0 0 0"
            left = 46
            runs = [(cap, encode(run, group)) for cap, run in font_runs(text, group)]
            advance = sum((head_widths if cap else widths)[b] for cap, raw in runs for b in raw)
            right = round(left + size * advance / 1000, 3)
            assert right < PAGE_W - 36, text
            text_ops = " ".join(f"/F{cap + 1} {size} Tf <{raw.hex().upper()}> Tj"
                                for cap, raw in runs)
            contents.append(f"BT {color} rg 1 0 0 1 {left} {PAGE_H - baseline} Tm {text_ops} ET")
            regions.append({"id": f"{group}-{page_index:02d}-{i + 1}",
                            "type": "text", "bbox_pt": [left, round(baseline - size * 1.12, 3),
                                                         right, round(baseline + size * .2, 3)],
                            "text": text, "source": "text-layer-converted"})
        content = pdf.put(stream("\n".join(contents).encode("ascii")))
        ids.append(pdf.put(f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 {PAGE_W} {PAGE_H}] "
                           f"/Resources << /Font << /F1 {base} 0 R /F2 {heading} 0 R >> >> "
                           f"/Contents {content} 0 R >>"))
        pages.append({"page": page_index, "width_pt": PAGE_W, "height_pt": PAGE_H,
                      "text": "\n".join(page), "source": "text-layer-converted",
                      "regions": regions})
    pdf.objects[1] = (f"<< /Type /Pages /Count {len(ids)} "
                      f"/Kids [{' '.join(f'{ref} 0 R' for ref in ids)}] >>").encode("ascii")
    return pdf.render(), pages


def verify(pdf_bytes, group, pages):
    import pymupdf

    vni_expected = {ch: bytes.fromhex(raw) for row in VNI_REFERENCE.split()
                    for ch, raw in [row.split(":")]}
    assert len(vni_expected) == len(set(vni_expected.values())) == 134
    assert set(vni_expected) == {ch for ch in VNI if ord(ch) > 127}
    for ch, expected in vni_expected.items():
        assert encode(ch, "vni") == expected, f"VNI U+{ord(ch):04X}"
    assert b"/ToUnicode" not in pdf_bytes and b"/Subtype /Image" not in pdf_bytes
    assert b"/Subtype /Type3" in pdf_bytes
    # Distinct fixed anchors, not constructed from the fixture's own labels.
    if group == "tcvn3":
        assert encode("Nước tiếng Việt", group) == b"N\xad\xedc ti\xd5ng Vi\xd6t"
    else:
        assert encode("Nước tiếng Việt", group) == b"N\xf6\xf4\xf9c tie\xe1ng Vie\xe4t"
    # Validate structure, and verify each labeled region renders visible ink
    # without calling any extractor, OCR, or inference candidate.
    with pymupdf.open(stream=pdf_bytes, filetype="pdf") as doc:
        assert len(doc) == len(pages)
        for page, expected in zip(doc, pages, strict=True):
            assert (page.rect.width, page.rect.height) == (PAGE_W, PAGE_H)
            lines = re.findall(rb"BT (.*?) ET", page.read_contents())
            assert len(lines) == len(expected["regions"])
            for ops, region in zip(lines, expected["regions"], strict=True):
                encoded = re.findall(rb"/F([12]) \d+ Tf <([0-9A-F]+)> Tj", ops)
                assert [(int(face) - 1, bytes.fromhex(code.decode("ascii")))
                        for face, code in encoded] == [
                            (cap, encode(run, group))
                            for cap, run in font_runs(region["text"], group)]
                raw = b"".join(bytes.fromhex(code.decode("ascii")) for _, code in encoded)
                assert raw == encode(region["text"], group)
                assert any(n >= 0x80 for n in raw)
                assert region["text"].encode("utf-8") not in page.read_contents()
                clip = pymupdf.Rect(region["bbox_pt"])
                pixels = page.get_pixmap(clip=clip, colorspace=pymupdf.csGRAY, alpha=False)
                ink = sum(n < 200 for n in pixels.samples)
                assert ink > 100, (group, page.number, region["id"], ink)
        print(f"{group}: {len(doc)} pages, {sum(len(p['regions']) for p in pages)} "
              f"regions; encoded bytes and visible ink validated")
    return pymupdf.__version__


def write_exclusive(path, data):
    with path.open("xb") as f:
        f.write(data)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", required=True, type=Path)
    args = parser.parse_args()
    output = []
    for group in PAGES:
        pdf, pages = create(group)
        pymupdf_version = verify(pdf, group, pages)
        name = f"{group}.pdf"
        item = {"file": f"legacy/{name}", "group": group,
                "sha256": hashlib.sha256(pdf).hexdigest(), "pages": pages,
                "generator": f"CPython {sys.version.split()[0]}; own PDF 1.4 writer; "
                             f"PyMuPDF {pymupdf_version} for structural/render validation only"}
        output.append((name, pdf, item))
    for name in [*(record[0] for record in output), "expected.json"]:
        if (args.out / name).exists():
            raise FileExistsError(args.out / name)
    args.out.mkdir(parents=True, exist_ok=True)
    for name, pdf, _ in output:
        write_exclusive(args.out / name, pdf)
    labels = {"schema": 1, "coordinate_origin": "top-left PDF page",
              "coordinate_unit": "pt", "documents": [record[2] for record in output]}
    write_exclusive(args.out / "expected.json",
                    (json.dumps(labels, ensure_ascii=False, indent=2) + "\n").encode("utf-8"))


if __name__ == "__main__":
    main()
