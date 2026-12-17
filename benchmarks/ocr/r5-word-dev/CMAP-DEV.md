# Bước 3 · đọc ToUnicode theo từng mục

Windows 11 24H2 build 26100.10251, Ryzen 7 8845HS, lopdf 0.38.0.
Chỉ chạy extract, không OCR. Bản R4 SHA-256
8b0a95b2735e290c4e1dcb68a027c305bba6bbd33bfb543da413ebc92ff396fe;
bản thử bước 3 SHA-256
295f3f1b71871621581f8f224c8ea8e03d68fc9b7a11f6d348eed12e8aa3b246.

| Bộ DEV | Trang text-layer R4 → R5 | Glyph gắn OCR R4 → R5 |
|---|---:|---:|
| Bố cục R4 (PyMuPDF) | 0/8 → 8/8 | 3840 → 0 |
| Unicode R4 (Word) | 8/8 → 8/8 | 0 → 0 |
| Hồi quy 1b sáu đích lỗi | 0/1 → 1/1 | 24 → 0 |
| JetBrains Mono / Lưu PDF | 2/2 → 2/2 | 0 → 0 |
| Arial / Lưu PDF | 2/2 → 2/2 | 0 → 0 |
| JetBrains Mono / Print PDF | 1/2 → 1/2 | 4 → 4 |
| Arial / Print PDF | 1/2 → 1/2 | 4 → 4 |

Mỗi trang R4 bố cục báo sáu cảnh báo cho cùng một CMap dùng chung;
không diễn giải 48 cảnh báo cấp trang thành 48 lỗi độc lập.
Trang dùng lớp chữ không đồng nghĩa với toàn bộ câu hoặc bố cục đúng.
Giữ UTF-16BE và cặp surrogate hợp lệ; một đích 5 chữ số hex không
được suy đoán thành Unicode. Mục không hợp lệ chỉ bỏ phần ánh xạ đó.
usecmap không được phân giải bên ngoài. Hạn 1 MiB là cho parser sau giải nén,
không phải giới hạn RAM cứng của giải nén lopdf. Không thêm phụ thuộc.

Dự đoán theo dòng và thống kê glyph: cmap-dev-evidence.json.
Lệnh tái tạo: compare-cmap-dev.py, chỉ nhận thư mục bằng chứng mới.
Windows cargo test offline với formula-ort: 27/27. Chưa đọc holdout.
