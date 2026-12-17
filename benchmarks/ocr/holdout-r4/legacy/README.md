# PDF mã TCVN3 và VNI (mẫu tự soạn)

- `tcvn3.pdf`: 8 trang, dòng chữ thường dùng byte TCVN3 và phông `.VnR4Grid`. Tiêu đề Vn kiểu H dùng chung byte có dấu nhưng hiển thị chữ hoa bằng phông `.VnR4GridH`.
- `vni.pdf`: 8 trang nội dung khác, dùng byte VNI Windows (`VNI-R4Grid`), kể cả hai byte nguyên âm/dấu. Byte dấu là glyph chồng, không dịch vị trí bắt đầu của ký tự kế tiếp.
- Cả hai dùng lệnh văn bản PDF `BT ... Tj ... ET`, phông Type 3 tự vẽ chứa CharProcs, không có bảng ToUnicode, không có ảnh thay cho chữ. Có thể hiển thị độc lập với phông cài trên máy. Hình glyph lưới 5×7 và dấu được tự thiết kế cho bộ mẫu; không lấy từ phông .VnTime, VNI-Times, phông Windows hay tài sản khác. Không mang giấy phép phông bên thứ ba vào repo.
- Đây là **PDF mã cũ tổng hợp**, không đại diện cho độ bao phủ PDF thật dùng phông hãng, nhất là PDF TrueType nhúng, bảng mã tùy biến hoặc tài liệu chuyển đổi sai mã trước khi xuất.
- `expected.json` có SHA-256 từng PDF, thứ tự đọc, nhãn và hình học từng vùng theo pt, gốc góc trái phía trên. Không có công thức rời trong hai nhóm này.
- Công cụ: `generate.py` dùng CPython, ghi PDF 1.4 trực tiếp; PyMuPDF chỉ dùng để kiểm tra cấu trúc và render các vùng, không dùng làm phụ thuộc app và không đo OCR trên holdout. Phiên bản dùng để tạo và kiểm tra được ghi trong nhãn.

Tái tạo ở một thư mục mới (lệnh từ gốc repo):

```powershell
python benchmarks/ocr/holdout-r4/legacy/generate.py --out <thu-muc-moi>
```

Script từ chối ghi đè đầu ra có sẵn. SHA-256 là của các PDF, không phụ thuộc phiên bản renderer nếu byte PDF không thay đổi.


## Kiểm chứng bảng byte VNI

Khi kiểm trước lúc viết bộ lấy chữ, bản tạo PDF ban đầu bị phát hiện dùng
cặp nguyên âm + dấu cho cả **Í/Ì/Ỉ/Ĩ/Ị**, các chữ thường tương ứng và **Ỵ/ỵ**.
Trong VNI Windows, các dạng này là byte đơn (ví dụ **ị = F2**, **ỵ = EE**).
Bản đó có thể hiển thị đúng dấu bằng glyph chồng tự vẽ, nhưng không phải
biểu diễn byte chuẩn của các ký tự bị ảnh hưởng. Đã sửa cách mã hóa và cách
vẽ glyph khớp byte, không đổi chữ tham chiếu, số trang hay tọa độ.

Đối chiếu bảng giá trị byte độc lập của UniKey 4.6 RC2 Build 230919
(https://www.unikey.org/, bản đã có sẵn trên máy kiểm thử, không tải mạng).
SHA-256 của `UniKey.exe` đối chiếu:
`b732b1c198e7b0ebfcb0ef2f5d99f1888b5900460c1fa36ea27d47e8386684b1`.
Bộ tạo kiểm đủ **134/134** ký tự tiếng Việt ngoài ASCII theo giá trị byte,
gồm chữ hoa, chữ thường, một byte và hai byte. Dùng thông tin giá trị mã
độc lập để đối chiếu; không đưa mã nguồn, nhị phân UniKey hay phụ thuộc
UniKey vào repo. Không chạy bộ trích chữ, OCR hoặc model trên mẫu để sửa
lỗi này.
