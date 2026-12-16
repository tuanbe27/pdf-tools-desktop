# Từ yêu cầu đến bản dùng thử

## Quy ước thay đổi

1. Mô tả một việc giáo viên cần làm, mẫu tái hiện không chứa dữ liệu thật, đầu ra mong đợi và giới hạn. Ví dụ: “Xuất trang 2 sang PNG, giữ góc xoay và đơn vị Ω”.
2. Với lỗi, lưu kết quả sai trên bản cũ. Thêm ca kiểm tra trước khi sửa, giữ nguyên điều kiện đạt. Với tính năng mới, viết tiêu chí cả trường hợp thất bại và cách quay lại.
3. Tách xử lý tài liệu khỏi giao diện. Đầu vào từ CLI phải được kiểm tra ở lớp xử lý. Dùng đường dẫn hệ điều hành, không ghép lệnh shell. Số trang công khai tính từ 1, góc theo số lượt 90° chiều kim đồng hồ.
4. Dùng UTF-8 cho mã và tài liệu. Thông báo tiếng Việt nêu thao tác khắc phục, không đưa nội dung đề vào log. Mỗi thay đổi tập trung một mục tiêu; cập nhật hướng dẫn và kiểm thử nếu đổi hành vi.
5. Soát thay đổi phụ thuộc, tệp khóa và thông báo giấy phép. Không đưa đề thật, thư mục tạm, công cụ build hoặc tệp chạy vào mã nguồn.

## Kiểm và đóng gói trên Windows x64

Cần Rust/Cargo, linker tương ứng và các phụ thuộc đã tải. Script đóng gói hiện kiểm cây phụ thuộc mục tiêu GNU và tìm file trong `target/release`; dùng đúng môi trường mặc định `x86_64-pc-windows-gnu` cho quy trình này. Chạy từng lệnh ở thư mục gốc, dừng khi lỗi.

```powershell
rustc -vV
cargo test --locked
cargo build --release --locked
.\target\release\pdf-tools-cli.exe --help
.\package-portable.ps1
```

Sau khi build, thử CLI và cửa sổ bằng cùng bộ mẫu. Script đóng gói cần nguồn phụ thuộc cục bộ và có thể từ chối nếu thư mục đích đã tồn tại. Dùng nơi đóng gói sạch; không xóa hay ghi đè bản đã bàn giao. Khi đổi phiên bản, kiểm lại tên thư mục và tên gói trong script.

**Điều kiện bàn giao:**

- [ ] Ghi phiên bản, môi trường, kết quả [kiểm thử](03-kiem-thu.md), các mục chưa thử và lỗi còn mở.
- [ ] Kiểm [dữ liệu riêng và giấy phép](04-an-toan-va-giay-phep.md). Không đưa đề của giáo viên vào gói.
- [ ] Mở bản giải nén ở đường dẫn có dấu. Hai tệp chạy ở cạnh nhau, có hướng dẫn và thông báo phụ thuộc. Thử mở → xoay → lưu mới → mở lại, xuất PNG, kiểm nguồn.
- [ ] Kiểm mã băm ZIP bằng `Get-FileHash -Algorithm SHA256` kèm đường dẫn thực. Giữ bản trước để có thể quay lại bằng cách giải nén riêng.
- [ ] Nhờ giáo viên thử ba việc: tìm đúng trang, ghép ảnh bài tập, xuất một trang sang bài giảng. Ghi lại nút khó tìm và lỗi hiển thị trước khi mở rộng.

## Lộ trình đề xuất, chưa triển khai

| Ưu tiên | Việc cần kiểm chứng | Điều kiện để đưa vào bản sau |
|---|---|---|
| 1 | Dễ dùng trên máy giáo viên | Thử thực tế với đề có dấu, đồ thị, căn, phân số và màn hình phóng lớn. Khắc phục lỗi làm sai nghĩa trước. |
| 2 | OCR tiếng Việt cho ảnh quét | Bật theo yêu cầu, so với bản gõ chuẩn; hiển thị song song ảnh và chữ, cho sửa lỗi, không tự thay nội dung. |
| 3 | Nhận dạng vùng công thức | Thử trên mẫu có căn lồng, mũ, chỉ số dưới, phân số, vectơ và đơn vị. Đối chiếu hình dựng lại, yêu cầu người dùng duyệt. |
| 4 | [API riêng cho web](02-kien-truc-va-api.md) | Tách dịch vụ, kiểm quyền từng tác vụ, giới hạn tài nguyên và xóa đúng hạn. Không bật máy chủ trên máy giáo viên mặc định. |

Chỉ mở rộng sau khi có phản hồi. Trình soạn giáo án, công cụ Excel và tiện ích hệ thống không thuộc phạm vi Gọn PDF.
