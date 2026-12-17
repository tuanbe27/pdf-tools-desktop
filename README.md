# Gọn PDF — Windows desktop 0.1

> Offline PDF page tools and an experimental Vietnamese math/physics OCR lab for Windows x64, written in Rust. Documentation is in Vietnamese.

**Trạng thái:** bản thử nội bộ, chưa ký số. OCR Toán–Lý chưa đạt mục tiêu 90% (xem [benchmark](benchmarks/ocr/formula/ROUND-2.md)). Tải bản chạy ở mục Releases của repo; không có EXE/ZIP trong mã nguồn.

Công cụ gọn cho Windows x64: xem tài liệu, đổi PDF/ảnh và chỉnh **trang**, không phải trình chỉnh chữ như Adobe Acrobat. Giao diện tiếng Việt, nguyên bản. Không đăng nhập, không có máy chủ và không tải tệp lên mạng. Dùng Rust/egui cho cửa sổ và Windows.Data.Pdf có sẵn trong Windows để vẽ trang.

## Bắt đầu

1. Giải nén toàn bộ ZIP. Mở **Gon-PDF.exe** (bản xem thử, chưa ký số).
2. Chọn **Mở PDF…** hoặc kéo một PDF vào cửa sổ. Danh sách trang bên trái, nút trước/sau và thanh thu phóng ở trên.
3. Muốn sửa, bật **Chỉnh thứ tự / xoay trang**, chọn trang rồi xoay, đưa lên/xuống hoặc bỏ trang. Chọn **Lưu PDF mới…**, dùng một tên chưa có.
4. **Ảnh → PDF…** ghép JPG/PNG thành các trang A4, giữ tỷ lệ, nền trắng. **Gộp nhiều PDF…** theo thứ tự hộp chọn file trả về. Muốn đổi thứ tự, mở bản đã ghép và sắp bằng nút đưa lên/xuống.
5. **PDF → ảnh** xuất trang hiện tại thành PNG hoặc JPG; tính cả góc xoay đang xem.

Giới hạn bản đầu: 48 MiB mỗi tệp, 96 MiB đầu vào theo lô, 40 tệp/lô, tối đa 240 trang và 128 MiB đầu ra. Ảnh nhập tối đa 6500×6500. Các thao tác nặng chạy trong tiến trình con, có thời hạn xử lý trong app. Tệp gốc không bao giờ bị ghi đè. Một PDF có mật khẩu sẽ bị từ chối; các thao tác sửa và gộp không hỗ trợ PDF mã hóa hoặc có chữ ký số. PDF mới giữ nội dung trang thay vì chuyển toàn bộ thành ảnh, nhưng chú thích, liên kết, biểu mẫu và dấu trang có thể không được giữ. Xem được công thức đã có trong PDF như trên bản gốc; chưa OCR hoặc chỉnh công thức. Không dùng để che/redact dữ liệu, xác minh chữ ký, ký điện tử, sửa chữ gốc, OCR, chuyển Word hay xử lý công thức Toán ở bản này.

## API cục bộ

Crate thư viện chứa count_pdf, render_page, photos_to_pdf, edit_pdf và jobs để gọi từ chương trình Rust khác. Chương trình dòng lệnh đi kèm thuận tiện cho backend chạy trên Windows. Luôn truyền mảng tham số, không ghép đường dẫn tệp vào chuỗi shell; không truyền đường dẫn tùy ý từ xa. Đặt timeout ở tiến trình gọi CLI. Không có cổng HTTP lắng nghe.

    pdf-tools-cli.exe count input.pdf
    pdf-tools-cli.exe render input.pdf page-1.png 1 1500 png
    pdf-tools-cli.exe render input.pdf page-1.jpg 1 1500 jpg
    pdf-tools-cli.exe photos output.pdf one.png two.jpg
    pdf-tools-cli.exe merge output.pdf one.pdf two.pdf
    pdf-tools-cli.exe edit input.pdf output.pdf "3:1,1"

Trang tính từ 1; góc xoay là số lần xoay phải 90° từ 0 đến 3. Ví dụ cuối lấy trang 3 và 1, xoay phải trang 3. Lỗi trả mã thoát khác 0. Tên tệp đã tồn tại là lỗi. Không có HTTP API công khai ở mốc này. Khi cần web dùng chung, bọc phần xử lý ở backend riêng với xác thực, quota, giới hạn CPU/RAM, lưu file tạm và link nhận kết quả ngắn hạn; không gửi sách hoặc đề riêng tư qua dịch vụ của bên thứ ba theo mặc định.

## Build và phụ thuộc

Windows x64; cargo build --release --locked. Máy phải có bộ linker của Rust target. Dự án này đã build bằng GNU target x86_64-pc-windows-gnu, Rust 1.100.1 và GNU assembler từ các gói MSYS2 chính thức; các công cụ build không nằm trong gói chạy. Đọc THIRD-PARTY.txt và licenses/ trong bản portable để xem danh sách và giấy phép. Font Segoe UI/Arial được nạp từ Windows đang dùng, không sao chép/phân phối. Không đóng gói mã, font, logo hoặc ảnh của Adobe.

## Phạm vi phân phối

Đây là bản chạy thử nội bộ. Không cam kết tương thích với mọi trình điều khiển GPU, PDF cũ/có lỗi hoặc phiên bản Windows. Chỉ đọc và xử lý tệp mình sở hữu hoặc có quyền sử dụng; giấy phép phần mềm không thay thế quyền đối với tài liệu.

## Bản quyền

© 2026 tuanbe27. Mọi quyền được bảo lưu. Repo chưa có giấy phép mã nguồn mở; không sao chép, phân phối hay dùng lại mã khi chưa được đồng ý. Phần mềm bên thứ ba đi kèm giữ giấy phép riêng (xem `THIRD-PARTY.txt` trong gói).

## Cấu trúc và đóng góp

| Thư mục | Nội dung |
|---|---|
| `src/` | Gọn PDF 0.1: cửa sổ, thư viện, CLI |
| `experiments/formula-review/` | Gọn PDF OCR Lab (crate riêng) |
| `benchmarks/ocr/` | Bộ ảnh tự soạn, đáp án, script chấm |
| `docs/` | Tài liệu tiếng Việt |

Chi tiết: [docs/08-cau-truc-repo.md](docs/08-cau-truc-repo.md). Quy tắc cho người và agent: [AGENTS.md](AGENTS.md), [CONTRIBUTING.md](CONTRIBUTING.md). Báo lỗi bảo mật: [SECURITY.md](SECURITY.md). Lịch sử: [CHANGELOG.md](CHANGELOG.md).

## Tài liệu dự án

Xem [mục lục tài liệu](docs/README.md) trong thư mục mã nguồn để biết cách dùng cho giáo viên, API, tiêu chí kiểm thử và quy trình đóng gói.

## Bản thử OCR cho ảnh cắt sẵn

[Gọn PDF OCR Lab](experiments/formula-review/PORTABLE.md) là EXE Windows riêng, không thay bản đọc PDF 0.1. Chạy OCR chữ Việt offline, có soát thủ công và xuất JSON, TXT, Markdown, đoạn LaTeX cho công thức nhập từ mô hình ngoài. Chưa OCR cả trang hay xuất Word.

- [Hướng dẫn đóng gói và benchmark Windows](experiments/formula-review/README.md)
- [Bộ kiểm riêng: ký hiệu Toán–Lý và số thập phân](benchmarks/ocr/vie-stem-holdout/README.md)

- [Benchmark công thức: Phiên bản S, +M và bộ kiểm riêng](benchmarks/ocr/formula/ROUND-2.md)

- [OCR vòng 3: cấu hình, dữ liệu thô và kết quả holdout](benchmarks/ocr/ROUND-3.md)
