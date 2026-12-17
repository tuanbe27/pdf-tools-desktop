# Prompt gửi GPT — OCR vòng 3

Dán nguyên phần trong khung dưới đây vào GPT (bản có quyền đọc repo GitHub riêng hoặc Codex). Nếu GPT không đọc được repo, đính kèm thêm `AGENTS.md` và `docs/phieu-gpt-tang-do-chinh-xac-ocr.md`.

---

```text
Bạn tiếp tục dự án Gọn PDF trong repo GitHub riêng tuanbe27/pdf-tools-desktop, nhánh main (đã gồm commit "Record all-rights-reserved licensing decision").

ĐỌC TRƯỚC, theo thứ tự, và coi là ràng buộc bắt buộc:
1. AGENTS.md — quy tắc chung (offline, không ghi đè tệp người dùng, không commit dữ liệu thật/EXE/model, quy tắc benchmark).
2. docs/phieu-gpt-tang-do-chinh-xac-ocr.md — phiếu việc vòng 3: mục tiêu, các hướng A–F, ràng buộc, bàn giao.
3. benchmarks/ocr/formula/ROUND-2.md, benchmarks/ocr/vie-stem-holdout/README.md, experiments/formula-review/README.md — số hiện tại và cách đo.
4. .claude/skills/ocr-benchmark/SKILL.md — quy trình đo và báo cáo.

BẢN QUYỀN: repo giữ mọi quyền, KHÔNG thêm tệp LICENSE mở, không đổi repo sang public, không đăng mã lên nơi khác.

VIỆC CẦN LÀM, theo đúng thứ tự, mỗi bước một commit trên nhánh ocr-accuracy-r3 tách từ main:
Bước 0. Dựng và KHÓA holdout mới benchmarks/ocr/holdout-r3/ (≥64 dòng chữ Toán–Lý, ≥64 công thức, biểu thức mới, font tự do khác bộ dev, ghi SHA-256 ảnh) và nâng score.py (Wilson 95%, bảng lỗi theo nhóm, cột chấm LaTeX chuẩn hóa an toàn). Commit holdout TRƯỚC mọi thay đổi engine. Hai bộ 32 vùng cũ từ nay là bộ dev.
Bước 1. Hướng A: chỉnh Tesseract (PSM, vie+eng / vie+grc, user_patterns, phóng 2×, nhị phân hóa, viền trắng). Đo trên bộ dev.
Bước 2. Hướng B: luật hậu xử lý theo ngữ cảnh, hiển thị là GỢI Ý trong review.html, tô vàng ký tự confidence thấp. Báo riêng OCR thô và OCR + luật.
Bước 3. Hướng C: fine-tune vie.traineddata bằng tesstrain với dòng tổng hợp Toán–Lý; bộ 36 vùng tiếng Việt phải giữ 36/36 với --scan.
Bước 4. Hướng E: xuất PP-FormulaNet S/+M sang ONNX, chạy bằng crate ort trong Rust, thử INT8/FP16; ngân sách RAM đỉnh ≤ 700 MiB, ≤ 5 s/vùng CPU. Nếu không đạt ngân sách, báo số và dừng ở mức thử nghiệm sau cờ.
Hướng D (engine chữ khác) và F (định tuyến vùng) chỉ làm nếu A–C chưa đủ 90% trên bộ dev; kiểm giấy phép trọng số trước.
Cuối cùng: chạy holdout-r3 MỘT LẦN cho cấu hình được chọn.

CẤM:
- Gọi API OCR/LLM cloud hoặc OpenCode để nhận dạng hay sửa kết quả.
- Sửa tay dự đoán, chọn tham số bằng holdout-r3, gộp các bộ khác nhau thành một con số, chép số của nhà phát hành.
- Commit .exe, .zip, .onnx, .pdiparams, .traineddata, node_modules, font Windows, tài liệu hay dữ liệu học sinh thật. Ghi nguồn + SHA-256 thay vì commit.
- Đổi hành vi mặc định của EXE khi chưa có số đo; tính năng mới bật bằng cờ.
- Đụng tới app Gọn PDF 0.1 (src/) trừ khi cần cho test.

BÀN GIAO:
- Mở pull request ocr-accuracy-r3 → main, không tự merge. CI Windows (.github/workflows/ci.yml) phải xanh; cargo test cho cả hai crate, python tests/smoke.py.
- benchmarks/ocr/ROUND-3.md: bảng mọi cấu hình đã thử trên bộ dev (kể cả bị loại), kết quả holdout-r3 một lần với khoảng tin cậy, lỗi theo nhóm, RAM đỉnh (ghi rõ lấy mẫu hay tuyệt đối), thời gian trung vị/P95 tách lượt nạp model, máy và phiên bản.
- evidence/ có dự đoán thô, điểm, timing; lệnh chấm lại được.
- Cập nhật CHANGELOG.md, README liên quan, thông báo giấy phép bên thứ ba cho mọi model/traineddata/thư viện mới.
- Trả lời tôi bằng tiếng Việt: đạt/chưa đạt 90% ở từng bộ, số chính, việc chưa làm được và lý do, đề xuất vòng 4. Nói thẳng nếu chưa đạt; không làm tròn lên.

Nếu gặp chỗ phải quyết định thay tôi (đổi ngân sách RAM, thêm phụ thuộc có giấy phép lạ, bỏ một hướng), dừng lại và hỏi, đừng tự chọn.
```
