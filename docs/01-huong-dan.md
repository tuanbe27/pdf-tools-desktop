# Gọn PDF | Hướng dẫn cho giáo viên

Giải nén **toàn bộ** tệp ZIP vào một thư mục riêng. Mở **Gon-PDF.exe**, để **pdf-tools-cli.exe** cạnh đó. Bản thử Windows x64 chưa ký số. Chỉ dùng bản nhận từ nguồn tin cậy.

## 1. Mở và kiểm tra đề

1. Chọn **Mở PDF…** hoặc kéo một PDF vào cửa sổ. Có thể dùng **Ctrl + O**.
2. Chọn trang ở cột trái hoặc bấm **Trang trước / Trang sau**. Kéo **Thu phóng** để nhìn rõ.
3. So với đề gốc, nhất là các dấu trong “điện trở”, “đường tròn”, dấu trừ, chỉ số dưới, số mũ, vạch phân số và đơn vị như **Ω**, **m/s²**.

Nếu thấy ô vuông, thiếu nét hoặc sai dấu, **chưa dùng bản đó để ra đề**. Mở bản gốc bằng một trình đọc khác để đối chiếu. Ảnh chụp mờ vẫn là ảnh mờ; ứng dụng chưa nhận dạng hay sửa công thức.

## 2. Lấy trang bài tập, bỏ phần thừa

Ví dụ: đề ba trang, giữ trang 3 và 1 theo thứ tự đó, trang 3 cần xoay phải.

1. Bật **Chỉnh thứ tự / xoay trang**. Chọn trang gốc 3, bấm **Xoay phải**, rồi **Đưa lên** hai lần.
2. Chọn dòng ghi **gốc 2** và bấm **Bỏ trang**. Kiểm tra hai dòng còn lại ghi **gốc 3** rồi **gốc 1**.
3. Chọn **Lưu PDF mới…** → **Chọn chỗ lưu bản mới…**. Đặt tên chưa có, ví dụ `Bài tập tuần 1.pdf`.
4. Mở lại tệp vừa lưu, kiểm tra thứ tự, hướng và nét chữ trước khi in. Để in, dùng trình đọc có chức năng in.

Các thay đổi nằm trong cửa sổ cho đến khi lưu. Muốn làm lại từ đầu, mở lại bản gốc. Nếu chỉ muốn lấy hình trang hiện tại, làm theo mục 3.

**Lưu ý:** bản sửa hoặc gộp có thể mất chú thích, liên kết, biểu mẫu và dấu trang. Bỏ một trang không bảo đảm xóa an toàn dữ liệu mật. Không dùng cách này để giấu tên học sinh hay đáp án bí mật.

## 3. Chuyển đổi và gộp

| Nhu cầu | Cách làm | Kiểm tra |
|---|---|---|
| Đưa một trang vào bài giảng | Mở trang → **PDF → ảnh (trang đang xem)** → **PNG…** hoặc **JPG…** → đặt tên mới | Ưu tiên PNG cho nét chữ và đồ thị. Ảnh gồm cả trang, theo hướng đang xem. |
| Gom ảnh chụp bài tập thành PDF | **Ảnh → PDF…** → chọn JPG/PNG → đặt tên PDF mới | Mỗi ảnh một trang A4 ngang hoặc dọc, giữ tỷ lệ, nền trắng. Phóng to để kiểm tra nét nhỏ vì ảnh được nén lại. |
| Nối nhiều bộ đề | **Gộp nhiều PDF…** → **Chọn PDF để gộp…** → chọn các tệp → đặt tên mới | Thứ tự do hộp chọn tệp trả về. Mở lại bản gộp và sắp trang nếu cần. |

## 4. Nếu không lưu được

- **Tên đã có:** chọn tên khác. Không cần xóa bản gốc.
- **Thiếu chương trình xử lý:** giải nén lại trọn gói, không lấy tệp chạy lẻ trên mạng.
- **Tệp bị khóa, có chữ ký hoặc hỏng:** dùng bản nguồn hợp lệ, không khóa, chưa ký để chỉnh. Giữ riêng bản đã ký.
- **Tệp quá lớn hoặc xử lý quá lâu:** chia thành các lô nhỏ hơn. Tối đa 48 MiB/tệp, 96 MiB/lô, 40 tệp/lô, 240 trang PDF, 128 MiB đầu ra. Mỗi chiều ảnh nhập tối đa 6.500 px.

Khi báo lỗi, ghi lại nút đã bấm, thứ tự trang, nội dung báo lỗi và phiên bản Windows. Dùng mẫu tự tạo thay vì gửi đề riêng, bài làm hoặc thông tin học sinh.
