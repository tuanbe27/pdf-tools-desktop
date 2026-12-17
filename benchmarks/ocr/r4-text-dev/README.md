# Vòng 4, bước 2 · trích lớp chữ trên DEV

**Chọn `lopdf` 0.38.0 + hình học bằng Rust**: crate MIT đã dùng trong app chính; không thêm DLL vào OCR Lab. Chỉ `extract` dùng engine mới; mặc định của hai EXE không đổi. Hai đối chứng: `lopdf::extract_text` (không tọa độ, **không phải crate độc lập**) và PDFium native qua pypdfium2 5.13.0 có sẵn trên máy. Crate Rust độc lập (`pdf-extract` / `pdf-rs`) **chưa đo**: cả cache nguồn, tệp crate và chỉ mục trên Windows lẫn cache cục bộ trên môi trường Linux đã kiểm đều không có. Không tải mới trong lần chạy ngoại tuyến.

| Cấu hình | Nguồn giấy phép và kích thước |
|---|---|
| lopdf 0.38.0 | MIT, `https://github.com/J-F-Liu/lopdf`, gói Cargo cache 7.476.430 B (có fixture/thử nghiệm); OCR Lab release EXE 3.475.456 B, dùng chung cho hai cấu hình Rust |
| PDFium / pypdfium2 | Bản Windows x64 cục bộ, PDFium 153.0.7999.0 từ pdfium-binaries (không có hash commit trong metadata); PDFium BSD, wrapper BSD-3-Clause/Apache-2.0 và giấy phép phụ thuộc đi kèm; `https://pdfium.googlesource.com/pdfium/`, `https://github.com/pypdfium2-team/pypdfium2`. DLL 7.276.336 B, SHA-256 ghi trong `evidence/config.json`; chỉ chạy đối chứng, không đưa vào EXE hay repo. |

## Cùng PDF đầu vào, không OCR

Windows 11 x64 build 26100, AMD64 Family 25 Model 117 Stepping 2, RAM vật lý 15.927.148.544 B. Ba lần chạy tiến trình mới/cấu hình/đầu vào; P95 nearest-rank là số lớn nhất với n=3. Đo tường từ lúc bắt đầu process đến khi kết thúc, gồm import Python ở PDFium, ghi review/JSON ở lopdf-layout; **không phải** microbenchmark công bằng từng engine. Đỉnh bộ nhớ tiến trình (`K32GetProcessMemoryInfo.PeakWorkingSetSize` tuyệt đối, lấy giá trị lớn nhất ba lần). Không model/tải model.

| PDF | Cấu hình | Kết quả thô theo trang | P50 / P95 (ms) | RAM đỉnh (B) |
|---|---|---|---:|---:|
| 01-phiếu (3 trang) | lopdf-layout | 47 / 54 / 50 dòng | 94,73 / 132,32 | 18.604.032 |
| 01-phiếu | lopdf-plain | 789 / 983 / 858 ký tự, gồm ngắt dòng | 35,33 / 45,69 | 9.052.160 |
| 01-phiếu | PDFium | 809 / 999 / 888 ký tự nội bộ | 440,56 / 466,33 | 31.412.224 |
| 02-scan (3 trang) | lopdf-layout | 0 / 0 / 0 dòng | 46,10 / 58,12 | 8.814.592 |
| 02-scan | lopdf-plain | chỉ ngắt dòng, không chữ | 34,56 / 41,18 | 8.691.712 |
| 02-scan | PDFium | 0 / 0 / 0 ký tự | 388,22 / 448,31 | 32.276.480 |
| Hai cột tổng hợp (1 trang) | lopdf-layout | 7/7 dòng đúng thứ tự và nguyên chữ | 47,70 / 49,14 | 8.953.856 |
| Hai cột tổng hợp | lopdf-plain | đọc xen hai cột | 28,30 / 38,93 | 8.667.136 |
| Hai cột tổng hợp | PDFium | ghép dòng ngang của hai cột | 439,10 / 451,74 | 31.830.016 |

Không chấm CER cho hai PDF cũ: nhãn vòng trước mô tả vùng PNG, không phải đáp án toàn trang. Không coi số dòng nhiều hơn là tốt hơn. PDFium đếm cả ký tự tạo nội bộ cho việc phân dòng; không so trực tiếp các cột số đếm. Khớp 7/7 là **DEV tổng hợp**, không suy rộng. Không chạy bộ holdout vòng 4.

## Dùng lệnh

```powershell
gon-pdf-ocr extract sample.pdf thu-muc-moi
# Giải nén/build từ repo nếu không có tên EXE phát hành:
python -B benchmarks/ocr/r4-text-dev/compare.py --exe experiments/formula-review/target/release/formula-review.exe --out thu-muc-moi
```

Dòng thứ hai cần Windows và Python đã cài pypdfium2 5.13.0 (chỉ Dev). Mở `review.html` cục bộ; để soát, mở PDF nguồn riêng bên cạnh. `predictions.json` là map ID → chữ thô, tương thích bản nháp hiện có; `layout.json` ghi trang, dòng, từ, glyph, font, `code_hex`, `stream_index` và cờ có khai báo ToUnicode. Kích thước/khung bằng **pt (1/72 inch), gốc trái trên của CropBox sau xoay trang**, thứ tự `[trái, trên, phải, dưới]`. Đây là khung tiến vị/hình học font, không phải contour nét mực. Khoảng trắng trong chuỗi đọc dựng từ glyph cách và tọa độ; không sửa từ/công thức. Hàng scan chỉ là thông báo, OCR thuộc bước sau. Hash hàng review ràng buộc bản nháp vào SHA của PDF nguồn và ID hàng, không dựa vào đường dẫn.

Giới hạn: xử lý glyph ngang trong luồng nội dung trang, chưa hỗ trợ chữ nằm trong Form XObject, chữ dọc, bảng phức tạp hay `Tr` để tách glyph ẩn. Phân cột bằng khoảng trống, có thể nhầm cột/bảng hoặc dòng chồng. Bộ tách dùng tiền tố ngắn nhất ánh xạ được theo CMap; tài liệu có khoảng mã hỗn hợp mơ hồ có thể sai. Font có Differences chưa hỗ trợ khi không có ToUnicode; trường hợp không ánh xạ dùng U+FFFD, giữ byte gốc cho bước 3. Width mặc định nếu thiếu thông tin font là ước lượng. Chặn đầu vào >64 MiB, 200 trang, 50.000 glyph và quá 200 dòng soát; giới hạn nội dung áp dụng **sau** giải nén của lopdf, không phải trần RAM theo byte PDF đã nén. Chỉ dùng chế độ thử nghiệm trên PDF tin cậy. Tính năng không ghi đè PDF/thư mục đích.

[Evidence](evidence/) chứa dự đoán thô (bao gồm tọa độ), nhãn/thứ tự đọc và các lần đo riêng. Tệp tổng hợp hai cột tạo lại trong compare.py; không mang EXE/DLL từ thư mục build vào repo.
