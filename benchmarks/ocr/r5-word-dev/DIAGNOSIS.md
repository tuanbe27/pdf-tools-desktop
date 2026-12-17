# Vòng 5, bước 1 · chẩn đoán BrokenCmap trên DEV R4

## Nguồn và giới hạn của kết luận

Đầu vào tám trang: PDF bố cục R4 SHA-256
`e69360623a76a1ffaeb76f8e6a0f5fd52df43da57f8243f12760e3dd2a43d9bd`.
PDF này **không xuất từ Word**. [Script gốc](../holdout-r4/layout-scan/generate.py)
dựng từng trang bằng PyMuPDF, gọi `subset_fonts()` rồi ghi PDF. Metadata
producer/creator trống. [README gốc](../holdout-r4/layout-scan/README.md)
xác nhận PyMuPDF 2.1 / MuPDF 1.28.6 và Arial Windows. Ca 8/56
không phải bằng chứng Word xuất sai.

## Font và mã bị ảnh hưởng

Một đối tượng font duy nhất dùng chung trên tám trang: object 6,
`JSCDOS+Arial Regular`, `Type0`, `Identity-H`; font con 11
`CIDFontType2`, không có khóa `CIDToGIDMap` rõ ràng.
ToUnicode ở object 7, 13.280 byte giải nén. Codespace 2 byte
`0000–FFFF`, 433 mục bfchar (5 khối), 318 mục bfrange dạng khoảng
(4 khối), 0 bfrange dạng mảng. Có dải ánh xạ ligature
`00BF–00C0 → U+FB01…U+FB02` (một code point mỗi glyph,
không phải chuỗi 'fi' hai ký tự). Không thấy đích UTF-16 hợp lệ
nhiều đơn vị trong CMap này.

Sáu đích ngoài BMP được ghi thành **scalar 5 chữ số hex** thay vì
cặp surrogate UTF-16BE:

| Dải CID | Đích ghi trong PDF |
|---|---|
| 11CD–11D2 | 10780 |
| 11D3–11FC | 10787 |
| 11FD–11FF | 107B2 |
| 1200–1205 | 107B5 |
| 1206–1224 | 1DF00 |
| 1225–122A | 1DF25 |

Các dải phủ 94 CID; **không CID nào trong đó được dùng** trong
3.840 lượt glyph được vẽ. Không tìm thấy CID đang dùng mà thiếu
mục ánh xạ trong stream. Ví dụ glyph đầu trang 1 là `0036`,
đích hợp lệ `0053` ('S'), nhưng đầu ra R4 mang U+FFFD/BrokenCmap.

| Trang | Glyph Arial trong nội dung | Dùng dải đích sai | R4 gắn BrokenCmap |
|---:|---:|---:|---:|
| 1 | 488 | 0 | 488 |
| 2 | 472 | 0 | 472 |
| 3 | 492 | 0 | 492 |
| 4 | 467 | 0 | 467 |
| 5 | 472 | 0 | 472 |
| 6 | 498 | 0 | 498 |
| 7 | 487 | 0 | 487 |
| 8 | 464 | 0 | 464 |

Số đếm lấy từ glyph trong layout JSON R4 và đối chiếu mã 2 byte
trong content stream DEV. Các trang R4 đều chuyển sang OCR.
`lopdf` 0.38.0 `target_string` ở `src/parser/cmap_parser.rs`
chỉ chấp nhận chuỗi theo nhóm 4 hex; đích 5 hex làm parser bỏ
toàn bộ CMap. `Font::from_pdf` chỉ giữ map nếu parse thành công;
không còn mục cho glyph bản thân có mã tốt.

## Đối chứng cục bộ, không đổi bộ đọc

- `--dev-lopdf-plain` trên PDF nguyên SHA: cả 8/8 trang báo
  không trích được lớp chữ.
- MuPDF 1.28.6 trên cùng PDF: trích được chữ cả 8 trang, 0 U+FFFD.
  Chỉ xác nhận lớp chữ dùng được, không tính điểm bố cục từ đối chứng này.
- Trên một bản sao DEV tạm, chỉ đổi sáu đích scalar sang UTF-16BE
  trong stream 7, không đổi nội dung trang hay bộ đọc: cùng
  `--dev-lopdf-plain` trích được 8/8 trang, 0 U+FFFD
  (536/520/540/515/520/546/535/512 ký tự, gồm khoảng trắng/ngắt dòng).
  Không ghi đè mẫu, không lưu dự đoán đã sửa, không ghi bản PDF đối chứng vào Git.
- Đối chứng bổ sung sau khi tìm được PDFium offline (bước 1a):
  PDFium 153.0.7999.0 đọc được chữ trên cả 8 trang của đúng PDF gốc,
  0 U+FFFD. Đếm ký tự nội bộ theo trang: 528/512/532/507/512/538/527/504
  (gồm các dấu phân tách). Không coi đây là số chữ khớp hoặc điểm bố cục.

Kết luận: **lỗi định dạng có sẵn trong PDF PyMuPDF DEV**, còn cách
bộ đọc bỏ cả bảng làm ảnh hưởng lan sang mọi glyph có nội dung tốt.
Chưa có bằng chứng PDF Word có cùng lỗi; dừng trước bước 2 để chốt
cách tách mẫu Word thật khỏi ca hồi quy lỗi cấu trúc này. Không đổi
engine và chưa tạo hay chạy holdout R5.
