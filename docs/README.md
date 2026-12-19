# Gọn PDF 0.1 | Tài liệu dự án

**Mục tiêu:** giúp giáo viên Toán, Vật lý THCS và THPT xem đề, chọn trang để in và chuyển giữa ảnh với PDF ngay trên Windows x64. Tài liệu nằm trên máy. Bản thử ưu tiên giữ đúng hình dáng trang, dấu tiếng Việt, chỉ số, căn và phân số.

| Tôi muốn… | Đọc |
|---|---|
| Mở đề, sắp trang, ghép ảnh, xuất hình bài tập | [01 · Hướng dẫn cho giáo viên](01-huong-dan.md) |
| Hiểu luồng xử lý và gọi công cụ từ ứng dụng khác | [02 · Kiến trúc và API cục bộ](02-kien-truc-va-api.md) |
| Kiểm tra tiếng Việt, công thức, lỗi và giới hạn | [03 · Kế hoạch kiểm thử](03-kiem-thu.md) |
| Kiểm soát tệp riêng tư và tài sản bên thứ ba | [04 · An toàn và giấy phép](04-an-toan-va-giay-phep.md) |
| Phát triển, đóng gói và bàn giao bản thử | [05 · Quy trình và lộ trình](05-quy-trinh.md) |
| Góp ý về giao diện, chưa đổi mã | [06 · Đọc đề và sắp trang](06-giao-dien.md) |
| Thiết kế OCR Toán–Lý và cách báo số đo | [07 · Hướng OCR và benchmark](07-huong-ocr-toan-ly.md) |
| Hiểu thư mục, tệp agent, chuẩn bị công khai repo | [08 · Cấu trúc repo](08-cau-truc-repo.md) |
| Chuyển đề sang văn bản bằng Google, lưu ý font .VnTime/VNI | [09 · Chuyển bằng Google](09-convert-bang-google.md) |
| Giao việc vòng 3 tăng độ chính xác OCR | [Phiếu việc OCR vòng 3](phieu-gpt-tang-do-chinh-xac-ocr.md) |
| Quy tắc cho người đóng góp và agent | [AGENTS.md](../AGENTS.md), [CONTRIBUTING.md](../CONTRIBUTING.md) |

**Ranh giới bản thử:** chỉnh từng trang, không sửa chữ gốc. “Đọc công thức” hiện là nhìn thấy công thức trong trang PDF hoặc ảnh, chưa nhận dạng thành chữ hay LaTeX. Chưa có chuyển Word, đọc thành tiếng, máy chủ HTTP hay dịch vụ trực tuyến.

**Luồng bàn giao:** nhu cầu giáo viên → mẫu đề tự tạo → tiêu chí đạt → thay đổi mã → kiểm thử CLI và cửa sổ Windows → kiểm giấy phép → đóng gói → mở lại bản giải nén → giáo viên thử và phản hồi. Tài liệu kiểm thử là danh sách việc cần làm, không phải biên bản đã đạt.
