# Holdout R6 khóa trước khi sửa engine

Ba DOCX tổng hợp có nội dung khác nhau: quan sát ánh sáng, đo chuyển
động và hình học. Mỗi DOCX có 24 công thức OMML trên 4 trang, 12 nội
dòng và 12 đứng riêng; hai bản PDF xuất ghép cặp, không phải hai tài
liệu độc lập. Có hỗn số thật, ca có số 0 đứng trước phân số, phân số
lồng một cấp, mũ/chỉ số, căn, chữ Hy Lạp, vectơ, dấu âm, dấu phẩy
thập phân. Font thân bài: Times New Roman, Arial, Calibri, JetBrains Mono.
Không tuyên bố mọi biểu thức đều khác nhau giữa các tài liệu.

[expected.json](expected.json) gồm đáp án từ nguồn tự soạn, vị trí
từ raster 144 dpi qua các ô tác giả định trước, SHA-256 của từng
PDF và DOCX. SHA-256 manifest:
25d0e0a333a628343660b3481c70fae8e49e2304294513f49bd9d719c0d8bcb2.

Word 2024 16.0.17932.20670 trên Windows 11 24H2 26100.10251;
Lưu dưới dạng PDF và Microsoft Print to PDF. Không trích lớp chữ,
không OCR và không đo engine khi dựng. DOCX/PDF giữ riêng dưới
target/r6-sealed-inputs; không commit PDF nhúng font Windows.

Các bước tái tạo lưu tại đây: generate.py, export.ps1, freeze-layout.py.
Bản dựng mới không được dùng thay bản đã khóa nếu SHA-256 không khớp.
Giữ nguyên lịch sử từ commit này; bước 7 chạy đúng một lượt.
