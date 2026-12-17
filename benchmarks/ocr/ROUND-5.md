# Gọn PDF · OCR vòng 5

## Kết luận

Bốn dòng kết quả là **một nội dung × hai nhóm font × hai cách xuất**,
không phải bốn phép đo độc lập. Cỡ mẫu nội dung tổng hợp: **53 dòng chữ,
8 công thức**; bốn phân số trong dòng bị sai ở cả bốn bản.

- **Đạt mục tiêu nguồn và dòng theo từng nhóm xuất:** 52/53 (98,1132%)
  dòng chữ và 8/8 trang dùng lớp chữ trong *mỗi* tệp. Không gộp bộ.
  Riêng phân nhóm Times New Roman đạt 16/17 (94,1176%); một dấu gọi
  chú thích đi cùng câu. Không khẳng định mọi font đều vượt 95%.
- **Đạt cô lập lỗi trong mẫu đã đo:** không yêu cầu OCR chữ trên bốn
  PDF Word. Trên mỗi bản in có 14 glyph thiếu ánh xạ nằm trong vùng
  công thức; vẫn giữ phần chữ của trang. Chỉ ghi chú nguồn xuất,
  không đổi nội dung theo metadata.
- **Đạt phát hiện vùng theo điểm quan sát:** precision và recall đều
  8/8 trên từng tệp. **Không đạt độ đúng nhận dạng +M:** 4/8 từng tệp,
  dù cả 8 vùng đều được phát hiện. Scan DEV vẫn 33/56; không tuyên bố
  tăng độ đúng scan.

## Chẩn đoán và DEV

[Bước 1](r5-word-dev/DIAGNOSIS.md): mẫu hai cột R4 do PyMuPDF tạo,
không phải Word. Sáu đích ToUnicode 5 chữ số hex ngoài BMP không được
dùng, nhưng làm lopdf bỏ cả map (3.840 glyph). Kiểm PDFium trên bản
gốc; kiểm lopdf trên bản sao sửa đúng sáu mục chỉ dùng chẩn đoán,
không dùng làm mẫu chấm. [Fixture 1b](../../experiments/formula-review/tests/fixtures/R5-BROKEN-CMAP.md)
một trang, JetBrains Mono, 24 glyph từ lỗi nhầm xuống 0.

| DEV / cấu hình đối chứng | Số trước → sau | Ghi chú |
|---|---|---|
| [Word 1a](r5-word-dev/WORD-DEV.md): từng font/cách lưu Word PDF | 16/16 nhãn, 2/2 trang trước sửa | Giữ nguyên; chỉ 2 trang/tệp |
| Word 1a: từng font/cách Print to PDF | 14/16 nhãn, 1/2 trang trước sửa | Hai bullet PUA và hai glyph phân số thiếu ánh xạ |
| [Bộ đọc mục rời](r5-word-dev/CMAP-DEV.md), PyMuPDF DEV R4 | 0/8 → 8/8 trang lớp chữ, 3840 → 0 glyph lỗi | Không vá lopdf, không thêm phụ thuộc |
| [Giữ chữ tốt và tách ký hiệu](r5-word-dev/ROUTING-DEV.md), từng bản in | 1/2 → 2/2 trang, 0 công việc OCR chữ | Hai vùng ký hiệu chưa rõ, một crop công thức có 2 glyph thiếu |
| [Phát hiện công thức DEV R4](r5-word-dev/FORMULA-DEV.md) | Precision 5/15 → 8/8; recall 5/8 → 8/8 | Loại cách gom R4: 10 mảnh lệch khung trên 3 phân số |
| +M INT8, crop DEV R4 mới | Token 1/8; chuẩn hóa 4/8; đổi nghĩa 1/8 | Không sửa dự đoán; không xem là số holdout |
| [Tách cột scan](r5-word-dev/SCAN-DEV.md) | Scan R4 33/56 → 33/56; mẫu hai cột 16/16 theo thứ tự | Scan R4 vẫn 8 yêu cầu; mẫu hai cột 2 crop |

## Holdout một lần

Windows 11 24H2 build 26100.10251, Ryzen 7 8845HS, RAM
15.927.148.544 B; Word 2024 16.0.17932.20670, Rust 1.100.1 GNU.
Bốn PDF từ hai DOCX tự soạn; 8 trang, 53 nhãn chữ, 8 phân số và
3 nhãn ký hiệu mỗi tệp. Hai đường xuất cùng nội dung là phép đo ghép cặp,
không phải các tập độc lập. [Nhãn và SHA nguồn](holdout-r5/README.md)
khóa ở 2f89df7. [Cấu hình EXE/model/OCR](r5-final-config.json) khóa ở
b1de9fe; SHA cấu hình
91f286fda14191941f16b29794b4b4f50187656e8f8897b7a957245114945f85.
Một preflight dưới 2 GiB không khởi chạy gì, không tạo marker. Sau
khi RAM khả dụng đạt ngưỡng, chạy đúng một lượt bốn PDF và một batch
+M INT8 (32 crop); không sửa nhãn, ngưỡng, dự đoán hay EXE.

| Nhóm thân bài / cách xuất | Dòng khớp; Wilson 95% | CER | Nguồn | Vị trí dòng đúng |
|---|---|---|---|---|
| JetBrains Mono / Lưu PDF | 52/53; 90,0571–99,6662% | 48/1192 | 8/8 | 41/53 |
| JetBrains Mono / Print to PDF | 52/53; 90,0571–99,6662% | 46/1192 | 8/8 | 41/53 |
| Font Windows / Lưu PDF | 52/53; 90,0571–99,6662% | 48/1192 | 8/8 | 49/53 |
| Font Windows / Print to PDF | 52/53; 90,0571–99,6662% | 46/1192 | 8/8 | 49/53 |

Wilson 95% cho 8/8 nguồn là 67,5592–100%, không chứng minh cận
dưới ≥95%. Điểm lỗi chữ chính: gắn số gọi chú thích "1" vào câu nguồn
(1 nhãn/tệp), thêm 3 đầu ra chữ ngoài hộp nhãn/tệp khiến CER lớn hơn
một lỗi dòng. Thứ tự đọc chưa hoàn hảo do ô bảng/chú thích. Ký hiệu
chưa rõ được tách thành 1 vùng mỗi bản Lưu, 3 vùng mỗi bản Print; đây
là số vùng soát, không phải điểm trúng từng ký hiệu.

| Font thân bài Windows | Lưu PDF, chữ | Print to PDF, chữ | Wilson 95% của từng lượt |
|---|---:|---:|---|
| Arial | 12/12 | 12/12 | 75,7506–100% |
| Calibri | 11/11 | 11/11 | 74,1167–100% |
| Cambria | 13/13 | 13/13 | 77,1905–100% |
| Times New Roman | 16/17 | 16/17 | 73,0180–98,9540% |

| Nhóm / cách xuất | Precision / recall (IoU ≥ 0,5) | Token / chuẩn hóa an toàn | Đổi nghĩa xác nhận |
|---|---|---|---|
| JetBrains Mono / Lưu PDF | 8/8 / 8/8 | 4/8 / 4/8 | 4/8, chèn số 1 |
| JetBrains Mono / Print to PDF | 8/8 / 8/8 | 4/8 / 4/8 | 4/8, chèn số 1 |
| Font Windows / Lưu PDF | 8/8 / 8/8 | 4/8 / 4/8 | 4/8, chèn g |
| Font Windows / Print to PDF | 8/8 / 8/8 | 4/8 / 4/8 | 4/8, chèn g |

Wilson 95% phát hiện 8/8 = 67,5592–100%; khớp 4/8 = 21,5216–78,4784%.
Mỗi tệp có 4/4 phát hiện công thức đứng riêng và 4/4 phát hiện trong
dòng. Sai nhận dạng đều ở bốn công thức trong dòng mỗi tệp; xác nhận
lỗi đổi nghĩa ở [bản rà riêng](evidence/r5-holdout/meaning-review.json),
không sửa LaTeX thô. Nghi ký tự từ chữ liền kề lọt vào ảnh cắt;
đây là giả thuyết cho vòng 6, không dùng để chỉnh cấu hình R5.

| Lượt Word | Thời gian đầu-cuối (ms) | P50/P95 phần xử lý chủ động mỗi trang (ms) | RAM đỉnh cha tuyệt đối (B) |
|---|---:|---:|---:|
| JetBrains Mono / Lưu PDF | 1866,68 | 209,87 / 307,63 | 297345024 |
| JetBrains Mono / Print to PDF | 1860,03 | 207,82 / 314,87 | 267976704 |
| Font Windows / Lưu PDF | 1902,64 | 210,56 / 332,45 | 295890944 |
| Font Windows / Print to PDF | 1913,61 | 214,26 / 304,72 | 262537216 |

Phần chủ động gồm giải mã trang, lập vùng, raster/cắt, ráp đầu ra;
không chia chi phí mở PDF và ghi tệp chung cho trang. OCR chữ bằng 0.
Một batch công thức 20.101,53 ms đầu-cuối; xác minh 354,49 ms, nạp
2.050,16 ms, trung vị/P95/max sau nạp 475,07/849,39/894,11 ms.
RAM đỉnh tuyệt đối của con 1.034.592.256 B (~986,66 MiB). RAM khả dụng
trước nạp 2.172.420.096 B. Đạt trần 1,6 GiB và 3 s/vùng; không cộng
đỉnh cha/con.

## Bàn giao / vòng 6

Windows OCR Lab cargo test offline với formula-ort: 30/30. Chrome
159.0.8154.59, smoke DEV ghi chú xuất PDF, tô vàng ký hiệu, không rò
chữ công thức thiếu; 0 lỗi JS và 0 yêu cầu mạng. Không đổi app Gọn PDF
0.1, không đóng gói EXE, model, DLL hay PDF nhúng font Windows.

Chấm lại không OCR:
    python -B benchmarks/ocr/run_holdout_r5.py score benchmarks/ocr/evidence/r5-holdout NOI_MOI.json
SHA kết quả tái chấm 4500b14c1c48abb88a1ba5da7c6857a40a046ec5582501335d5b3b5f4d417af7.
Thời gian, chữ và LaTeX thô nằm trong evidence/r5-holdout.

Vòng 6: xây DEV riêng cho công thức trong dòng; chặn ảnh lẫn ký tự
văn xuôi bằng mép glyph/crop, không cắt tử–mẫu; đo đổi nghĩa và tỷ
lệ công thức cần soát. Tách chỉ số chú thích và kiểm thứ tự bảng.
Khóa một holdout độc lập mới trước tinh chỉnh; không dùng R5 làm
holdout lần nữa.

Chấm lại bằng bộ chấm vòng 6 sẽ ghép rà nghĩa theo đúng ca và LaTeX thô.
Không đổi score.json đã lưu. SHA kết quả mới: 316efad20ee595f22a33ca84c2f79cc788d52742dc0a75633ccfb3302e551a89.
