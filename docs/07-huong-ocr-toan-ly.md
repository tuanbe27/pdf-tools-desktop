# Hướng OCR Toán–Lý và cách công bố benchmark

Trạng thái: đề xuất, đối chiếu nguồn ngày 17/12/2026 (UTC+7). Gọn PDF 0.1 chỉ đọc/hiển thị và chỉnh trang PDF, chưa nhận dạng công thức, chưa xuất Word.

## Học gì từ các công cụ

- [DoMate](https://domate.dayhoc.org/#tinh-nang): tham khảo việc dựng công thức thành Equation, giữ bảng/hình và dựng lại từ JSON mà không nhận dạng lại. Hướng của Gọn PDF là bản nháp cục bộ và màn so sánh ảnh gốc với kết quả, không sao chép giao diện hay các mẫu của DoMate. Khả năng trên trang là mô tả của nhà cung cấp, không phải số đo của nhóm.
- [pix2tex / LaTeX-OCR](https://github.com/lukas-blecher/LaTeX-OCR): một ứng viên nhận dạng **ảnh vùng công thức → LaTeX**. Không mặc định là OCR tiếng Việt, nhận dạng bố cục trang hay xuất DOCX. Kiểm tra riêng điều khoản checkpoint/dữ liệu trước khi phân phối trọng số.
- [Detexify](https://detexify.kirelabs.org/): tham khảo tương tác vẽ **một ký hiệu** rồi chọn mã gợi ý. Phù hợp làm công cụ sửa ký hiệu về sau, không phải OCR cả đề hoặc đọc chữ viết tay tùy ý.

## Luồng thử nhỏ trước

1. Người dùng mở PDF/ảnh và chọn trang hoặc khoanh một vùng. PDF có chữ thì ưu tiên lấy lớp văn bản; bản scan thì nhận dạng từng loại vùng.
2. Hiện ảnh gốc cạnh chữ, công thức và hình/bảng của bản nháp. Giữ số trang, khung tọa độ (ghi rõ đơn vị và gốc trục), thứ tự đọc, kết quả gốc và bản đã sửa.
3. Lưu nháp JSON cục bộ, có phiên bản schema/model. Từ bản nháp, dựng lại kết quả mà không gọi OCR lần nữa. Khi xuất Word, thử với công thức Equation sửa được; nếu không chuyển được giữ hình gốc và báo rõ.
4. Cổng qua bước tiếp: giáo viên tự lấy được một công thức và một câu có hình/bảng; sửa được dấu trừ, chỉ số và đơn vị trước khi in. Chưa làm add-in Word, tự gửi tài liệu lên mạng hay mặc định nhận dạng cả cuốn đề.

## Cách đo để có thể chia sẻ

| Phần | Đo gì | Không kết luận gì |
|---|---|---|
| Chữ tiếng Việt | CER = tổng thao tác chèn/xóa/thay ký tự chia tổng ký tự chuẩn; chuẩn hóa Unicode NFC và công bố quy tắc khoảng trắng | Không bỏ dấu, không coi CER là tỷ lệ công thức đúng |
| Công thức | Số vùng LaTeX khớp sau chuẩn hóa an toàn / toàn bộ vùng dự kiến; vùng thiếu hoặc bị lỗi vẫn ở mẫu số. Rà tay các biểu diễn tương đương để báo riêng | Không dùng chuỗi gần giống để kết luận hai công thức tương đương |
| Bố cục | Kiểm riêng thứ tự đọc của hai cột, hình đi đúng câu, ô bảng đủ và nằm đúng hàng/cột | Không suy ra OCR cả trang từ kết quả vùng cắt sẵn |
| Tốc độ | Phiên bản engine/model, CPU/GPU, DPI, số trang/vùng, số lượt, lỗi/timeout; tách lượt đầu khỏi lượt sau nếu có đủ mẫu | Không so với số quảng cáo của sản phẩm khác hoặc gom các bộ mẫu khác nhau |

Báo lỗi theo ID (mất dấu, sai chỉ số, nhầm ký hiệu, sai cột, sai ô, mất hình, không trả kết quả). Tách ảnh rõ và ảnh giả lập scan khó; một tỷ lệ trên bộ mẫu nhỏ không đại diện cho toàn bộ tài liệu thật. Phần trăm kỳ vọng trong ground truth là mục tiêu, không phải kết quả chạy.

Chỉ đưa lên repo tài liệu tự soạn, font/ảnh hợp lệ và ghi nguồn. Không công khai PDF, bài học hoặc dữ liệu học sinh người dùng gửi nếu chưa có quyền. Benchmark công khai có bảng số và cấu hình tái lập, không cần các tài liệu riêng đó.
