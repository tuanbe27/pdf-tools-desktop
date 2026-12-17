# Gọn PDF OCR Lab · thử offline trên Windows x64

Giải nén toàn bộ ZIP. Phần điều phối là Rust; OCR chữ in tiếng Việt chạy bằng Tesseract.js/Node đi kèm, không cần npm, Python, AI API hay đăng nhập. Gói không sửa Gọn PDF 0.1. Đừng chạy tệp thực thi tách khỏi thư mục ocr.

    .\gon-pdf-ocr.exe ocr-vie "D:\Anh\dong-van-ban.png" ".\lan-1"

Nếu ảnh scan có chữ nhỏ, hãy thử chạy lại với thư mục mới và thêm --scan. Tuỳ chọn này phóng ảnh đầu vào OCR 1,5× bằng nội suy bicubic của Windows, nhưng trang soát vẫn dùng đúng ảnh gốc. Có thể đọc khá hơn hoặc không; không tự thêm hay xóa ký hiệu. Giới hạn 8 triệu điểm ảnh tính cả sau khi phóng.

    .\gon-pdf-ocr.exe ocr-vie "D:\Anh\dong-van-ban.png" ".\lan-2-anh-scan" --scan

Xuất vùng cần đọc thành PNG; có thể truyền thư mục chứa tệp dạng *-text-*.png thay cho một ảnh. Với PDF trong Gọn PDF 0.1, xuất trang PNG rồi cắt vùng cần đọc. Không tìm bố cục tự động. Đầu ra phải là thư mục mới. Mở lan-1/review.html, so ảnh cạnh chữ OCR, sửa rồi bấm **Duyệt và tiếp tục**. Để làm tiếp lần sau chọn **Lưu bản nháp** rồi **Mở bản nháp**. Xuất JSON, TXT, Markdown sau khi tự duyệt tất cả. Tệp đầu ra và bản nháp chứa dữ liệu thật: đừng chia sẻ nếu có thông tin học sinh.

## Thử trích và soát PDF

`extract` là chế độ thử nghiệm riêng của OCR Lab, không bật trong Gọn PDF 0.1 và không thay cách chạy `ocr-vie`. Đầu ra phải là thư mục mới.

```powershell
.\gon-pdf-ocr.exe extract "D:\TaiLieu\phieu.pdf" ".\nhap-tu-pdf"
.\gon-pdf-ocr.exe extract "D:\TaiLieu\phieu.pdf" ".\nhap-kem-ocr" --route
```

Lệnh đầu chỉ đọc lớp chữ và báo vùng chưa đọc được. Lệnh thứ hai giữ chữ Unicode dùng được, đổi TCVN3/VNI đã nhận dạng chắc chắn, chỉ OCR chữ ở trang/vùng thiếu lớp chữ đáng tin cậy, và lưu ảnh các vùng nghi là công thức để soát. Không gửi PDF hoặc ảnh đi đâu; OCR dùng Tesseract.js đi kèm, không dùng luật gợi ý vòng 3 trong luồng này.

Mở `review.html` để xem nguồn và lý do mỗi vùng. `layout.json` giữ vị trí theo điểm PDF, gốc trái trên của trang hiển thị, cùng nhãn nguồn. `predictions.json` là bản nháp phẳng; `route-timing.json` ghi thời gian. Khi có đầu vào OCR, `ocr-raw/` giữ riêng dự đoán thô và hộp dòng. `crops/` giữ ảnh cắt công thức. Vùng công thức là ứng viên, không tự coi là LaTeX đã đọc đúng. Không ghi đè hoặc sửa PDF gốc. Với PDF có chữ dọc, lớp chữ tùy biến hay bảng phức tạp, so với tài liệu gốc trước khi đưa vào đề bài.

## Công thức +M ngoại tuyến (chỉ bản thử nghiệm)

Bản EXE mặc định không đi kèm model hoặc DLL và không tự tải gì. Chỉ với bản build có tính năng `formula-ort`, đặt gói tài nguyên đúng SHA-256 theo [hướng dẫn gói công thức](FORMULA-PACK.md), rồi dùng thư mục ảnh cắt riêng:

```powershell
.\gon-pdf-ocr.exe formula-plusm fp32 .\nhap-kem-ocr\crops .\cong-thuc-moi.json
```

Lệnh này yêu cầu ít nhất 2 GiB RAM vật lý trống và chạy trong tiến trình con. JSON chứa dự đoán LaTeX, mã token thô và thời gian; chỉ dùng sau khi so ảnh với từng dấu, số mũ, phân số và hàm. Không dùng kết quả thay thẳng vào đề.

## Soát kết quả OCR và LaTeX từ tệp

Với lệnh `review`, chương trình chỉ nhập LaTeX từ tệp dự đoán, không chạy nhận dạng công thức. Dự đoán mẫu đã lưu tại benchmarks/ocr/formula/predictions.json trong mã nguồn; chép riêng các ảnh công thức cần soát vào thư mục. Dùng JSON phẳng tên PNG bỏ đuôi → dự đoán gốc. Tên các ảnh có -text- hoặc -formula- để phân biệt hai loại. Có thể xuất đoạn .tex cho công thức đã duyệt (không phải tài liệu TeX hoàn chỉnh). Đừng biên dịch tệp chưa kiểm tra.

    .\gon-pdf-ocr.exe review ".\predictions.json" ".\crops" ".\soat.html"

Lệnh `ocr-vie` (không phải `review`) nhận thêm `--suggestions`:

    .\gon-pdf-ocr.exe ocr-vie "D:\Anh\dong-van-ban.png" ".\lan-3-goi-y" --scan --suggestions

Lệnh này cho phép soát gợi ý đơn vị/ký hiệu và dấu thập phân. Nền vàng là vị trí cần kiểm tra, không phải lỗi chắc chắn. Chọn **Áp dụng** hoặc **Bỏ qua**, rồi kiểm tra ảnh trước khi duyệt. Dạng **JSON soát chi tiết** lưu cả OCR thô, gợi ý và bản đã sửa; JSON thông thường không đổi.

Giới hạn: chưa DOCX/Equation, chưa tái dựng đề, chưa OCR viết tay. Giữ PNG và kết quả OCR thô khi sửa; không chạy LaTeX, không gửi API. Tối đa 2 MiB và 8 triệu điểm ảnh/ảnh, tổng 32 MiB, tối đa 200 vùng. Một worker, dừng khi xong hoặc quá 5 phút. RAM ghi trong timing.json là RSS lấy mẫu riêng tiến trình Node, không phải tổng cả máy.

### Tài liệu Word

Ưu tiên **Lưu dưới dạng PDF** trong Word, thay cho **Microsoft Print to PDF**.
Kiểu in có thể không giữ ánh xạ của một số glyph công thức. Nếu thấy nguồn
Microsoft Print to PDF trong metadata, màn soát hiện khuyến nghị này;
không thay đổi nội dung theo tên phần mềm tạo PDF. Chữ có ánh xạ hợp lệ
vẫn dùng lớp chữ. Ký hiệu chưa rõ được đánh dấu; công thức thiếu ánh xạ
chỉ đưa ảnh của toàn vùng vào soát hoặc +M tùy chọn, không xuất chữ dở dang.

### So công thức với lớp chữ (tùy chọn vòng 7)

Trong màn soát tạo bằng `formula-check`, chỉ “Đã xác nhận” cho phép duyệt
trực tiếp khi chưa sửa. Với “Bắt buộc so ảnh” hoặc “Lệch”, nhấn ảnh để
phóng, so với bản gốc rồi đánh dấu **Đã so với ảnh**. Thay đổi ô chỉnh
sửa sẽ xóa dấu so và trạng thái duyệt cũ. Không tự thay kết quả +M.
Bản in PDF thường cần so nhiều hơn; ưu tiên **Lưu dưới dạng PDF**.
