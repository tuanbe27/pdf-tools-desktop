# Kiểm chéo ký tự trên DEV R5 (bước 3)

| Tệp | Lỗi đổi nghĩa bắt được | Báo nhầm | Chưa kiểm chéo |
|---|---:|---:|---:|
| JetBrains Mono · Lưu PDF | 4/4 | 0/4 | 0/8 |
| JetBrains Mono · Print to PDF | 0/4 | 0/4 | 4/8 |
| Font Windows · Lưu PDF | 4/4 | 0/4 | 0/8 |
| Font Windows · Print to PDF | 0/4 | 0/4 | 4/8 |

Mỗi bản 4/8 công thức đúng trước khi sửa crop. Không đếm “chưa kiểm
chéo” là cảnh báo đổi nghĩa. So số lần xuất hiện của từng ký tự, không
chứng minh cấu trúc. Không gán một vị trí cụ thể khi thiếu chứng cứ:
nếu ký tự lặp, tô tất cả vị trí có thể liên quan. Không sửa dự đoán.
SHA-256 buộc +M và màn soát dùng đúng cùng ảnh. Raster tạo lại không
trùng byte với ảnh lưu từ R5, nên đã chạy lại +M trên DEV, không gán
hash cũ sang các ảnh mới. Có khác lệnh trình bày, nhưng cả bốn lỗi mỗi
bản vẫn là chèn tiền tố 1 hoặc g. Tách bốn phép đo ghép cặp.

Chạy lại chỉ trên DEV: python -B benchmarks/ocr/r6-dev/check-dev.py
EXE R5_LOCAL_PDFS NEW_OUTPUT. Bằng chứng gồm LaTeX +M nguyên vẹn,
SHA-256 crop, thời gian từng vùng và kết quả kiểm chéo theo ID.
