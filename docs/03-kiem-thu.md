# Kiểm thử Gọn PDF | Tiếng Việt và Toán, Vật lý

**Phân biệt hai việc:** xem đúng hình công thức trên trang và nhận dạng công thức để sửa là hai phép thử khác nhau. Bản 0.1 chỉ xét việc thứ nhất.

## Mẫu kiểm thử không có dữ liệu thật

Tự tạo một đề 3 trang, mỗi trang có số trang gốc rõ ràng. Dùng đường dẫn có dấu và khoảng trắng, ví dụ `Đề kiểm tra/Toán và Vật lý 12.pdf`.

1. Trang 1: “Đường tròn ngoại tiếp”, “Điện trở tương đương”, “độ lớn của lực”. Thêm **x² + √9 = 7**, **x₁ ≤ x₂**, **Δ ≥ 0**, một phân số xếp dọc, đường kẻ và mũi tên vectơ.
2. Trang 2 ngang: đồ thị có hai trục, chú thích sát mép, **R = 12 Ω**, **g = 9,8 m/s²** và dấu trừ **−**.
3. Trang 3: ảnh chụp một bài tự viết, xoay lệch 90° để thử sửa hướng. Chuẩn bị thêm PNG nền trong và JPG dọc.

Giữ ảnh đối chiếu khi xem PDF nguồn bằng trình đọc độc lập. Ghi SHA-256 tệp gốc trước và sau thử. Chỉ dùng đề thật khi được phép, giữ trên máy.

## Ma trận nghiệm thu

Đây là **checklist**, không phải kết quả chạy tự động. Ghi riêng từng dòng: Đạt / Lỗi / Chưa thử.

| ID | Thao tác | Điều kiện đạt |
|---|---|---|
| T01 | Mở từ nút, Ctrl + O và kéo thả | Đủ 3 trang, tên có dấu, chọn trang khớp nội dung. |
| T02 | Xem 3 trang, phóng to, thu nhỏ | Không mất dấu, số mũ, chỉ số dưới, gạch ngang phân số, nét căn, trục hay đơn vị so với nguồn. |
| T03 | Đưa trang 3 lên đầu, xoay phải, bỏ trang gốc 2, lưu mới | Mở lại: đúng 2 trang gốc 3 rồi 1; hướng đúng; mã băm nguồn không đổi. |
| T04 | Xuất một trang sau xoay thành PNG và JPG | Đúng trang và hướng; cạnh dài 2.300 px từ cửa sổ. Chạy CLI với cạnh 1.500 px, kiểm bằng kích thước ảnh thực. |
| T05 | Ghép PNG, JPG; nối hai PDF | Nền trắng, không bóp méo, đủ trang; kiểm thứ tự hộp chọn và thứ tự CLI riêng. |
| T06 | Chọn tên đã tồn tại, cả tên nguồn; hủy lưu | Không ghi đè. Mã băm cả nguồn và tệp đích cũ không đổi. |
| T07 | PDF có mật khẩu, có chữ ký số, hỏng | Báo lỗi với tệp khóa/hỏng; sửa hoặc gộp tệp có chữ ký phải bị chặn. Không xác nhận chữ ký hợp lệ. |
| T08 | Trang 0, quá số trang, góc 4, cạnh 127/3.501, sai đuôi ảnh | CLI trả lỗi, không tạo tệp kết quả hợp lệ. Đối chứng với góc 0/3, cạnh 128/3.500. |
| T09 | 41 tệp, 241 trang, ảnh rộng 6.501 px, vượt giới hạn dung lượng | Báo lỗi có thể hiểu, không ghi đè. Đối chứng bằng mẫu đúng ngưỡng, các giới hạn khác vẫn thỏa. |
| T10 | Mở gói giải nén ở màn hình 100%, 150%, 250%; thử khi ngắt mạng | Cửa sổ phản hồi, không cắt nút hoặc dấu tiếng Việt; xem và lưu được khi ngoại tuyến. |
| T11 | Thử bản sao gói thiếu CLI; kiểm trường hợp quá thời gian | Hiện lỗi thay vì treo. Sau lỗi thử mở lại mẫu tốt. Kiểm tệp tạm và kết quả dở dang. |

## Ghi kết quả

```text
Phiên bản / SHA-256 ZIP:
Windows / tỷ lệ hiển thị:
Mẫu và mã băm nguồn trước → sau:
ID / cửa sổ hay CLI / bước đã thực hiện:
Mong đợi / thực tế / kết luận:
Bằng chứng đã loại thông tin cá nhân:
Chưa thử / người kiểm / ngày:
```

Không suy từ CLI đạt sang toàn bộ nút giao diện đạt. Không dùng so sánh từng pixel làm tiêu chí duy nhất cho JPG. Nếu dấu hoặc ký hiệu sai làm thay đổi nghĩa đề, dừng phát hành và giữ mẫu tối giản để kiểm hồi quy.
