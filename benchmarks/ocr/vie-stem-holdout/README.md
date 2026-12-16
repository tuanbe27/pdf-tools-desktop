# Bộ kiểm riêng: chữ in Toán–Lý và đơn vị

16 câu tự viết × hai cỡ chữ (32 ảnh). Mỗi câu dùng Segoe UI hoặc Times New Roman trên Windows, xen kẽ, nền trắng. Các mã `clear` dùng 28 px; `scan` là **chữ in nhỏ 15 px**, không phải ảnh scan thật. Không có tài liệu hay tên học sinh. Chỉ phân phối PNG mẫu, không kèm font Windows. Bộ này không dùng để chọn hệ số phóng 1,5×; hệ số đã chọn trước trên bộ 36 ảnh.

| Đầu vào | Cỡ 28 px | Cỡ 15 px | Tổng khớp cả dòng | Tổng lỗi ký tự |
|---|---:|---:|---:|---:|
| PNG nguyên bản | 10/16 | 7/16 | 17/32 (53,13%) | 21/1.240 |
| Phóng 1,5× bicubic | 10/16 | 10/16 | 20/32 (62,50%) | 15/1.240 |

- 20/20 vùng văn bản thông thường khớp sau phóng; 12/12 vùng ưu tiên ký tự khoa học hoặc số thập phân vẫn có lỗi. Đây là bộ kiểm thử thách, không suy tỷ lệ thực tế của cả đề từ số dòng này.
- Không bỏ qua khác biệt `Ω → ©`, `m/s² → m/s°`, `ΔT → AT`, `µm → um`, `3,5 → 3.5` hoặc mất khoảng trắng có nghĩa. Chỉ chuẩn hóa Unicode NFC và gom khoảng trắng.
- Đo bằng bản Windows thử nghiệm, Tesseract.js 7.0.0, vi LSTM, 1 worker. Node OCR lần lượt 1,142 s/1,328 s (gồm khởi tạo, nhận dạng và đóng worker); RSS lấy mẫu 25 ms xấp xỉ 122,2 MiB cả hai. Không phải RAM toàn máy và chưa tính phóng ảnh.
- `inputs/` lưu PNG gốc. Lần 1,5× dùng .NET System.Drawing Graphics với HighQualityBicubic, nền trắng, kích thước làm tròn gần nhất (ties-to-even). Dự đoán và thời gian nguyên gốc nằm trong `evidence/`. Không sửa tay kết quả để tăng tỉ lệ.

## Kiểm tra lại kết quả

Từ thư mục này, chạy Python 3.10+:

    python score.py evidence/predictions-original.json
    python score.py evidence/predictions-150pct.json
