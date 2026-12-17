# OCR vòng 3, bước F: nhắc soát vùng trộn chữ và công thức

Chỉ trong `ocr-vie ... --suggestions`, màn soát nhắc người đọc đối chiếu ảnh và cân nhắc cắt riêng biểu thức để tự soát. Không tự cắt, đổi bộ nhận dạng, sửa nội dung hay thay điểm. Không nhúng engine D, không phụ thuộc công thức E. Gợi ý sửa từng ký tự của bước B vẫn phải được chọn riêng.

Quy tắc cố định trước lượt chạy: trên văn bản OCR thô, cờ ký hiệu bật nếu thấy biểu thức so sánh/gán giữa hai ký tự chữ/số; hoặc có ít nhất hai toán tử và tỷ lệ ký tự Toán (số, toán tử, Hy Lạp hoặc ngoặc) ≥25% trên ký tự không trắng; hoặc chứa ký tự khoa học chỉ định, ít nhất ba ký tự Toán và tỷ lệ ≥20%. Cờ confidence bật nếu ít nhất ba ký tự đã căn khớp với đầu ra có confidence dưới 95 và chúng chiếm ≥18% ký tự không trắng. Không dùng ngưỡng này làm bằng chứng vùng nào đúng/sai. Test tổng hợp bao gồm dòng thường, mã phiên bản, biểu thức, confidence thấp và giao nhau. Không chạy hay đọc holdout vòng 3.

## Chạy lại trên dev bằng Windows EXE

Mỗi bộ một lượt với `--scan --suggestions`, cùng Windows 11 build 26100/Ryzen 7 8845HS/Node 24.13.1/Tesseract.js và core 7.0.0/vie 4.0.0 trong B. Một worker. RSS cao nhất lấy mẫu mỗi 25 ms của Node và worker; chưa gồm Rust, GDI+ và trình duyệt. Median/P95 (nearest rank) tính từng vùng, không gộp nạp và phóng ảnh.

| Bộ dev | Có nhắc ký hiệu | Có nhắc confidence thấp | Tiền xử lý (ms/lô) | Nạp (ms) | OCR p50/P95 (ms/vùng) | RSS lấy mẫu (MiB) |
|---|---:|---:|---:|---:|---:|---:|
| Hồi quy 36 | 0/36 | 0/36 | 245 | 220,17 | 73,73 / 111,01 | 120,09 |
| Toán–Lý 32 | 2/32 | 0/32 | 78 | 159,10 | 30,82 / 42,91 | 120,19 |

Chỉ hai dòng H10 (rõ và chữ nhỏ) được nhắc vì biểu thức gán. Bộ dev không có trường hợp đạt ngưỡng nhắc confidence thấp, tình huống này chỉ được kiểm qua Node unit test tổng hợp. Đây là số lần nhắc, không phải điểm nhận dạng hay đánh giá chất lượng phân loại.

Hai đầu ra `predictions.json` và `projection.json` giữ **đúng từng byte như B** ở cả hai bộ; tránh lặp dữ liệu trong Git. [Dự đoán thô, phép chiếu giả định và điểm gốc](../r3-text-b/evidence) vẫn là bằng chứng chấm. Bảng SHA-256:

| Bộ | OCR thô | Giả định áp dụng mọi luật |
|---|---|---|
| Hồi quy 36 | `473bd30c1e21a71094cf615fe7057dca8497a062baf6da19ca50d6e4d0df2a5a` | cùng SHA thô |
| Toán–Lý 32 | `77cf1c5a72399aa2c04fb2e32cfe7028184a8ba6de99c374a8f5352cf37c581a` | `c5c160f805d475460aca612147b90ed53d935131230ce0245fe4dd3d7ab985e6` |

Ở thư mục `evidence/`, `review-meta.json` lưu mã lý do từng vùng và `timing.json` lưu lượt replay thật. Chạy lại như lệnh trong [bước B](../r3-text-b/README.md); thêm `--manual-hint` khi gọi `smoke_suggestions.py dev32` để kiểm nhắc H10, không hiện cho H01, ô sửa vẫn giống đầu ra thô. Smoke mặc định không có nhắc. Hai smoke Chrome đều đạt, 0 lỗi script và 0 truy cập HTTP(S).
