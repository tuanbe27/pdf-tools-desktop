# Soát công thức · Bản thử Rust độc lập

Chương trình này không nhận dạng ảnh. Nó ghép ảnh cắt sẵn với dự đoán từ một bộ OCR riêng, để giáo viên nhìn đối chiếu và sửa mã LaTeX. Không cần máy chủ. Không có mô hình, đáp án mẫu hay tính điểm trong chương trình. Chưa tích hợp vào Gọn PDF 0.1, chưa hiển thị công thức từ LaTeX, chưa xuất Word hay sửa trực tiếp PDF.

## Dùng trên Windows

Chạy PowerShell từ thư mục gốc `pdf-tools-desktop`. Cần có tệp dự đoán do bộ OCR xuất trước:

```powershell
.\experiments\formula-review\target\release\formula-review.exe .\benchmarks\ocr\formula\predictions.json .\benchmarks\ocr\crops .\experiments\formula-review\review.html
```

1. Mở `experiments\formula-review\review.html` trong trình duyệt. Ảnh nằm ngay trong tệp. Không cần Internet. Chạm ảnh để phóng to.
2. So từng nét với **Máy đọc được**, sửa mã trong **Bản của bạn**, chọn **Duyệt và tiếp tục**. Chỗ trống cần nhập tay; có thể chuyển sang câu khác mà không duyệt. Sửa sau khi đã duyệt sẽ bỏ dấu duyệt.
3. **Lưu bản nháp** tải JSON có cả bản gốc, bản sửa và dấu duyệt. Không tự lưu! Hãy kiểm tra tệp tải xuống trước khi đóng. Mở lại HTML → **Mở bản nháp**. Phải khớp mã câu, SHA-256 ảnh và kết quả gốc. Đây là đối chiếu phiên bản, không phải chữ ký chống giả.
4. **Xuất bản đã duyệt** tải JSON chỉ có mã câu và bản sửa sau khi đã duyệt đủ. Đây là kết quả **có người sửa**, không dùng để báo điểm nhận dạng tự động.

Không chia sẻ HTML hoặc JSON nếu tài liệu có thông tin cá nhân. HTML chứa toàn bộ ảnh và dự đoán; bản nháp chứa cả nội dung trước/sau khi sửa. Mã LaTeX được hiển thị như văn bản, không biên dịch hay thực thi. Luôn kiểm tra lại trước khi đưa vào công cụ biên dịch ngoài.

## Hợp đồng và giới hạn

- JSON UTF-8: object phẳng, khóa là tên PNG bỏ đuôi, giá trị là chuỗi LaTeX nguyên gốc. Không tự sửa khoảng trắng. Từ chối khóa trùng, giá trị khác chuỗi, khóa lạ không có ảnh. Bỏ qua khóa văn bản `-text-` khi dùng mẫu chung. Ảnh có mã không có trong JSON được đánh dấu chưa có kết quả.
- Đọc các tệp thông thường `*-formula-*.png` ngay trong thư mục, không lần theo đường dẫn do JSON chỉ định. Tên chỉ dùng chữ ASCII, số, dấu gạch dưới/ngang. Tối đa 200 ảnh, 2 MiB/ảnh, 32 MiB tổng PNG, 8 triệu điểm ảnh/ảnh; kiểm tra header trước, trình duyệt giải mã ảnh. JSON đầu vào tối đa 2 MiB, 400 cặp, 16 KiB/chuỗi; nháp nhập lại tối đa 16 MiB.
- Đầu ra phải là đường dẫn mới có đuôi `.html`. Để chạy lại, chọn tên khác. Thêm `--demo` ở cuối lệnh nếu dữ liệu là giả lập: có cảnh báo trên trang, tệp tải xuống thêm tiền tố `demo-`.
- Chỉ dùng với ảnh cắt từ nguồn tin cậy. Không xử lý toàn trang, không gán vị trí trở lại PDF. Tệp nháp dùng cùng thứ tự mã ảnh (sắp theo tên).
- CSP chặn mạng, tài nguyên ảnh chỉ nhận dữ liệu nhúng. Không gửi dữ liệu đến API, không mở cổng HTTP. Đây là thử nghiệm nội bộ, không đóng gói bản phát hành.

## Biên dịch và thử lại

Từ thư mục gốc dự án, dùng Rust GNU có sẵn. Lần đầu nếu chưa có bộ đệm, bỏ `--offline` khi build để Cargo tải thư viện theo khóa phiên bản; không cần mạng khi dùng chương trình.

```powershell
$p = (Get-Location).Path
$r = Join-Path $p 'experiments\formula-review'
$env:Path = "$p\.tooling\rustup\toolchains\stable-x86_64-pc-windows-gnu\bin;$p\.tooling\msys\mingw64\bin;$env:Path"
$env:CARGO_HOME = "$r\target\cargo-home"
$env:CARGO_TARGET_DIR = "$r\target"
Set-Location $r
cargo build --locked --release --offline -j 2
cargo test --locked --release --offline -j 2
python tests\smoke.py
```

Kiểm thử cuối cần Python có Playwright và Google Chrome, chỉ dùng bản sao của 3 ảnh mẫu trong thư mục tạm. Dự đoán giả gồm một chuỗi LaTeX lỗi có thẻ HTML, một ô trống, một ô không có trong JSON. Đo giao diện ở 1366×768, 768×1024 và 375×812 trong Chrome headless (không phải máy tính bảng hay điện thoại thật). Kiểm tra phóng ảnh, chỉnh sửa, lưu/mở nháp, từ chối nháp khác ảnh, duyệt lại sau khi sửa và xuất đúng nội dung. Không tính đây là benchmark OCR.
