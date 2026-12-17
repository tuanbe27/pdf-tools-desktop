---
name: ocr-benchmark
description: Chạy, chấm và báo cáo benchmark OCR chữ Việt / công thức của Gọn PDF đúng quy tắc (dev vs holdout, không sửa tay, ghi máy và phiên bản). Dùng khi đo lại độ chính xác, thêm bộ ảnh mới, so sánh engine/model hoặc viết bảng số vào README.
---

# Benchmark OCR Gọn PDF

## Bối cảnh

- `benchmarks/ocr/` — bộ 36 vùng ban đầu (18 rõ + 18 scan mô phỏng, chữ và công thức), `score.py`, `expected.json`.
- `benchmarks/ocr/vie-stem-holdout/` — 32 dòng chữ Toán–Lý. **Đã bị nhìn lỗi → nay là bộ dev.**
- `benchmarks/ocr/formula/` — dự đoán PP-FormulaNet S và +M, `ROUND-2.md`.
- `experiments/formula-review/evidence/` — dự đoán, điểm, timing của bản EXE Windows.

## Quy trình

1. **Xác định bộ**: bộ đang dùng là dev hay holdout? Nếu sắp tinh chỉnh tham số/luật, phải có holdout đã khóa (commit `expected.json` + SHA-256 ảnh) trước. Holdout chỉ chạy một lần cho mỗi cấu hình cuối.
2. **Ghi cấu hình trước khi chạy**: máy, CPU, RAM, OS, phiên bản engine/model + SHA-256 trọng số, tiền xử lý (DPI, hệ số phóng, nhị phân hóa), số worker.
3. **Chạy** và lưu dự đoán thô JSON vào `evidence/<tên-lượt>/predictions.json`, timing vào `timing.json`. Không sửa tệp dự đoán.
4. **Chấm**: `python score.py <predictions> [--kind formula]` trong thư mục bộ tương ứng; lưu `score.json`.
5. **Báo cáo** (README của bộ hoặc `ROUND-N.md`):
   - Bảng: số khớp/tổng, %, CER (chữ) hoặc khớp token + giữ nội dung (công thức), tách rõ/scan.
   - Liệt kê từng lỗi theo ID và nhóm (dấu tiếng Việt, Hy Lạp, mũ/chỉ số, đơn vị, thập phân, khoảng trắng).
   - RAM đỉnh (nói rõ là lấy mẫu hay tuyệt đối, của tiến trình nào), thời gian trung vị/P95, tách lượt nạp model.
   - Ghi cả cấu hình bị loại. Nói rõ đạt/chưa đạt mục tiêu; không làm tròn lên.
6. Chạy subagent `benchmark-auditor` trên diff trước khi commit.

## Cấm

- Không gộp các bộ khác nhau thành một tỷ lệ chung.
- Không dùng API cloud hoặc LLM để "sửa" dự đoán rồi tính là OCR.
- Không thêm ảnh từ đề/sách thật hoặc có thông tin học sinh.
- Không chép số của nhà phát hành model vào bảng kết quả.
