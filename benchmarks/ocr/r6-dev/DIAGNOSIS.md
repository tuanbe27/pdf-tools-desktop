# R6 bước 1: chẩn đoán trên DEV R5

Không đổi engine. R5 là một nội dung tổng hợp xuất bốn bản ghép cặp.
JetBrains Mono: bốn lỗi trong dòng thêm số 1 trước phân số. Font Windows:
bốn ca tương ứng thêm g. Đối chứng là bốn phân số đứng riêng mỗi bản.

Kiểm pixel từng crop: tất cả ca sai (trang 2, 4, 6, 8 mỗi bản) có dải
mực sát mép trái, tách khỏi tử/mẫu và vạch bởi cột trắng, giao hộp chữ
“Tỷ phần bằng”. JetBrains: dải rộng 1–2 px, 15–30 px mực đậm; font Windows:
rộng 9–10 px, 73–95 px mực đậm. Không phải ngoặc, dấu bằng hay vạch kéo dài.
Không có dải đó trong 16 ảnh đứng riêng. Tọa độ và SHA từng ảnh thử:
[crops.json](../evidence/r6-dev-diagnosis/crops.json).

Chỉ thay mép trái ảnh R5 (144 dpi), không đổi model, không sửa LaTeX.
Đối chứng mask-prose che dải tới biên chữ liền trước, giữ kích thước.
Chấm exact trên phân số nguyên tự soạn, tách từng bản:

| Cấu hình | JetBrains / Lưu PDF | JetBrains / Print | Windows / Lưu PDF | Windows / Print |
|---|---:|---:|---:|---:|
| Gốc 8 pt (lặp lại LaTeX thô R5) | 4/8 | 4/8 | 4/8 | 4/8 |
| Mép trái chừa 4 pt | 8/8 | 8/8 | 4/8 | 4/8 |
| Mép trái chừa 2 pt | 8/8 | 8/8 | 8/8 | 8/8 |
| Mép trái không chừa | 8/8 | 8/8 | 8/8 | 8/8 |
| Che dải mực, giữ kích thước | 8/8 | 8/8 | 8/8 | 8/8 |

Lề 4 pt trên Windows còn mảnh chữ, model đổi sang 1/5/ξ. Giữ kích
cỡ ảnh mà bỏ mực vẫn sửa đủ bốn ca mỗi bản: nguyên nhân là mực lọt
vào crop trên DEV này, không có bằng chứng model tự chèn khi ảnh sạch.
Không bỏ hệ số hoặc hỗn số thật bằng hậu xử lý. DEV R5 chưa có hỗn số
thật và không đại diện cho biểu thức khác hay bản scan. Bản Lưu PDF có
ánh xạ đầy đủ; bản Print có ca thiếu ánh xạ, cần ghi chưa kiểm chéo.

Windows 11 24H2 build 26100.10251, Ryzen 7 8845HS, RAM 15.927.148.544 B;
EXE R5 và +M INT8/ORT đã khóa R5, 1 tiến trình (2 intra/1 inter).
Batch 160 ảnh, RAM rảnh trước nạp 2.178.998.272 B; đỉnh tuyệt đối của
con 1.034.641.408 B. Kiểm hash 364,90 ms, nạp 1.593,50 ms;
P50/P95/max sau nạp 439,84/789,57/800,95 ms.
[Dự đoán thô](../evidence/r6-dev-diagnosis/plusm.json).

Tái chạy chẩn đoán chỉ trên DEV R5, dùng Python có Pillow:

    python -B benchmarks/ocr/r6-dev/ablate-left.py R5_EVIDENCE R5_RUNTIME NEW_OUTPUT
