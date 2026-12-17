# OCR vòng 3, bước A: chỉnh Tesseract

Chỉ dùng hai bộ dev đã có: 36 vùng chữ Việt hồi quy (18 rõ, 18 scan mô phỏng) và 32 dòng Toán–Lý (16 rõ, 16 chữ nhỏ mô phỏng). Không đọc đáp án để nhận dạng, không sửa dự đoán, không chạy holdout vòng 3. Chấm NFC + gom khoảng trắng như vòng trước, còn mất khoảng trắng giữa hai từ vẫn bị tính. Đây không phải OCR toàn trang.

## Cấu hình và quyết định

Mốc `base1` là PNG gốc, PSM 6, mặc định khoảng trắng, Otsu toàn cục (threshold 0), tiếng Việt LSTM. Mốc `scan15` chỉ thêm phóng bicubic GDI+ 1,5× như cờ `--scan`. Mỗi hàng khác đổi đúng một yếu tố so với `scan15`.

| Cấu hình | Thay đổi |
|---|---|
| psm7 | Cắt đúng một dòng bằng PSM 7 |
| spaces | Giữ khoảng trắng giữa từ (`preserve_interword_spaces=1`) |
| eng / grc | Cùng `vie`, thêm `eng` hoặc `grc` |
| words | Từ đơn vị và mẫu thập phân dùng cú pháp Tesseract nạp vào MEMFS trước khi tái khởi tạo dùng chúng |
| scan2 | Phóng 2× thay vì 1,5× |
| border15 | Thêm viền trắng 15 px sau khi phóng |
| sauvola | Nhị phân hóa cục bộ Sauvola (`thresholding_method=2`) thay vì Otsu |

Chọn cấu hình chỉ khi tăng số dòng Toán–Lý khớp so với `--scan` và không làm tụt 36/36 hồi quy. Không cấu hình nào vượt **20/32** Toán–Lý. Không bật cờ mới trong EXE ở bước A; giữ `--scan` để đánh giá B. `scan2` bớt một lỗi ký tự trên bộ Toán–Lý (14 so với 15 lỗi) nhưng mất một dòng rõ, thêm một dòng nhỏ, không tăng điểm và chậm hơn. PSM 7 không dùng chung cho vùng gồm nhiều dòng, nên 0/36 hồi quy. Cấu hình ngôn ngữ thêm không cải thiện lỗi chữ Toán–Lý. Bảng nhóm lỗi và từng ID nằm trong `score.json` từng lượt, cột số dòng không gộp hai bộ.

Windows 11 build 26100 x64, Ryzen 7 8845HS, khoảng 14,83 GiB RAM, Node 24.13.1, Tesseract.js 7.0.0 + core 7.0.0, một worker CPU. GDI+ tiền xử lý theo vùng; 8 triệu pixel tối đa sau phóng/viền. RAM là RSS cao nhất **lấy mẫu mỗi 25 ms chỉ của Node cùng worker**, không phải đỉnh tuyệt đối hay RAM của PowerShell/GDI+. Nạp gồm khởi tạo worker và việc tái khởi tạo nếu có; median/P95 (nearest rank) đo từng vùng, không gộp bước nạp và tiền xử lý. Sau một lượt khởi động `base1` không chấm được do truyền manifest đời cũ nhầm chế độ, sửa lệnh scorer rồi chạy toàn bộ bảng một lần, không chọn thời gian đẹp nhất.

## Số đo

### regression36

| Cấu hình | Rõ | Scan/chữ nhỏ | Tổng | Lỗi ký tự | Tiền xử lý cả lô (ms) | Nạp (ms) | p50 (ms) | P95 (ms) | Đỉnh Node (MiB) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| base1 | 18/18 | 16/18 | 34/36 | 2/2634 | 3.2 | 152.9 | 58.8 | 91.3 | 118.8 |
| scan15 | 18/18 | 18/18 | 36/36 | 0/2634 | 308.8 | 151.9 | 72.4 | 110.2 | 122.5 |
| psm7 | 0/18 | 0/18 | 0/36 | 1865/2634 | 245.7 | 156.3 | 40.3 | 57.0 | 123.1 |
| spaces | 18/18 | 18/18 | 36/36 | 0/2634 | 226.8 | 148.0 | 75.2 | 111.5 | 124.0 |
| eng | 18/18 | 18/18 | 36/36 | 0/2634 | 210.1 | 207.3 | 73.4 | 110.8 | 135.6 |
| grc | 18/18 | 18/18 | 36/36 | 0/2634 | 211.4 | 158.2 | 73.3 | 110.9 | 127.2 |
| words | 18/18 | 18/18 | 36/36 | 0/2634 | 209.8 | 211.5 | 72.6 | 110.9 | 120.3 |
| scan2 | 18/18 | 18/18 | 36/36 | 0/2634 | 315.1 | 145.8 | 85.3 | 130.8 | 114.8 |
| border15 | 18/18 | 18/18 | 36/36 | 0/2634 | 224.2 | 153.1 | 75.6 | 117.2 | 121.8 |
| sauvola | 18/18 | 18/18 | 36/36 | 0/2634 | 227.3 | 152.8 | 76.0 | 112.0 | 118.5 |

### stem32

| Cấu hình | Rõ | Scan/chữ nhỏ | Tổng | Lỗi ký tự | Tiền xử lý cả lô (ms) | Nạp (ms) | p50 (ms) | P95 (ms) | Đỉnh Node (MiB) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| base1 | 10/16 | 7/16 | 17/32 | 21/1240 | 0.2 | 153.2 | 30.4 | 47.4 | 117.5 |
| scan15 | 10/16 | 10/16 | 20/32 | 15/1240 | 83.6 | 160.4 | 31.9 | 45.1 | 118.9 |
| psm7 | 10/16 | 10/16 | 20/32 | 15/1240 | 81.1 | 154.5 | 30.8 | 44.6 | 121.8 |
| spaces | 10/16 | 10/16 | 20/32 | 15/1240 | 70.6 | 149.2 | 30.1 | 42.5 | 121.6 |
| eng | 9/16 | 8/16 | 17/32 | 28/1240 | 81.6 | 204.8 | 37.4 | 62.1 | 134.0 |
| grc | 9/16 | 10/16 | 19/32 | 17/1240 | 77.1 | 152.5 | 45.8 | 71.1 | 125.4 |
| words | 10/16 | 10/16 | 20/32 | 15/1240 | 71.8 | 206.5 | 30.4 | 42.3 | 122.4 |
| scan2 | 9/16 | 11/16 | 20/32 | 14/1240 | 101.4 | 148.8 | 34.4 | 47.9 | 121.4 |
| border15 | 10/16 | 10/16 | 20/32 | 15/1240 | 85.8 | 151.2 | 31.4 | 44.6 | 118.0 |
| sauvola | 10/16 | 10/16 | 20/32 | 15/1240 | 67.4 | 149.0 | 30.7 | 44.6 | 121.7 |


## Chạy lại

Từ gốc repo, cung cấp Node x64 đã biết nguồn và thư mục runtime đã cài đúng package khóa của OCR Lab (xem [README OCR Lab](../../../experiments/formula-review/README.md)). `-Models` trỏ vào thư mục scratch có ba tệp `vie.traineddata`, `eng.traineddata`, `grc.traineddata` khớp SHA. Khi đo không dùng mạng; script từ chối trọng số khác hoặc thiếu, không tự tải. Chỉ tải asset chuẩn bị trước, không tải ảnh hay gửi OCR ra ngoài.

    .\benchmarks\ocr\r3-text-a\measure.ps1 -NodeExe 'C:\duong-dan\node.exe' -Runtime 'C:\duong-dan\ocr' -Models 'C:\duong-dan\models' -NewOutput 'C:\duong-dan\ket-qua-moi'
    python benchmarks/ocr/r3-text-a/summary.py
    python benchmarks/ocr/score.py benchmarks/ocr/r3-text-a/evidence/regression36/scan15/predictions.json --kind text
    python benchmarks/ocr/score.py benchmarks/ocr/r3-text-a/evidence/stem32/scan15/predictions.json --expected benchmarks/ocr/vie-stem-holdout/expected.json --kind text

`predictions.json` từ OCR thô; `timing.json` ghi từng vùng, phiên bản, máy, RSS, hash trọng số; `score.json` do scorer sinh. Cần Python 3.10+, PowerShell 7 và Windows/ System.Drawing. Thư mục thử nghiệm tự tạo chứa scratch PNG, không sửa nguồn; giữ riêng, không commit scratch.

## Nguồn và giấy phép

Chỉ dùng Tesseract.js/core đã khóa phiên bản trong OCR Lab. Trọng số để đo có giấy phép Apache-2.0, **không đưa vào Git hoặc ZIP** ở bước này. Xem [THIRD-PARTY.txt](THIRD-PARTY.txt). Các cách gọi tham khảo từ [Tesseract.js API](https://github.com/naptha/tesseract.js/blob/v7.0.0/docs/api.md), [hướng dẫn mẫu từ của Tesseract](https://github.com/tesseract-ocr/tessdoc/blob/main/APIExample-user_patterns.md) và [tùy chọn nhị phân hóa](https://github.com/tesseract-ocr/tesseract/blob/main/doc/tesseract.1.asc).
