# Thu lề crop cạnh chữ trên DEV (bước 5)

Khi hộp chữ tốt giao theo trục dọc và nằm trong lề cũ, thu cạnh đó
về tối đa 2 pt, chừa 0,5 pt sau mép chữ nếu có chỗ. Không cắt vào
hộp công thức (đã gồm glyph và thanh phân số), nên giữ số nguyên
thật trong vùng hỗn số. Mép trên/dưới và vùng không có chữ cạnh giữ
lề 8 pt. Không đổi mặc định, chỉ chạy với --formula-check. Ca DEV
cho lề 4 pt còn dính mực; lề 0 pt không tăng độ đúng và bỏ đệm.

| PDF DEV R5 | +M gốc → crop mới | Lỗi nghĩa gốc → mới | Đỉnh con tuyệt đối (B) | Nạp / P50 / P95 (ms) |
|---|---:|---:|---:|---:|
| JetBrains · Lưu PDF | 4/8 → 8/8 | 4 → 0 | 1034878976 | 1035,19 / 416,10 / 420,50 |
| JetBrains · Print | 4/8 → 8/8 | 4 → 0 | 1034797056 | 1096,20 / 415,03 / 420,63 |
| Windows · Lưu PDF | 4/8 → 8/8 | 4 → 0 | 1035472896 | 997,33 / 415,37 / 428,88 |
| Windows · Print | 4/8 → 8/8 | 4 → 0 | 1034964992 | 1014,94 / 415,41 / 425,05 |

Windows 11 24H2 26100.10251/Ryzen 7 8845HS; cùng +M INT8/ORT
1.32.0, renderer 144 dpi, một tiến trình +M cho mỗi bản. Tách lượt
nạp model. Cả bốn PDF giữ 8/8 vùng phát hiện. Không cảnh báo nhầm
8 công thức đúng mỗi bản. Hai bản Print vẫn 4/8 chưa kiểm chéo,
không đánh đồng không cảnh báo với xác nhận an toàn.

Cấu hình loại nằm trong DIAGNOSIS.md. Bằng chứng +M và cửa sổ chọn
theo hộp glyph: ../evidence/r6-step5/. Hỗn số dùng test vị trí và
DEV Word bước 4; không mở holdout để chọn lề.
