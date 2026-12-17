# Holdout R5 đã khóa, chưa chạy nhận dạng

Bốn PDF chính xác, 8 trang mỗi tệp, 32 lượt trang; hai DOCX tổng hợp cùng
một nội dung độc lập với DEV, xuất mỗi DOCX theo hai cách. Đây là so sánh
ghép cặp giữa các đường xuất, không phải 32 tài liệu độc lập. Không chạy
bộ đọc Gọn PDF, OCR, PDFium text hay công thức khi dựng/khóa.

| Nhóm thân bài | Cách xuất | SHA-256 |
|---|---|---|
| JetBrains Mono (SIL OFL) | Lưu dưới dạng PDF | d509ed62408d98cded7505506c0744f4b4e42c3f3046c486af1a2813c20f4c9e |
| JetBrains Mono (SIL OFL) | Microsoft Print to PDF | 56259b81c0f54f3c0d76b3f2eef2b60c5afe49379d50a623dc4e9039b73430f4 |
| Times New Roman / Arial / Calibri / Cambria | Lưu dưới dạng PDF | a34889b60fbb7c45e7fe2a52a2e5f16148929387e5822aea4ea242017e05cf9c |
| Times New Roman / Arial / Calibri / Cambria | Microsoft Print to PDF | 474752ad1cdcf5cb0c38bdc56605e0c6f9190db1f3deb73fdead8b11e17b7202 |

Nhãn UTF-8 [expected.json](expected.json) có SHA-256
b3e173d416be273e22b27fe6a18fc196826517ef0324abf9714c84743f59fa0a.
Lấy nội dung/LaTeX và thứ tự chuẩn từ DOCX tự soạn; lấy hộp mực từ render
144 dpi theo các cửa sổ vùng đã định dạng, gốc trên trái PDF; không trích
văn bản hoặc dùng đầu ra nhận dạng để gán nhãn. Công thức có đứng riêng
và trong dòng, một phân số mỗi trang. Trang 3 có Symbol, Wingdings và một
mã PUA chủ ý; nhãn PUA mô tả đầu vào, không bảo đảm font Windows vẽ một
ký hiệu có nghĩa. Có cột đôi, bảng, danh sách, chuỗi fi/fl, footnote,
header/footer, text box; không tuyên bố mọi font đã tạo ligature riêng.

Tạo DOCX bằng generate.py; dùng export-word-dev.ps1 với
-ExpectedEquationCount 8 trên Word 16.0.17932.20670 / Windows 11 24H2
build 26100.10251. freeze-layout.py giữ các nhãn theo từng PDF. Khóa bằng
bản Word xuất thực tế ở máy Windows; mọi lần dựng mới không thay cho
bản đã khóa nếu sai hash. DOCX/PDF lưu trong target cục bộ, không vào Git.
Ngay cả DOCX thân chữ JetBrains Mono, Word vẫn dùng Cambria Math,
Cambria, Symbol hoặc Wingdings cho thành phần bắt buộc; không phân phối
các PDF xuất có tài nguyên font Windows. Không gộp hai cách xuất khi chấm.
