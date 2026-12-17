# Gọn PDF OCR Lab · thử offline trên Windows x64

Giải nén toàn bộ ZIP. Phần điều phối là Rust; OCR chữ in tiếng Việt chạy bằng Tesseract.js/Node đi kèm, không cần npm, Python, AI API hay đăng nhập. Gói không sửa Gọn PDF 0.1. Đừng chạy tệp thực thi tách khỏi thư mục ocr.

    .\gon-pdf-ocr.exe ocr-vie "D:\Anh\dong-van-ban.png" ".\lan-1"

Nếu ảnh scan có chữ nhỏ, hãy thử chạy lại với thư mục mới và thêm --scan. Tuỳ chọn này phóng ảnh đầu vào OCR 1,5× bằng nội suy bicubic của Windows, nhưng trang soát vẫn dùng đúng ảnh gốc. Có thể đọc khá hơn hoặc không; không tự thêm hay xóa ký hiệu. Giới hạn 8 triệu điểm ảnh tính cả sau khi phóng.

    .\gon-pdf-ocr.exe ocr-vie "D:\Anh\dong-van-ban.png" ".\lan-2-anh-scan" --scan

Xuất vùng cần đọc thành PNG; có thể truyền thư mục chứa tệp dạng *-text-*.png thay cho một ảnh. Với PDF trong Gọn PDF 0.1, xuất trang PNG rồi cắt vùng cần đọc. Không tìm bố cục tự động. Đầu ra phải là thư mục mới. Mở lan-1/review.html, so ảnh cạnh chữ OCR, sửa rồi bấm **Duyệt và tiếp tục**. Để làm tiếp lần sau chọn **Lưu bản nháp** rồi **Mở bản nháp**. Xuất JSON, TXT, Markdown sau khi tự duyệt tất cả. Tệp đầu ra và bản nháp chứa dữ liệu thật: đừng chia sẻ nếu có thông tin học sinh.

Công thức: chương trình chỉ nhập LaTeX từ model riêng, không tự OCR công thức. Dự đoán mẫu đã lưu tại benchmarks/ocr/formula/predictions.json trong mã nguồn; chép riêng các ảnh công thức cần soát vào thư mục. Dùng JSON phẳng tên PNG bỏ đuôi → dự đoán gốc. Tên các ảnh có -text- hoặc -formula- để phân biệt hai loại. Có thể xuất đoạn .tex cho công thức đã duyệt (không phải tài liệu TeX hoàn chỉnh). Đừng biên dịch tệp chưa kiểm tra.

    .\gon-pdf-ocr.exe review ".\predictions.json" ".\crops" ".\soat.html"

Lệnh `ocr-vie` (không phải `review`) nhận thêm `--suggestions`:

    .\gon-pdf-ocr.exe ocr-vie "D:\Anh\dong-van-ban.png" ".\lan-3-goi-y" --scan --suggestions

Lệnh này cho phép soát gợi ý đơn vị/ký hiệu và dấu thập phân. Nền vàng là vị trí cần kiểm tra, không phải lỗi chắc chắn. Chọn **Áp dụng** hoặc **Bỏ qua**, rồi kiểm tra ảnh trước khi duyệt. Dạng **JSON soát chi tiết** lưu cả OCR thô, gợi ý và bản đã sửa; JSON thông thường không đổi.

Giới hạn: chưa DOCX/Equation, chưa tái dựng đề, chưa OCR viết tay. Giữ PNG và kết quả OCR thô khi sửa; không chạy LaTeX, không gửi API. Tối đa 2 MiB và 8 triệu điểm ảnh/ảnh, tổng 32 MiB, tối đa 200 vùng. Một worker, dừng khi xong hoặc quá 5 phút. RAM ghi trong timing.json là RSS lấy mẫu riêng tiến trình Node, không phải tổng cả máy.
