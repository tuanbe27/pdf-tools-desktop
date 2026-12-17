# OCR vòng 3, bước B: gợi ý theo ngữ cảnh

Dùng **chính EXE Windows** của OCR Lab sau khi biên dịch. Bật `--scan --suggestions`; ảnh cắt gốc vẫn hiện trong màn soát, chỉ ảnh dùng OCR được phóng 1,5×. Không đổi hành vi mặc định. Chỉ dùng hai bộ dev chữ, không nhận dạng/tham chiếu holdout vòng 3.

| Bộ dev | OCR thô rõ / nhỏ | Thô tổng, lỗi ký tự | Giả định áp dụng mọi gợi ý rõ / nhỏ | Giả định tổng, lỗi ký tự |
|---|---:|---:|---:|---:|
| Hồi quy chữ Việt | 18/18 · 18/18 | **36/36**, 0/2.634 | 18/18 · 18/18 | **36/36**, 0/2.634 |
| Toán–Lý | 10/16 · 10/16 | **20/32**, 15/1.240 | 15/16 · 15/16 | **30/32 (93,75%)**, 4/1.240 |

Hai tệp `predictions.json` OCR thô khớp từng byte với cấu hình `scan15` bước A. `projection.json` là kết quả giả định áp dụng mọi gợi ý đúng như code, không thay tệp thô, không phải OCR tự động hay bản người dùng đã duyệt. Luật không phát sinh đề xuất nào trên hồi quy 36. Trên bộ Toán–Lý có 11 vị trí gợi ý; hai dòng H10 vẫn lỗi về ký hiệu và/hoặc chữ/khoảng trắng. Vì đã chọn quy tắc dựa trên bộ dev, không suy rộng 93,75% sang đề thật. `*-score.json` có bảng lỗi và khoảng tin cậy tách theo chất lượng.

Màu vàng đánh dấu mục có gợi ý hoặc vùng mà confidence ký tự thực do Tesseract trả về dưới 95, sau khi chuỗi ký tự căn khớp hoàn toàn với OCR thô (bỏ qua khoảng trắng khi căn). Không căn được thì không đoán vị trí. Confidence là điểm xếp hạng của engine, không phải xác suất; máy vẫn có thể sai ở vùng không tô. Ngưỡng chỉ ảnh hưởng hiển thị, không đổi dự đoán hay gợi ý. Bản thử ngưỡng 75 cho cùng hai số khớp thô và giả định, nhưng không có vùng đánh dấu confidence trên Toán–Lý; ngưỡng 95 có 8/32 vùng Toán–Lý có dấu confidence, 0/36 vùng hồi quy. Bảng thời gian dưới đây là bản cuối.

- Chỉ gợi ý dấu phẩy khi là số có đơn vị; bỏ qua dấu chấm trong ngày, IP, dãy nhiều phần hoặc sau ngữ cảnh phiên bản, mục, mã. Gợi ý Ω sau số đo và µm sau số hoặc chữ “đơn vị”; ΔT và ω có ngữ cảnh riêng. Số mũ của `m/s°` hay `m/sˆ` chỉ được đề xuất, cần người đọc xác nhận trên ảnh.
- Màn soát ban đầu hiển thị chữ thô trong ô sửa, không tự áp dụng. **Áp dụng** hoặc **Bỏ qua** từng gợi ý, rồi tự sửa nếu cần và bấm **Duyệt**. Nếu đã sửa tay khác phần gợi ý đang áp dụng, công cụ không tự ghi đè phần sửa tay. JSON thường vẫn là map ID → bản đã duyệt; **JSON soát chi tiết** và nháp phiên bản 2 kèm nguyên văn OCR, bản giả định áp dụng gợi ý, từng quyết định, bản người dùng sửa và trạng thái duyệt.

## Thời gian và RAM

Windows 11 build 26100 x64, Ryzen 7 8845HS, khoảng 14,83 GiB RAM. Node 24.13.1, Tesseract.js/core 7.0.0, mô hình vie 4.0.0 SHA-256 nén `a2732b8e9f701e727dc7ad131581dad23b99c116465d2b5748416de26bde4c5e`. Một worker CPU. Không thêm trọng số, thư viện hay mạng. RSS là đỉnh lấy mẫu 25 ms **chỉ của Node cùng worker**, không gồm Rust/GDI+ và Chrome. Median/P95 (nearest rank) tính từng vùng; tiền xử lý bên ngoài worker.

| Bộ dev | Phóng cả lô (ms) | Nạp worker (ms) | OCR p50/P95 (ms/vùng) | RSS Node (MiB) | Luật p50/P95 (ms/vùng) |
|---|---:|---:|---:|---:|---:|
| 36 hồi quy | 257 | 173,51 | 74,18 / 110,91 | 120,55 | 0,003 / 1,779 |
| 32 Toán–Lý | 81 | 164,83 | 30,49 / 43,35 | 121,04 | 0,010 / 1,826 |

Lượt OCR gồm thu confidence và tạo gợi ý; cột luật đo riêng qua tiến trình Node của `project.cjs` (không chạy OCR lại). File timing bản chính ghi từng vùng và cả lần nạp. Thời gian luật rất nhỏ, không dùng làm cam kết tốc độ.

## Tái lập

Chạy từ gốc repo, với EXE đã có runtime offline kèm theo như [README của OCR Lab](../../../experiments/formula-review/README.md). Dùng thư mục đầu ra mới:

    .\gon-pdf-ocr.exe ocr-vie .\benchmarks\ocr\crops .\dev36 --scan --suggestions
    .\gon-pdf-ocr.exe ocr-vie .\benchmarks\ocr\vie-stem-holdout\inputs .\dev32 --scan --suggestions
    node benchmarks/ocr/r3-text-b/project.cjs dev32/predictions.json dev32/review-meta.json dev32/projection.json dev32/projection-timing.json
    python benchmarks/ocr/score.py dev32/predictions.json --kind text --expected benchmarks/ocr/vie-stem-holdout/expected.json
    python benchmarks/ocr/score.py dev32/projection.json --kind text --expected benchmarks/ocr/vie-stem-holdout/expected.json
    node experiments/formula-review/tests/suggestions.cjs
    python experiments/formula-review/tests/smoke_suggestions.py dev32

Với dev36 bỏ `--expected` khi chấm. `review-meta.json` lưu gợi ý và confidence thực; không dùng nháp hoặc JSON đã sửa để tính OCR. Chrome headless trên HTML thật đã kiểm đánh dấu confidence, áp dụng/bỏ qua, lưu/mở bản nháp, xuất hai JSON, tệp OCR gốc không đổi; 0 lỗi trang, 0 truy cập HTTP(S).
