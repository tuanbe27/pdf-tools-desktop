# Nhật ký thay đổi

Định dạng theo [Keep a Changelog](https://keepachangelog.com/vi/1.1.0/). Ghi kèm tên ZIP và SHA-256 khi có bản đóng gói.

## [Chưa phát hành]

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
