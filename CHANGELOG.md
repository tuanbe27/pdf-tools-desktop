# Nhật ký thay đổi

## OCR Lab · Vòng 8 (thử nghiệm, tạm dừng)

- Script đóng gói lấy thông báo giấy phép Rust theo đúng target và
  feature của bản build; thêm `-FormulaOrt` cho gói thử có công thức,
  không kèm model hay DLL. Gói mặc định không đổi.
- Chưa đo MathType; hướng OCR công thức tạm dừng
  ([ROUND-8](benchmarks/ocr/ROUND-8.md)).

## OCR Lab · Vòng 7 (thử nghiệm, chưa phát hành)

- Khi bật kiểm công thức: “Đã xác nhận”, “Bắt buộc so ảnh” hoặc
  “Lệch”. Hai trạng thái sau phải mở ảnh và đánh dấu đã so rồi mới
  duyệt; sửa nội dung sẽ bỏ dấu cũ. Giữ nguyên dự đoán thô.
- Tách biến nội dòng khỏi chữ ở chế độ thử nghiệm và chỉ bỏ ngoặc
  LaTeX không đổi nghĩa khi so sánh. App 0.1 và mặc định không đổi.

## OCR Lab · Vòng 6 (thử nghiệm, chưa phát hành)

- Sau cờ, kiểm chéo ký tự của +M với lớp chữ, gắn SHA-256 ảnh, hiện
  cảnh báo và bản dựng riêng nếu nhận diện được cấu trúc; không sửa
  LaTeX thô. Thu lề ảnh cạnh chữ, không đổi chế độ mặc định hay app 0.1.
- [Holdout R6](benchmarks/ocr/ROUND-6.md) chưa đạt mục tiêu an toàn:
  lỗi phạm vi số mũ còn lọt, kể cả khi tập ký tự khớp. Không phát hành.


Định dạng theo [Keep a Changelog](https://keepachangelog.com/vi/1.1.0/). Ghi kèm tên ZIP và SHA-256 khi có bản đóng gói.

## [Chưa phát hành]

### Sửa
- OCR Lab: giữ các ánh xạ ToUnicode hợp lệ khi có mục hỏng. Với extract và --route, giữ phần chữ dùng được, tách ký hiệu chưa rõ và soát toàn vùng công thức thiếu ánh xạ. Màn soát khuyến nghị cách Lưu dưới dạng PDF cho tệp in bằng Microsoft Print to PDF.
- OCR Lab: gom hai vế phân số quanh vạch và giữ biến ngắn trong câu khi không phải vùng công thức. Thử tách cột ở trang scan có dải trắng rõ. Không đổi mặc định của Gọn PDF 0.1.

### Thêm
- OCR Lab: lệnh thử nghiệm `extract` ưu tiên lớp chữ PDF, hỗ trợ TCVN3/VNI và định tuyến có giải thích. Cờ `--route` dùng WinRT để cắt vùng và chỉ OCR chữ khi lớp chữ không dùng được. Mặc định không đổi.
- OCR Lab: khi bật `--suggestions`, nhắc soát vùng trộn ký hiệu hoặc nhiều ký tự chưa chắc; không tự đổi engine, cắt ảnh hay sửa chữ.
- OCR Lab: thử `--suggestions` để tô confidence thấp và soát gợi ý theo ngữ cảnh. Xuất JSON chi tiết, giữ nguyên OCR thô và mặc định.
- `AGENTS.md`, `CLAUDE.md`, skill và subagent dự án trong `.claude/`.
- `CONTRIBUTING.md`, `SECURITY.md`, mẫu PR, CI Windows, `.editorconfig`.
- [docs/08-cau-truc-repo.md](docs/08-cau-truc-repo.md): sơ đồ thư mục và checklist trước khi công khai.
- Quyết định bản quyền: giữ mọi quyền, chưa thêm LICENSE mở.
- Phiếu việc vòng 3 tăng độ chính xác OCR: [docs/phieu-gpt-tang-do-chinh-xac-ocr.md](docs/phieu-gpt-tang-do-chinh-xac-ocr.md).

## OCR Lab preview4 — 2026-12-17

- Tùy chọn `--scan` phóng 1,5× trước OCR chữ Việt.
- Benchmark PP-FormulaNet_plus-M và bộ kiểm riêng Toán–Lý ([ROUND-2](benchmarks/ocr/formula/ROUND-2.md)).
- Gói: `Gon-PDF-OCR-Lab-preview4-windows-x64.zip`, SHA-256 `613c0516c39e799df9b9a61b8ce964bbdff68e465639d8da6d963756ae1e7049`.

## Gọn PDF 0.1 — 2026-12-17

- Xem PDF, sắp/xoay/bỏ trang, ảnh → PDF, gộp PDF, xuất trang PNG/JPG; CLI `pdf-tools-cli`.
- Bộ benchmark OCR tự soạn ban đầu (36 vùng chữ + 36 vùng công thức).
