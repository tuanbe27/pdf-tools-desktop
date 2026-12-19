# Đóng góp cho Gọn PDF

Cảm ơn bạn quan tâm. Quy tắc chi tiết cho người và agent nằm ở [AGENTS.md](AGENTS.md); tệp này tóm tắt quy trình.

## Trước khi bắt đầu

- Mở issue mô tả **việc giáo viên cần làm**, mẫu tái hiện tự soạn (không dùng đề/bài thật), kết quả mong đợi. Xem [docs/05-quy-trinh.md](docs/05-quy-trinh.md).
- Lỗi bảo mật hoặc rò rỉ dữ liệu: **không** mở issue công khai, xem [SECURITY.md](SECURITY.md).

## Môi trường

Windows x64, Rust stable, target `x86_64-pc-windows-gnu` để đóng gói (build/test thường có thể dùng MSVC). Python 3.10+ cho script benchmark. Node chỉ cần khi dựng OCR Lab. Xem [README.md](README.md#build-và-phụ-thuộc).

## Quy trình

1. Tạo nhánh `feat/…`, `fix/…`, `docs/…`, `bench/…` hoặc `chore/…` từ `main`.
2. Với lỗi: thêm test tái hiện trước khi sửa. Với tính năng: test cả trường hợp thất bại.
3. Chạy `cargo test --locked`; với benchmark, `python benchmarks/ocr/score.py --self-test`.
4. Cập nhật tài liệu và `CHANGELOG.md` (mục `Chưa phát hành`) nếu hành vi người dùng thay đổi.
5. Mở PR theo mẫu, ghi rõ đã kiểm gì trên Windows và chưa kiểm gì.

## Không nhận vào repo

- Đề thi, sách, bài làm, ảnh lớp học, tên/thông tin học sinh.
- Tệp `.exe`, `.zip`, model, traineddata, `node_modules/`, font Windows.
- Mã hoặc tài sản sao chép từ sản phẩm khác mà không có giấy phép phù hợp.
- Số benchmark không tái tạo được từ `evidence/`.

## Giấy phép đóng góp

Repo công khai theo [giấy phép MIT](LICENSE) (quyết định ngày 19/12/2026, thay cho hướng GPL-3.0 + CLA ghi ngày 17/12). Đóng góp gửi vào repo được hiểu là phát hành theo cùng giấy phép MIT.
