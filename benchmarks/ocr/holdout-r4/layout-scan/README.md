# Hai bộ PDF lớp chữ và scan mô phỏng

Đi cùng bộ holdout vòng 4; không dùng để phát triển hoặc chọn tham số.

| Bộ | Trang | Dữ liệu đã khóa |
|---|---:|---|
| Hai cột (`layout`) | 8 | PDF cục bộ `layout-scan/target/sealed/two-columns.pdf`, 115.133 byte, SHA-256 `e69360623a76a1ffaeb76f8e6a0f5fd52df43da57f8243f12760e3dd2a43d9bd` |
| Scan mô phỏng (`scan`) | 8 | [PDF ảnh](simulated-scan.pdf), 701.801 byte, SHA-256 `d6eac95dea5fd51268045dbf7453daa302da1230f3d98de6d1348ec1f953b44b` |

[Nhãn chuẩn và số băm](expected.json) được tạo từ nội dung tự soạn, không lấy từ câu hỏi hoặc tài liệu thật. Mỗi trang hai cột có một bảng 3×3, một hình sơ đồ và chú thích. Thứ tự chuẩn: đầu đề, cột trái, cột phải, chân trang; dòng trong bảng đọc từ trái sang phải và từ trên xuống dưới. Bộ sinh cố ý xen các đoạn hai cột trong thứ tự PDF, không ghi theo thứ tự chuẩn. Bảng và hình thay bên giữa các trang. Nhãn hộp là điểm PDF, gốc trên trái, dạng `[trái, trên, phải, dưới]`. Hai bộ này không có vùng phương trình; các đơn vị và số trong bảng là chữ.

**Scan mô phỏng, không phải scan giấy thật.** Khâu tạo mẫu chuyển cả trang chữ sang ảnh xám 132/166 dpi, giảm tương phản, thêm vệt ngang mảnh và hạt xác định bằng seed theo trang, rồi lưu một ảnh cho mỗi trang PDF. Kiểm cấu trúc xác nhận cả 8 trang scan đều có đúng một ảnh, không có font hoặc toán tử `BT`. Đã xem ảnh thu nhỏ của cả 16 trang để kiểm chữ, bố cục, bảng và hình; không chạy bộ lấy chữ hay OCR vòng 4 trên các PDF này.

## Tạo lại hoàn toàn offline

Công cụ sinh mẫu cục bộ đã có: Python 3.12.10, PyMuPDF 2.1 / MuPDF 1.28.6. Chỉ dùng làm công cụ tạo và render fixture, không liên kết, đóng gói, sao chép bản thư viện hoặc thêm phụ thuộc vào ứng dụng. Arial 7.07 có sẵn trên Windows, SHA-256 `edfbd22a3d088fc2f5d7c79b8c9c732df6dc878a60f0a80be0f92a3c7a634404`. Metadata OpenType của bản đã dùng có `fsType=0x0008` (cho phép nhúng có thể chỉnh sửa); không sao chép tệp phông, không đưa PDF chứa phông vào Git và không tuyên bố quyền phân phối phông. PDF scan chỉ chứa ảnh raster, không chứa phông. Bản bố cục không có bản tải công khai; cần bộ cục bộ đã khóa hoặc cùng phiên bản phông và công cụ.

Từ gốc repo, tạo thư mục đích mới (trình sinh từ chối ghi đè):

```powershell
python benchmarks/ocr/holdout-r4/layout-scan/generate.py --font "$env:WINDIR/Fonts/arial.ttf" --out benchmarks/ocr/holdout-r4/layout-scan/target/rebuilt
```

Hai lượt tạo độc lập tại cùng máy cho SHA-256 trùng từng byte trên cả hai PDF và nhãn.
