# Bước 4 · giữ chữ hợp lệ và soát đúng vùng

Bốn PDF DEV 1a, mỗi tệp chỉ 16 nhãn chữ trên 2 trang. Đo trên Windows
11 24H2; runtime formula-ort build offline, lệnh extract --route không
nạp model công thức. Dự đoán vùng, số glyph và timing: route-dev-evidence.json.

| Nhóm / cách xuất | Trang dùng lớp chữ R4 → R5 | Yêu cầu OCR chữ R5 | Ký hiệu chưa rõ | Công thức thiếu ánh xạ |
|---|---:|---:|---:|---:|
| JetBrains Mono / Lưu PDF | 2/2 → 2/2 | 0 | 0 | 0 |
| Arial / Lưu PDF | 2/2 → 2/2 | 0 | 0 | 0 |
| JetBrains Mono / Print PDF | 1/2 → 2/2 | 0 | 2 | 1 vùng / 2 glyph |
| Arial / Print PDF | 1/2 → 2/2 | 0 | 2 | 1 vùng / 2 glyph |

Hai dòng bullet của cả hai bản in giữ nguyên phần chữ D03/D04; bullet
PUA không suy ra nội dung. Chỉ tra Adobe Symbol encoding byte 0xB7
cho Symbol/SymbolMT không có ToUnicode và không có bảng riêng; chưa
bật tra Wingdings. Vùng công thức lỗi không có trường chữ dự đoán.
Vùng có ảnh ký hiệu được soát riêng, không gửi ảnh sang OCR chữ.

Chọn ngưỡng > 1/2 ký tự không phải ký hiệu của từ bị thiếu ánh xạ
để đưa đúng đoạn hỏng sang OCR. Tùy chọn đưa OCR mỗi khi gặp glyph lạ
không phù hợp với ca bullet PUA của DEV; đánh dấu, không OCR, là lựa
chọn bảo toàn chữ. Trường hợp không vượt ngưỡng dùng ảnh soát để
tránh ghép chữ do OCR dự đoán vào chữ hợp lệ. Không tinh chỉnh theo
holdout. Số glyph trên từng vùng là số glyph nguồn; nếu một crop OCR
nở thành nhiều dòng, số đếm theo crop không được cộng lặp.

PDF Print to PDF có thể đặt tên CIDFont+F*; nhận ra font toán qua bảng
MATH trong font nhúng, không vì chuỗi Producer/Creator. Cỡ font nhúng
kiểm trước/sau giải nén, không phải một trần cứng của quá trình giải nén.
Metadata Microsoft Print to PDF chỉ điều khiển ghi chú dùng Lưu dưới dạng PDF.
