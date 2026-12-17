# Bước 1a · DEV xuất từ Word, trước khi sửa bộ đọc

Windows 11 24H2 build 26100.10251; Word 2024 16.0.17932.20670
(COM build 16.0.17932). Hai DOCX tổng hợp, mỗi tài liệu hai trang,
cùng văn bản: cột đôi, bảng, bullet, chữ fi/fl (không khẳng định Word
đã tạo glyph ligature thực), chân trang, text box và một phân số OMML.
Thân bài dùng JetBrains Mono (SIL OFL) hoặc Arial (Windows).
Cả hai lối xuất từ cùng DOCX: Word ExportAsFixedFormat (PDF), Word
PrintOut đồng bộ tới Microsoft Print to PDF. PDF xuất ra có font
riêng cho bullet/OMML (Symbol/Cambria Math hoặc CID subset của driver),
kể cả với thân bài dùng font tự do; **không file PDF/DOCX nào đưa vào Git**.

Reader R4 SHA-256 8b0a95b2735e290c4e1dcb68a027c305bba6bbd33bfb543da413ebc92ff396fe,
lệnh extract (không chạy OCR); đối chứng PDFium 153.0.7999.0 /
pypdfium2 5.13.0, DLL SHA-256 79fdc6e63b039e7b9af841e3f83003f07493b10d0965efe91bba8455f70cd9d5.
Điểm là số nhãn chữ khớp NFC và chuẩn hóa khoảng trắng trong phần
lớp chữ giữ lại, không tính thứ tự, hình dạng bullet hay nội dung
phân số vào mẫu số. Trang đúng nguồn là trang còn lớp chữ dùng được
theo nhãn, không phải kết quả của OCR.

| Font thân bài / đầu xuất | Nhãn chữ bộ đọc R4 | Trang đúng nguồn | Glyph gắn OCR | PDFium nhãn chữ |
|---|---:|---:|---:|---:|
| JetBrains Mono / Word PDF | 16/16 | 2/2 | 0/255 | 16/16 |
| Arial / Word PDF | 16/16 | 2/2 | 0/255 | 16/16 |
| JetBrains Mono / Microsoft Print to PDF | 14/16 | 1/2 | 4/255 | 16/16 |
| Arial / Microsoft Print to PDF | 14/16 | 1/2 | 4/255 | 16/16 |

Riêng kiểm thứ tự: cả bốn lượt của bộ đọc đúng trình tự nhãn trang 2
(hai cột); không đúng ở trang 1 có bảng. Ô được nhóm theo cột thay
vì hàng, nên 16/16 không có nghĩa là bố cục đúng.
PDFium cũng có thể chèn dấu cách hoặc phân dòng khác; xem văn bản
và hộp ký tự thô, không suy rộng điểm nhãn thành chất lượng bố cục.

**Khuyến nghị cho tài liệu Word:** chọn **Lưu dưới dạng PDF** thay cho
**Microsoft Print to PDF**. Đây chỉ là khuyến nghị cách xuất, không tự
chỉnh nội dung dựa vào Producer/Creator. Cỡ mẫu DEV nhỏ: 16 nhãn chữ
trên 2 trang mỗi tệp; không đại diện cho mọi Word hoặc máy in.

## Vì sao đã dừng sau DEV

- Không tái hiện sáu mục ToUnicode hỏng kiểu PyMuPDF trên hai kiểu xuất Word;
  đối chứng không chứng minh mọi CMap Word hợp lệ.
- Cả hai PDF **in** ánh xạ CID 0078 của bullet thành U+F0B7 (khu vực
  riêng, CMap hợp cú pháp) và có hai CID phân số 0B3B, 0B3D trong font
  chỉ khai báo codespace, không ánh xạ hai mã. Bộ đọc thay hai glyph
  công thức bằng U+FFFD; PDFium cũng không đọc chúng thành 7/9, dù
  giữ được nội dung chữ của hai dòng bullet. Đây là mất ánh xạ chữ
  của công thức ngay tại lối in, không phải parse từ chối cả CMap
  theo dạng sáu mục sai của R4. Lối Word lưu PDF có cả 7 và 9.
- Việc kéo hai dòng bullet và trạng thái cả trang theo bốn glyph
  xấu là vấn đề riêng của bộ đọc. Tách hai nguyên nhân trước khi
  đặt tiêu chí holdout. Không sửa bộ đọc hoặc chọn ngưỡng; không
  bắt đầu ca hồi quy bước 1b hay holdout vì điều kiện dừng.

Công thức và tiêu chí xác định nguồn của holdout chưa được chấm.
Hash từng PDF, lựa chọn font thực tế, văn bản thô và hộp ký tự
PDFium nằm trong measurement-word-dev.json. Nhãn có sẵn để chấm
lại, chỉ là dữ liệu tổng hợp. Tái tạo DOCX từ generate-word-dev.py
(runs with python-docx), export bằng export-word-dev.ps1 trên Windows
có Word và máy in PDF, rồi chạy measure-word-dev.py THU_MUC EXE_R4
với PyMuPDF và PDFium đã cài ngoại tuyến. Lượt xuất Word mới có thể
khác byte PDF; không dùng nó để thay thế hash đã đo.
