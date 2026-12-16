# Benchmark công thức / PP-FormulaNet-S — 17/12/2026 (UTC+7)

Một lần chạy trên 36 vùng công thức đã cắt sẵn (18 ảnh rõ, 18 scan mô phỏng) của Gọn PDF OCR 01; không dùng tài liệu Tuấn gửi. Không đo phát hiện vùng, thứ tự hai cột, chữ viết tay hay xuất Word. Không cung cấp số liệu cho tài liệu thực tế ngoài bộ này.

| Tập | Khớp token LaTeX, bỏ qua khoảng trắng | Khớp nội dung theo rà tay, gồm cột trước |
|---|---:|---:|
| Rõ | 6/18 | 10/18 |
| Scan mô phỏng | 8/18 | 11/18 |
| Tổng | 14/36 | 21/36 |

Rà tay không có nghĩa là giáo viên đã duyệt. Ví dụ lỗi: A02 rõ cận 2 thành 22 và mất d; P04 rõ mất Ω; P04 scan I thành 1; A04 scan α thành a.

Nguồn: https://huggingface.co/PaddlePaddle/PP-FormulaNet-S (Apache-2.0), revision 0572450e501be9eb1b1cdb7e00fccf4b22fab4df, weights SHA-256 b6392296d16e2a9f414c0a751d7ccbd1bd9d8272b68aab72df1d3875f35a7489. Linux cloud AMD EPYC 9V74, Paddle 3.2.2 / PaddleOCR 3.3.2, 2 luồng, batch 1, 36/36 đầu ra không trống. Từ import đến kết quả đầu 6,633 s; 35 lượt sau median 632,614 ms, P95 1.088,75 ms; tổng thời gian dự đoán 25,2234 s, tính cả import/khởi tạo 30,9168 s. Không suy ra thời gian trên máy Windows.

- predictions.json: dữ liệu gốc, SHA-256 ef10f93daaad488c142027e3ae215a2f1d08bb23755e9c5ed7a8ee9610d437ad.
- Chấm lại: chạy python score.py formula/predictions.json --kind formula từ benchmarks/ocr.
- Trang soát cục bộ: experiments/formula-review/review.html được tạo bằng Rust từ 36 ảnh và 36 dự đoán thật. Lưu kết quả đã sửa riêng; không dùng số sau sửa làm điểm tự động.
- Gói Gon-PDF-FormulaNet-S-36.zip đã gửi gồm runner, timing, đánh giá từng vùng, dự đoán và báo cáo. Không kèm model/Python runtime; chưa tích hợp OCR vào bản portable 0.1.
