# Holdout R7 độc lập, khóa trước đổi engine

Ba tài liệu Word tự soạn: truyền âm, vườn trường, bình giữ nhiệt.
Mỗi tài liệu có 24 công thức OMML (12 nội dòng, 12 đứng riêng),
4 trang và hai bản PDF ghép cặp; không gộp hai cách xuất. Mỗi tài
liệu có năm cặp đối chứng mang mã control, gồm phạm vi số mũ, dấu
âm, căn, chỉ số và hỗn số so với phép nhân một số với phân số.
Có thêm 0 đứng trước phân số, dấu phẩy thập phân, chữ Hy Lạp và
vectơ. Có thân bài Times New Roman, Arial, Calibri, JetBrains Mono.

[expected.json](expected.json) chứa nhãn tác giả, khung theo điểm PDF
từ ảnh 144 dpi (không đọc lớp chữ), SHA-256 của từng PDF và DOCX.
SHA-256 manifest:
b3d0f13627ce16c5811c72851d457dd3f128c9db7242adae3d99d6698243f493.

Word 2024 16.0.17932.20670 trên Windows 11 24H2 26100.10251.
Một bản Lưu dưới dạng PDF, một bản Microsoft Print to PDF mỗi DOCX.
DOCX/PDF chỉ lưu cục bộ ở target/r7-sealed-inputs. Không chạy engine
lúc tạo/khóa. Không thay PDF đã khóa bằng bản tái tạo sai hash.
Dựng bằng generate.py, export.ps1 và freeze-layout.py. Không rebase
hoặc amend sau commit này; chỉ chạy holdout một lần ở bước 8.
