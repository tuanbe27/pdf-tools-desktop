# Gọn PDF · OCR vòng 4

Đã hoàn tất lượt đo Windows trên DEV và holdout R4. Chữ Unicode/TCVN3/VNI đạt điểm quan sát; bố cục, scan và công thức chưa đạt. [CI Windows của PR #4](https://github.com/tuanbe27/pdf-tools-desktop/actions/runs/49983082296/attempts/2) đã xanh trên commit `19d290b` được gộp. Không đổi mặc định OCR Lab hay app Gọn PDF 0.1.

## Bộ holdout đã khóa

Bước 1 khóa ở `0b51b6526062dc49f45612bc4a15fcee39ecbe8c`, manifest SHA-256 `4db33d26ab2d42ddd092c8df489efaf77f0fbb8915815a8bf3e2b06183c64edd`. Kiểm đúng hash cả năm PDF, 40 trang: Unicode Word/OMML, TCVN3, VNI, bố cục hai cột và scan mô phỏng, mỗi nhóm 8 trang. Hai PDF có font Windows lưu ngoài Git. PDF mã cũ dùng glyph Type 3 tự tạo và byte chuẩn; không đại diện cho mọi PDF phông thương mại. Lỗi byte VNI ở lần dựng trước đã sửa bằng đối chiếu độc lập, không đổi nhãn, khóa trước khi ghi mã trích PDF và không chạy engine lên holdout.

R3 nay là DEV. Kết quả công thức S vòng 3 không phải mốc +M có thể gộp. [Quy tắc chấm vòng 4](SCORING-R4.md) và [kiểm hash](holdout-r4/README.md).

## DEV Windows, không gộp tập

| Bước và tập | Kết quả | Kết luận trong phạm vi đo |
|---|---|---|
| 2, PDF hai cột tự soạn | **7/7** dòng khớp và đúng thứ tự | Đạt trên DEV 1 trang; không suy rộng bố cục bất kỳ |
| 2, 01 PDF chữ (3 trang) | 47/54/50 dòng bản có tọa độ | Không đo CER toàn trang vì chưa có nhãn đầy đủ |
| 2, 02 PDF scan (3 trang) | 0/0/0 dòng lớp chữ | Không sinh văn bản giả từ trang ảnh |
| 3, TCVN3 | 0/3 → **3/3**, CER **18/55 → 0/55** | Đạt DEV chuyển mã; Wilson sau 43,85%–100% |
| 3, VNI | 0/3 → **3/3**, CER **26/49 → 0/49** | Đạt DEV chuyển mã; Wilson sau 43,85%–100% |
| 3, kiểm chính tả bảng mã | **134/134** kiểm thử mỗi bảng; ToUnicode và ASCII giữ nguyên 1/1 mỗi nhóm. 6 trang không tin cậy đều chờ OCR | Không đoán mã từ chữ lạ |
| 4, định tuyến mixed | Nguồn **4/4** (51,0109%–100%); chữ **10/11** (62,2642%–98,3768%), CER **1/419** | Một lỗi dấu Việt. Lượt OCR thô khớp từng byte với lệnh cũ trên cùng hai ảnh; không dùng luật gợi ý |
| 4, hình học mixed | Thứ tự **11/11** vùng chữ, ứng viên công thức precision **2/2**, recall **2/2** (34,238%–100% cho từng chỉ số) tại IoU ≥ 0,5 | Đo phát hiện vùng, **không** đo đọc LaTeX |
| 4, native/formula-only không sidecar | 2 trang, 2 crop, **0** lượt OCR | Không gọi Node để đọc lớp chữ và chỉ cắt công thức |
| 5, tensor 36 công thức cũ | Sai số tuyệt đối max **0,022563681**; **7/5.308.416** vượt 10⁻⁵ | Đã đối chiếu Windows; không khớp từng float |
| 5, decode FP32 cùng token | LaTeX khớp PaddleX **36/36** | Đạt test codec; không phải chính xác model |
| 5, decode INT8 cùng token | LaTeX khớp PaddleX **36/36** | Đạt test codec; không phải chính xác model |
| 5, suy luận Windows FP32 và INT8, 36 vùng cũ mỗi cấu hình | Cả hai: clear 6/18 token, 8/18 chuẩn hóa; scan 12/18 token, 14/18 chuẩn hóa | 36/36 đầu ra giống nhau giữa hai cấu hình, không phải 36/36 đúng; chọn INT8 nhẹ hơn |

Các đối chứng và cấu hình bị loại cũng được giữ: [bước 2](r4-text-dev/README.md) đo `lopdf` có tọa độ, `lopdf::extract_text` và PDFium Windows (crate Rust độc lập không có trong cache ngoại tuyến nên chưa đo, không tính đối chứng `lopdf` là crate khác); [bước 3](r4-legacy-dev/README.md) giữ dự đoán trước/sau đổi mã; [bước 4](r4-route-dev/README.md) ghi crop pad 4 pt bị cắt và lựa chọn 8 pt, cả sáu lượt dev; [codec](r4-formula-dev/CODEC.md) ghi thử làm tròn trung bình bị loại. Dự đoán gốc và timing theo các liên kết, không sửa tay.

Windows 11 build 26100 x64, Ryzen 7 8845HS, RAM **15.927.148.544 B**, Rust 1.100.1 (GNU). Mixed routing **1.173,26 ms** cả 4 trang, cha đỉnh tuyệt đối **146,45 MiB**, Node đỉnh lấy mẫu 25 ms **135,98 MiB**, không cộng hai số thành một đỉnh. Lượt scan lịch sử 3 trang **4.933,77 ms** cả tài liệu, cha **222,55 MiB**, Node **189,46 MiB**. [Timing thô](evidence/r4-route-dev) có chi phí raster và nạp model theo lượt, không chia đều ra thời gian thực mỗi trang.

## Trạng thái công thức Windows và cách tiếp tục

Gói Microsoft, model FP32, INT8 đã lượng tử hóa thật, vocab và thông báo bên thứ ba đã kiểm nguyên byte, giữ ngoài Git. Xem [FORMULA-PACK](../../experiments/formula-review/FORMULA-PACK.md). Thử EXE cuối SHA-256 `8b0a95b2735e290c4e1dcb68a027c305bba6bbd33bfb543da413ebc92ff396fe`: DLL giả cùng kích thước bị từ chối theo SHA; selector S bị từ chối; phép thử RAM thật trước khi gọi báo **760.279.040 B** và không tạo đầu ra. Cửa sổ chờ khởi động DEV kết thúc ở **2.049.830.912 B** cho FP32 và **689.856.512 B** cho INT8, thấp hơn **2.147.483.648 B**. Không khởi động inference ở cả hai lượt; số RAM trống không phải peak inference. Tiến trình con kiểm ngưỡng lần nữa trước khi nạp. Ngân sách đỉnh và thời gian được đo rồi dừng khi vượt; không quảng cáo đây là ngắt cứng giữa một toán tử ONNX.

Sau khi giải phóng RAM, hai lượt Windows đã chạy trọn DEV:

| Biến thể | Xác minh / nạp model (ms) | Trung vị / P95 / max mỗi vùng sau nạp (ms) | RAM đỉnh tuyệt đối của con |
|---|---:|---:|---:|
| FP32 | 574,34 / 1.860,01 | 841,10 / 1.519,03 / 1.592,79 | 1.312,70 MiB |
| INT8 | 357,29 / 1.846,82 | 762,58 / 1.028,63 / 1.073,48 | 986,93 MiB |

[Dự đoán, token, timing và điểm DEV](evidence/r4-formula-dev-windows). Hai cấu hình đạt cả hai trần; FP32 bị loại khỏi lượt holdout vì INT8 có đầu ra DEV giống hệt, đỉnh thấp hơn và nhanh hơn. DEV warm đo từ PNG đến LaTeX cho từng vùng; không ghi wall time toàn lệnh ở hai lượt này. Lỗi có thể đổi ký hiệu, ví dụ I thành 1; không tự chấp nhận.

## Holdout Windows: một lượt, cấu hình đã khóa

Cấu hình INT8 đã khóa trong commit `23824151a3b5fa8de14dc611eea4dbde21d418c0`, [manifest môi trường](r4-final-config.json), SHA-256 `bf6cbddcf77635321d29cf205ea227013595cb95317fdbbf407c77bc695d6070`. Kiểm nhãn và đủ SHA-256 của cả 5 PDF trước khi bắt đầu. Mỗi PDF đọc đúng một lần; không chạy lại theo điểm. Giai đoạn INT8 ban đầu chưa từng nạp model vì chỉ có 1.955.577.856 B khả dụng. Sau khi có đủ RAM, chạy đúng một lượt INT8 trên 15 ảnh crop nguyên byte đã có, không chạy lại PDF. Không sửa đầu ra, ngưỡng, quy tắc hay tham số. Chấm lại từ JSON bằng `python -B benchmarks/ocr/rescore_holdout_r4.py THU_MUC_MOI`.

| Nhóm (8 trang mỗi nhóm) | Chữ nguyên vùng; Wilson 95% | CER | Đúng nguồn; Wilson 95% | Đúng vị trí chữ |
|---|---|---:|---|---:|
| Unicode Word | 32/32; 89,2821–100% | 0/1415 | 8/8; 67,5592–100% | 32/32 |
| TCVN3 | 32/32; 89,2821–100% | 0/1195 | 8/8; 67,5592–100% | 32/32 |
| VNI | 32/32; 89,2821–100% | 0/1166 | 8/8; 67,5592–100% | 32/32 |
| Bố cục hai cột | 8/56 (14,2857%); 7,4208–25,7359% | 5548/3562 (155,7552%) | 0/8; 0–32,4408% | 21/56 |
| Scan mô phỏng | 33/56 (58,9286%); 45,8776–70,8332% | 25/2256 (1,1082%) | 8/8; 67,5592–100% | 56/56 |

Chữ Unicode, TCVN3, VNI đạt 90% theo điểm quan sát, không xác lập cận dưới 90%. Bố cục chưa đạt: cả 8 trang định tuyến sang OCR với lý do lớp chữ/ToUnicode không dùng được, 47 đầu ra chữ ngoài nhãn; CER có thể vượt 100% khi nhiều ký tự chèn. Nhóm lỗi chữ bố cục: 47 khác, 41 khoảng trắng, 12 dấu Việt (có thể trùng trên một ca). Scan chưa đạt 90% khớp nguyên vùng; 22 lỗi nhóm dấu Việt và 1 lỗi khác.

Công thức Unicode: precision **5/15 (33,3333%; Wilson 15,1763–58,2865%)**, recall **5/8 (62,5%; 30,5742–86,3156%)** tại IoU ≥ 0,5. Khớp token **1/8** và chuẩn hóa an toàn **4/8**, chưa đạt 90%. Trong 5 công thức được ghép, xác nhận **1 lỗi đổi nghĩa**: chỉ số dưới `đ` bị nhận là `d` (trang 6); ba công thức không ghép được là lỗi phát hiện, không tính vào mẫu số nhận dạng có đầu ra khi rà nghĩa. Phần thừa sau ghép không được tính đúng. Chi tiết từng nhãn và nhóm lỗi xem [điểm Unicode](evidence/r4-holdout/final/unicode-score.json) và [rà nghĩa](evidence/r4-holdout/meaning-review.json).

| Windows, từ lệnh đến đầu ra | Wall time | RAM đỉnh EXE cha, tuyệt đối |
|---|---:|---:|
| Unicode 8 trang, gồm cắt ảnh | 2.266,37 ms | 233,82 MiB |
| TCVN3 8 trang | 37,49 ms | 13,91 MiB |
| VNI 8 trang | 36,01 ms | 13,73 MiB |
| Bố cục 8 trang | 10.588,53 ms | 345,04 MiB |
| Scan 8 trang | 8.210,47 ms | 284,16 MiB |

Tại bước định tuyến, Node riêng đỉnh **196,43 MiB** (bố cục) và **210,43 MiB** (scan), **lấy mẫu 25 ms**, không cộng chung với đỉnh cha. Nạp OCR Node lần lượt 195,55 ms và 217,10 ms. Tệp timing ghi riêng từng trang raster và vùng OCR; chưa đo wall time đầu-cuối cho từng trang trong tài liệu nhiều trang. Không lấy thời gian tổng chia đều rồi gọi là số đo từng trang.

INT8 trên 15 crop: **8.227,36 ms** đầu-cuối từ PNG đến LaTeX, xác minh gói 282,63 ms, nạp 1.095,40 ms, trung vị/P95 sau nạp **447,96/501,00 ms** (max cũng 501,00 ms), RAM đỉnh tuyệt đối của tiến trình con **986,84 MiB**; đạt cả hai trần. Cộng hai thời lượng thực thi tách biệt của Unicode và INT8: **10.493,73 ms**, không gồm thời gian chờ RAM hay thời gian chấm. Không gọi đây là một lượt wall-clock liền mạch.


## Kiểm thử và vòng sau

Windows: app chính cargo test offline release **1/1**; OCR Lab có feature `formula-ort` **23/23**; Python chấm **11/11** kiểm thử vòng 4 và 72 đầu vào tổng hợp vòng 3; Chrome offline smoke và soát PDF dev qua, 0 HTTP/JS errors. Không thêm mã vào `src/` của app chính. Chạy lại trên Windows: 1/1 app, 23/23 Lab feature, 72 đầu vào tự kiểm vòng 3, 11/11 bộ chấm vòng 4; smoke Chrome 159.0.8154.59, 0 HTTP(S), 0 lỗi JS. CI Windows lượt 2 đã xanh; lượt 1 không khởi chạy vì hạn mức.

**Hướng vòng 5 sau khi đã hoàn tất lần đo R4:** dựng bộ dev riêng tái hiện các font/CMap làm rơi toàn trang sang OCR; tách cột trước khi OCR fallback, thêm detector cho phân số và kiểm các ký hiệu chỉ số. Không chỉnh theo nhãn holdout đã mở. Giữ nguyên cổng soát PNG; chỉ tính cải thiện thay vì gộp bộ dễ với bộ khó.
