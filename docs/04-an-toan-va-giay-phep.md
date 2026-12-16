# An toàn, quyền riêng tư và giấy phép

## Tài liệu của giáo viên

- Ứng dụng xử lý trên máy, không cần đăng nhập và không mở cổng HTTP. Thư mục đồng bộ đám mây hoặc ổ mạng có thể tự chuyển tệp ngoài ứng dụng. Dùng thư mục cá nhân trên ổ cục bộ cho đề chưa thi.
- Cửa sổ tạo ảnh `preview.png` trong một thư mục riêng dưới thư mục tạm của Windows. Khi xử lý xong, mã cố gắng xóa ảnh và thư mục. Nếu ứng dụng gặp sự cố, có thể còn ảnh tạm; không hứa xóa không thể phục hồi.
- Tạo tệp đích mới bằng `create_new`. Nếu ghi hoặc đồng bộ thất bại, mã cố gắng xóa tệp vừa tạo. Mất điện hoặc dừng tiến trình có thể để lại bản dở. Mở lại kết quả trước khi dùng.
- Chỉnh và gộp dựng lại cây trang; có thể mất chú thích, biểu mẫu, liên kết và dấu trang. Bỏ trang **không** phải che thông tin nhạy cảm. Không dùng để làm sạch dữ liệu mật.
- Từ chối sửa khi nhận ra dấu hiệu chữ ký. Đây là biện pháp phòng tránh, không phải bộ xác minh chữ ký. Không bỏ qua mật khẩu hoặc quyền truy cập.

## Giới hạn và xử lý lỗi

| Giới hạn bản 0.1 | Giá trị |
|---|---|
| Đầu vào mỗi tệp / tổng lô | 48 MiB / 96 MiB |
| Lô ảnh hoặc PDF | 1–40 tệp |
| Đếm trang và sửa/gộp | 1–240 trang mỗi nguồn và tối đa 240 trang kết quả |
| Kích thước ảnh nhập | Mỗi chiều tối đa 6.500 px |
| Đầu ra | Tối đa 128 MiB mỗi tệp |
| Thời gian | Cửa sổ giới hạn 80 giây mỗi lần gọi CLI; ứng dụng gọi trực tiếp phải tự đặt giới hạn |

Tiến trình con tách lỗi khỏi cửa sổ nhưng không phải môi trường cô lập quyền. Giới hạn kích thước tệp không bảo đảm giới hạn RAM toàn tiến trình. Chưa dùng bản này để phục vụ tệp tải lên công khai. Không chạy bằng quyền quản trị. Khi báo lỗi, loại tên học sinh, đường dẫn riêng và nội dung đề.

## Kiểm trước khi chia sẻ bản chạy

1. Đối chiếu phiên bản trong `Cargo.lock` với cây phụ thuộc đưa vào gói. Xem `THIRD-PARTY.txt` và thư mục `licenses/`, kể cả font mặc định. Nếu thiếu thông báo, kiểm lại nguồn gói trước khi phát hành rộng rãi.
2. Windows.Data.Pdf dùng thành phần Windows. Segoe UI hoặc Arial được đọc từ máy; không sao chép tệp font Windows sang ZIP. Không đóng gói tài sản, mã hay nhãn hiệu của Adobe.
3. Kiểm riêng quyền dùng mã, font, tài liệu mẫu và mô hình nếu thêm OCR. Quyền dùng phần mềm không cấp quyền phát hành đề, sách hoặc dữ liệu học sinh.
4. Bản thử chưa ký số. Không hướng dẫn người dùng bỏ qua cảnh báo bảo mật. Báo rõ nguồn bản chạy và mã băm khi bàn giao.

Các mục trên là quy trình kiểm tra nội bộ, không phải kết luận pháp lý cho phát hành thương mại.
