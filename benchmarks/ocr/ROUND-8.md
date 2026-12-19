# Gọn PDF · OCR vòng 8 (MathType)

## Bước 0 · thông báo giấy phép theo bản build

Đóng gói thử offline trên Windows x64 GNU, từ cùng Cargo.lock. Bản cũ
gọi cargo tree không có feature: danh sách mặc định có 82 crate; bật
formula-ort có 87 crate. Bổ sung libloading, ort, ort-sys, smallvec và
windows-link. Bản thử trung gian còn thiếu năm proc-macro vì dòng cargo
tree có dấu (proc-macro); kiểm ZIP báo đỏ. Đã sửa bộ đọc và kiểm lại.

Gói thử cuối **87/87 thông báo Rust**, có đủ ort và ort-sys, đúng byte
EXE, **0 model và 0 DLL**. Giữ gói mặc định có model vi như trước. Tài
nguyên thử chỉ ở target/ (không phát hành). Lệnh kiểm độc lập:

    python -B experiments/formula-review/tests/package_notices.py ZIP EXE --formula-ort

Trạng thái MathType: chưa đo; chờ tài liệu tự soạn và người soạn duyệt nhãn.

## Trạng thái 19/12/2026 · tạm dừng

Hướng OCR công thức tạm dừng sau bước 0. Chưa dựng tài liệu MathType
theo [SPEC](r8-dev/SPEC.md), chưa chạy engine, chưa có số đo nào cho
MathType; không suy kết quả R7 sang MathType. Giữ nguyên mặc định OCR
Lab và app Gọn PDF 0.1. Muốn làm tiếp thì bắt đầu từ SPEC: dựng hai
tài liệu DEV tự soạn, người soạn duyệt nhãn, rồi mới khóa holdout.

