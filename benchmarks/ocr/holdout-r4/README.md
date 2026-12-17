# Holdout OCR vòng 4

Bộ tài liệu tổng hợp độc lập gồm **5 nhóm × 8 trang**. Không dùng đề thật hay dữ liệu học sinh; không lấy câu hoặc công thức từ các bộ dev. Holdout vòng 3 đã công bố kết quả và được phép dùng làm **dev** cho vòng 4.

| Nhóm | Nội dung | Giới hạn |
|---|---|---|
| Unicode | Word + Equation/OMML, chữ Việt và công thức | Bản Word gốc lưu cục bộ, không đưa font do Word nhúng vào git |
| TCVN3 | Byte mã cũ, font Type 3 tự tạo, có biến thể chữ hoa | Không tuyên bố tương đương PDF dùng font thương mại |
| VNI | Byte mã cũ, cả dấu hai byte, font Type 3 tự tạo | Không tuyên bố tương đương PDF dùng font thương mại |
| Bố cục | Hai cột, bảng, hình và chú thích | Mẫu tổng hợp; PDF có font Windows giữ cục bộ |
| Scan | PDF chỉ chứa ảnh | Scan mô phỏng, không suy rộng sang ảnh chụp hay scan thật |

`manifest.json` khóa cả SHA-256 của JSON nhãn; trong mỗi JSON nhãn có SHA-256 của nguyên tệp PDF. Thứ tự các phần tử vùng là thứ tự đọc chuẩn; tọa độ tính bằng điểm PDF, gốc trái trên, dạng `[trái, trên, phải, dưới]`. Mỗi công thức có câu LaTeX chuẩn. Trường nguồn là kỳ vọng của đường định tuyến, không phải dự đoán. Nội dung chưa được dùng để chọn tham số hoặc kiểm thử bộ lấy chữ, OCR hay model.

```powershell
python benchmarks/ocr/holdout-r4/verify.py
# Trên checkout không có hai bản PDF chỉ lưu cục bộ; không dùng cờ này trước phép đo:
python benchmarks/ocr/holdout-r4/verify.py --allow-missing-local
```

Khóa nhãn và PDF trước khi viết engine. Trước lần chạy chính thức phải kiểm đúng hash PDF, khóa hash EXE/model/runtime/tham số trong commit riêng và ghi nguyên dự đoán. Không tự tái xuất hay thay thế PDF thiếu, không chạy lại holdout để chỉnh ngưỡng. Các script tạo PDF chỉ dùng để xác minh nguồn và tái tạo phương pháp, không tham gia chấm hoặc làm phụ thuộc của app.
