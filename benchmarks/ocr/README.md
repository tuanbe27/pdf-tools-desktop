# Gọn PDF • Bộ kiểm thử nhận dạng chữ và công thức 01

Mở **01-phieu-luyen-tap.pdf** để in hoặc tìm chữ trong trình đọc có hỗ trợ. Mở **02-phieu-scan.pdf** để thử với trang chỉ chứa ảnh. Hai tệp cùng nội dung: trang 1 Toán THCS, trang 2 Vật lí THPT, trang 3 Toán THPT. Mỗi trang có 6 câu xếp hai cột, đọc hết cột trái trước. Các ô "Đáp số" để trống cho học sinh; chuẩn so sánh OCR là bản chép đề bài, không phải lời giải.

## Kết quả đo trên ảnh cắt sẵn

Đây là **mốc so sánh của Tesseract.js tiếng Việt**, không phải kết quả OCR tích hợp trong Gọn PDF. Mỗi câu có hai phiên bản nên chỉ có 18 đoạn văn khác nhau. Đầu vào là PNG cắt sẵn, không phải yêu cầu máy tự tìm vùng trên cả trang.

| Đầu vào | Đúng cả đoạn | Sai cả đoạn hoặc một phần | Số chỉnh sửa / kí tự chuẩn | CER |
|---|---:|---:|---:|---:|
| Chữ in 216 dpi | 18/18 (100%) | 0 | 0/1.317 | 0% |
| Quét mô phỏng 108 dpi | 16/18 (88,89%) | 2 | 2/1.317 | 0,152% |
| 18 công thức × 2 chất lượng | Chưa đo | | | |
| Phát hiện vùng và thứ tự đọc hai cột | Chưa đo | | | |

Hai lỗi đọc sai ở bản quét mô phỏng:
- [P05](crops/P05-text-scan.png), trang 2: “bao **nhiêu** mét?” thành “bao **nhiều** mét?”. Sai dấu.
- [A02](crops/A02-text-scan.png), trang 3: “**đồ thị**” thành “**đồ. thị**”. Thừa dấu chấm.

Gọn PDF 0.1 trên Windows đọc số trang đúng 3 + 3 và xuất PNG cả 6 trang ở cạnh dài 840 px qua pdf-tools-cli. Đây là kiểm tra hiển thị, **không** phải nhận dạng. Không suy rộng tỉ lệ trên cho đề thi thật, chữ viết tay, ảnh chụp điện thoại, phông chữ khác hoặc công thức.

## Dữ liệu để tự đối chiếu

- `expected.json`: 72 ID, mỗi ID ghi loại, chất lượng, đường dẫn ảnh, nội dung đúng, trang, cột, hàng, hình chữ nhật theo điểm PDF từ góc trái trên. `reading_order` liệt kê các vùng trên từng trang; chỉ gồm đề và công thức, không tính tiêu đề, mã hoặc chỗ điền đáp số.
- `crops/`: 18 vùng tiếng Việt + 18 công thức, mỗi vùng có ảnh rõ và ảnh quét. Bản quét chuyển xám, giảm từ 216 xuống 108 dpi, làm mờ Gaussian 0,65 px, giảm tương phản, nén JPEG chất lượng 47. Ảnh cắt lưu PNG để không nén mất dữ liệu lần nữa.
- `predictions.vie.json` lưu chữ OCR nguyên gốc. `report.vie.json` lưu từng cặp đúng/thực tế, số lỗi, tổng theo nhóm và dấu kiểm SHA-256. Chữ cái Hy Lạp, phân số, căn, chỉ số, tích phân có chuẩn LaTeX trong `expected.json`, chưa có dự đoán.
- `score.py`: Python 3.10+, không cần cài thêm. Chạy tại thư mục này:

```text
python score.py --self-test
python score.py predictions.vie.json --kind text --out ket-qua-moi.json
```

Muốn thử công cụ khác, sao chép `predictions.template.json` thành `du-doan.json`, điền đầu ra thô theo mã ảnh, không đưa nội dung chuẩn vào máy nhận dạng. Ví dụ cho công thức:

```text
python score.py du-doan.json --kind formula --out cong-thuc.json
```

Chọn `--kind text`, `formula` hoặc `all` (mặc định). Mỗi nhóm luôn có 18 mẫu; khóa thiếu, chuỗi rỗng hoặc null đều tính là không khớp. ID lạ hoặc trùng bị từ chối. Chữ chuẩn hóa Unicode NFC, gộp khoảng trắng; giữ dấu, chữ hoa/thường, dấu câu. CER = tổng khoảng cách Levenshtein / tổng số kí tự chuẩn sau chuẩn hóa, tính cả khoảng trắng. LaTeX so khớp chuỗi token, bỏ khoảng trắng định dạng nhưng giữ ranh giới lệnh. Không so tương đương đại số; ví dụ `x^2` khác `x^{2}`. Cần rà tay trước khi kết luận công thức sai.

## Tái lập

Chạy lại OCR là tùy chọn. Đã dùng Node 24.13.1, Tesseract.js 7.0.0, core 7.0.0, @tesseract.js-data/vie 1.0.0 (4.0.0/vie.traineddata.gz), LSTM only, PSM 6, không xử lý thêm. Hai lượt khớp nhau. Có thể chép `baseline-vie.cjs` sang thư mục thử riêng, cài tại đó và chạy lệnh trong CMD hoặc PowerShell 7.4+ để đầu ra UTF-8 không bị chuyển mã:

```text
npm install --save-exact --ignore-scripts --no-fund --no-audit tesseract.js@7.0.0 tesseract.js-core@7.0.0 @tesseract.js-data/vie@1.0.0
node baseline-vie.cjs "duong-dan-thu-muc-ocr" > output.json
```

Chỉ cần `generate.py` khi muốn dựng lại đề. Chạy trên bản sao riêng vì nó ghi lại dữ liệu mẫu. Đã dùng ReportLab 4.4.9, Pillow 13.0.0, pypdf 6.21.4, pypdfium2 5.13.0 và DejaVu Sans 2.37. Chạy `python generate.py "duong-dan/DejaVuSans.ttf"`. Tạo lại hoặc đổi phiên bản có thể làm thay đổi ảnh: phải đo lại, không ghép kết quả cũ với mẫu mới.

Đề tự soạn, không chứa hồ sơ cá nhân hay tài liệu bên ngoài. Phông [DejaVu Sans](https://dejavu-fonts.github.io/) được nhúng một phần vào PDF gốc. Thông báo bản quyền của phông lấy từ chính tệp TTF, xem `FONT-LICENSE.txt`. Không kèm tệp phông hoặc mô hình OCR.

Xem [vòng 3 và các bộ dev](ROUND-3.md); [holdout khóa](holdout-r3/README.md) không được dùng để chọn tham số.
