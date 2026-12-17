---
name: release-package
description: Đóng gói ZIP Windows x64 cho Gọn PDF 0.1 hoặc Gọn PDF OCR Lab, kèm thông báo giấy phép, SHA-256 và kiểm bản giải nén. Dùng khi chuẩn bị bản thử để gửi người dùng hoặc gắn GitHub Release.
---

# Đóng gói bản Windows

1. Kiểm cây làm việc sạch (`git status`), ghi commit đang đóng gói.
2. Chạy kiểm: `cargo test --locked` (thêm `cargo fmt`/`cargo clippy` nếu máy có cài). OCR Lab: thêm `cargo test --locked --release` và `python tests/smoke.py` trong `experiments/formula-review/`.
3. Build release với target `x86_64-pc-windows-gnu` (script đóng gói đọc cây phụ thuộc của target này).
4. Đóng gói vào thư mục **mới** (script từ chối nếu đã tồn tại; không xóa bản cũ):
   - App chính: `.\package-portable.ps1`
   - OCR Lab: `experiments\formula-review\package-experiment.ps1 -NodeExe <node.exe có chữ ký OpenJS> -BuildName <tên>`
5. Mở thư mục kết quả, kiểm có `THIRD-PARTY.txt`, `licenses/`, README/PORTABLE; không có font Windows, dữ liệu thật, `.pdb`, đường dẫn máy build.
6. Giải nén ZIP vào đường dẫn có dấu và khoảng trắng, chạy ca kiểm cơ bản trong `docs/03-kiem-thu.md` (app) hoặc một lượt `ocr-vie` (OCR Lab).
7. `Get-FileHash -Algorithm SHA256 <zip>`; ghi tên, kích thước, SHA-256, commit vào `CHANGELOG.md` và README tương ứng.
8. Chạy subagent `license-auditor` nếu phụ thuộc, model, font hoặc runtime thay đổi.
9. Không tự đẩy ZIP lên GitHub Release hay dịch vụ chia sẻ nếu người dùng chưa đồng ý. ZIP không bao giờ được commit vào git.
