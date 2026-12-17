# Fixture hồi quy R5: sáu đích ToUnicode sai định dạng

[r5-six-malformed-ranges.pdf](r5-six-malformed-ranges.pdf), 6.850 byte,
SHA-256: 75376e88ed66bfb4849c5ee9d4420775553da7ea38c3fc2a808ccb468072b77e.

Một trang PDF tự soạn, font Type0 JetBrains Mono (SIL Open Font License 1.1,
nguồn upstream https://github.com/JetBrains/JetBrainsMono). Chỉ nhúng tập
con font tự do như một phần của tài liệu, không phân phối tệp font riêng.
JetBrainsMono-Regular.ttf dùng để tạo lại có SHA-256
a0bf60ef0f83c5ed4d7a75d45838548b1f6873372dfac88f71804491898d138f.
Không dùng Arial, PDF gốc R4 hay dữ liệu người dùng.

Nội dung mong đợi: Van ban thu nghiem CMap. ToUnicode có mục hợp lệ cho mọi
CID đang được vẽ, sau đó là đúng sáu dải đích 5 chữ số hex ngoài BMP
từ chẩn đoán R4. Không glyph đang vẽ thuộc sáu dải. Bộ đọc R4 ghi
24/24 glyph BrokenCmap và nguồn ocr-text; lopdf::extract_text thất bại
1/1 trang. MuPDF 1.28.6 đọc lại đúng văn bản; không tính điểm từ bản
sao chẩn đoán R4 đã sửa.

Tạo lại bằng Python 3.12 và PyMuPDF 2.1 đã cài ngoại tuyến:
    python -B generate_r5_broken_cmap.py DUONG_DAN_TTF DUONG_DAN_PDF_MOI
Hai lần độc lập cho hash trùng. Test Rust đọc fixture sẽ vào bước 3,
sau khóa holdout; bước 1b không sửa bộ đọc.
