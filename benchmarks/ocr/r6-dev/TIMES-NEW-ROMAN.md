# Times New Roman: ký hiệu gọi chú thích (bước 6)

R5 DEV, bản thân bài font Windows: Times New Roman 16/17 trên
mỗi cách xuất. Nhãn không gồm ký hiệu gọi chú thích; bản Lưu PDF và
bản Print đều thực sự vẽ "1" sau dấu chấm trên cùng baseline,
cùng cỡ 11,04 pt (đổi font sang Cambria/CIDFont+F2). Không phải
lopdf đọc sai mã hay OCR chèn ký tự. Bản Lưu có riêng MCID 8 nhưng
đó là Span, không phải vai trò Note/Reference; bản Print không có
StructTreeRoot. Cả hai không đủ để xác định chắc chắn đây là chú
thích thay vì một số có nghĩa trong văn bản.

| Tệp | OCR Lab | PDFium 153.0.7999.0 |
|---|---|---|
| windows-export.pdf | Điều kiện: nhiệt độ ổn định.1 | Điều kiện: nhiệt độ ổn định.1 |
| windows-print.pdf | Điều kiện: nhiệt độ ổn định.1 | Điều kiện: nhiệt độ ổn định.1 |

PDFium chỉ dùng đối chiếu DEV, không thay lopdf. Không xóa số theo
tên font, mép dòng, từ khóa hoặc nhãn; vì vậy giữ nguyên 16/17,
**chưa đạt 95% trên phân nhóm R5 này**. Thêm test bảo toàn chữ số
cùng baseline đổi font. Hướng sau: thể hiện chú thích riêng khi PDF
cung cấp vai trò/ngữ nghĩa đáng tin, và benchmark riêng tài liệu có
chú thích; vòng 6 không nới cách chấm R5 hay sửa nhãn.
