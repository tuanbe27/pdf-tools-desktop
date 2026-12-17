# AGENTS.md — quy tắc cho agent và người đóng góp

Tệp này là nguồn quy tắc chung cho mọi agent lập trình (Claude Code, Codex/GPT, Cursor…) và người mới. `CLAUDE.md` chỉ trỏ về đây. Viết tài liệu và thông báo người dùng bằng **tiếng Việt có dấu, UTF-8**; tên hàm, biến, commit có thể dùng tiếng Anh.

## Dự án là gì

- **Gọn PDF 0.1** (`src/`): app Windows x64 bằng Rust/egui để xem PDF, sắp/xoay/bỏ trang, ảnh ↔ PDF. Không sửa chữ gốc, không OCR.
- **Gọn PDF OCR Lab** (`experiments/formula-review/`): crate riêng, EXE thử nghiệm OCR chữ Việt offline (Tesseract.js qua Node đi kèm) và màn soát HTML cho chữ/công thức.
- **Benchmark** (`benchmarks/ocr/`): ảnh và đáp án tự soạn, script chấm Python không cần thư viện ngoài.
- Người dùng đích: giáo viên Toán, Vật lý THCS/THPT. Ưu tiên đúng dấu tiếng Việt, ký hiệu (Ω, Δ, µ, ², √), dấu phẩy thập phân kiểu Việt.

Đọc thêm: [docs/README.md](docs/README.md), [docs/08-cau-truc-repo.md](docs/08-cau-truc-repo.md).

## Lệnh thường dùng (PowerShell, từ gốc repo)

```powershell
cargo test --locked
cargo build --release --locked
python benchmarks/ocr/score.py --self-test
```

Toolchain cục bộ trong `.tooling/` (ignore) chưa có `rustfmt`/`clippy`; mã hiện tại **chưa từng** được chạy qua hai công cụ này. Nếu máy có (`rustup component add rustfmt clippy`), chạy `cargo fmt --all` và `cargo clippy --locked --all-targets` cho phần mình sửa, và để dành một commit riêng nếu định format toàn repo. Hiện chỉ có 1 test Rust ở crate chính; mọi thay đổi trong `src/lib.rs` nên kèm test.

OCR Lab build và test trong `experiments/formula-review/` (xem README ở đó): `cargo test --locked --release`, `python tests/smoke.py`. Đóng gói: `.\package-portable.ps1` (app chính) và `experiments\formula-review\package-experiment.ps1` (OCR Lab); cần target `x86_64-pc-windows-gnu`.

## Quy tắc bất biến

1. **Offline, riêng tư.** Không thêm gọi mạng, telemetry, API OCR/LLM cloud vào app hay OCR Lab. Không mở cổng HTTP.
2. **Không ghi đè tệp người dùng.** Tệp đích tạo bằng `create_new`; tên đã tồn tại là lỗi. Không sửa PDF/ảnh nguồn.
3. **Không commit dữ liệu thật**: đề, sách, bài làm, tên học sinh, ảnh chụp lớp học. Chỉ dùng mẫu tự soạn. Thư mục `private-inputs/`, `user-documents/` đã bị ignore.
4. **Không commit tệp nhị phân build/model**: `*.exe`, `*.zip`, `*.onnx`, `*.pdiparams`, `*.traineddata`, `node_modules/`, `target/`, `release/`, `.tooling/`. Ghi nguồn + SHA-256 trong README thay vì commit.
5. **Gọi tiến trình con bằng mảng đối số**, không ghép chuỗi shell; đường dẫn cố định tới Node/engine đi kèm, không dò `PATH`.
6. **Giấy phép**: mọi phụ thuộc, font, model, traineddata mới phải có giấy phép cho phép phân phối; cập nhật `license-sources/` hoặc thông báo bên thứ ba trong script đóng gói. Không đóng gói font Windows hay tài sản Adobe.
7. **Không đổi mặc định khi chưa có số đo.** Tính năng thử nghiệm bật bằng cờ (ví dụ `--scan`).

## Quy tắc benchmark (rất quan trọng)

- Không sửa tay dự đoán để tăng điểm. Lưu dự đoán thô trong `evidence/`.
- Bộ đã dùng để chọn tham số là **bộ dev**; chỉ báo "ngoài mẫu" trên bộ holdout được khóa (commit `expected.json` + SHA-256 ảnh) **trước** khi tinh chỉnh.
- Mỗi bảng số ghi: máy, CPU/GPU, OS, phiên bản engine/model, số mẫu, cách chấm, RAM đỉnh và thời gian (trung vị/P95, tách lượt nạp model).
- Không gộp các bộ khác nhau thành một con số. Ghi cả cấu hình bị loại. Không chép số quảng cáo của nhà phát hành vào bảng.
- Không suy rộng kết quả vùng cắt sẵn sang OCR nguyên trang, chữ viết tay hay đề thật.

## Quy ước mã

- Rust 2021, `cargo fmt` mặc định, không `unwrap()` trên đầu vào người dùng; lỗi trả `anyhow::Result` với thông báo tiếng Việt nêu cách khắc phục.
- Kiểm tra đầu vào ở lớp xử lý (`src/lib.rs`), không chỉ ở giao diện. Trang tính từ 1; góc xoay là số lần xoay phải 90° (0–3).
- Giữ giới hạn tài nguyên hiện có (dung lượng, số trang, kích thước ảnh, timeout); nới giới hạn phải có lý do và kiểm thử.
- Log không chứa nội dung đề hay đường dẫn riêng của người dùng.
- Thêm test cho mỗi lỗi sửa và mỗi hành vi mới; với lỗi, thêm ca tái hiện trước khi sửa.

## Commit và nhánh

- Nhánh: `feat/…`, `fix/…`, `docs/…`, `bench/…`, `chore/…`. Không push thẳng `main` khi có PR đang mở.
- Commit nhỏ, một mục tiêu, tiêu đề mệnh lệnh ≤ 72 ký tự (tiếng Anh hoặc Việt đều được, giữ nhất quán trong một PR). Commit benchmark ghi số chính trong thân.
- Cập nhật `CHANGELOG.md` khi đổi hành vi người dùng thấy được.
- Trước khi kết thúc: chạy test (và fmt/clippy nếu có); báo rõ bước nào chưa chạy được và vì sao.
