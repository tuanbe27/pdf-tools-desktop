# Gọn PDF · OCR vòng 4 (đang kiểm)

**Chưa bàn giao hoàn chỉnh.** Các bước 0–4 đã xong trên DEV. Bước 5 đã cài đặt luồng +M thử nghiệm, kiểm byte gói, kiểm cổng RAM và đối chiếu codec. Chưa nạp ONNX Runtime với model hay đo suy luận FP32/INT8 trên Windows vì máy không có đủ 2 GiB RAM vật lý trống tại lúc đo. **Chưa chạy holdout R4, chưa chốt cấu hình cuối.** Không coi thiếu kết quả là đạt hay không có lỗi đổi nghĩa. Không đổi mặc định OCR Lab hay app Gọn PDF 0.1.

## Holdout đã khóa, chưa chạy

Bước 1 khóa ở `0b51b6526062dc49f45612bc4a15fcee39ecbe8c`, manifest SHA-256 `4db33d26ab2d42ddd092c8df489efaf77f0fbb8915815a8bf3e2b06183c64edd`. Kiểm đúng hash cả năm PDF, 40 trang: Unicode Word/OMML, TCVN3, VNI, bố cục hai cột và scan mô phỏng, mỗi nhóm 8 trang. Hai PDF có font Windows lưu ngoài Git. PDF mã cũ dùng glyph Type 3 tự tạo và byte chuẩn; không đại diện cho mọi PDF phông thương mại. Lỗi byte VNI ở lần dựng trước đã sửa bằng đối chiếu độc lập, không đổi nhãn, khóa trước khi ghi mã trích PDF và không chạy engine lên holdout.

| Nhóm holdout R4 | Trang | Kết quả nhận dạng, Wilson 95% và thời gian |
|---|---:|---|
| Unicode | 8 | Chưa chạy |
| TCVN3 | 8 | Chưa chạy |
| VNI | 8 | Chưa chạy |
| Bố cục | 8 | Chưa chạy |
| Scan mô phỏng | 8 | Chưa chạy |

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
| 5, suy luận Windows FP32/INT8 | Cả hai **chưa chạy** | Chưa có p50/P95 đầu-cuối, peak child, sai số LaTeX mô hình hay số lỗi đổi nghĩa |

Các đối chứng và cấu hình bị loại cũng được giữ: [bước 2](r4-text-dev/README.md) đo `lopdf` có tọa độ, `lopdf::extract_text` và PDFium Windows (crate Rust độc lập không có trong cache ngoại tuyến nên chưa đo, không tính đối chứng `lopdf` là crate khác); [bước 3](r4-legacy-dev/README.md) giữ dự đoán trước/sau đổi mã; [bước 4](r4-route-dev/README.md) ghi crop pad 4 pt bị cắt và lựa chọn 8 pt, cả sáu lượt dev; [codec](r4-formula-dev/CODEC.md) ghi thử làm tròn trung bình bị loại. Dự đoán gốc và timing theo các liên kết, không sửa tay.

Windows 11 build 26100 x64, Ryzen 7 8845HS, RAM **15.927.148.544 B**, Rust 1.100.1 (GNU). Mixed routing **1.173,26 ms** cả 4 trang, cha đỉnh tuyệt đối **146,45 MiB**, Node đỉnh lấy mẫu 25 ms **135,98 MiB**, không cộng hai số thành một đỉnh. Lượt scan lịch sử 3 trang **4.933,77 ms** cả tài liệu, cha **222,55 MiB**, Node **189,46 MiB**. [Timing thô](evidence/r4-route-dev) có chi phí raster và nạp model theo lượt, không chia đều ra thời gian thực mỗi trang.

## Trạng thái công thức Windows và cách tiếp tục

Gói Microsoft, model FP32, INT8 đã lượng tử hóa thật, vocab và thông báo bên thứ ba đã kiểm nguyên byte, giữ ngoài Git. Xem [FORMULA-PACK](../../experiments/formula-review/FORMULA-PACK.md). Thử EXE cuối SHA-256 `8b0a95b2735e290c4e1dcb68a027c305bba6bbd33bfb543da413ebc92ff396fe`: DLL giả cùng kích thước bị từ chối theo SHA; selector S bị từ chối; phép thử RAM thật trước khi gọi báo **760.279.040 B** và không tạo đầu ra. Cửa sổ chờ khởi động DEV kết thúc ở **2.049.830.912 B** cho FP32 và **689.856.512 B** cho INT8, thấp hơn **2.147.483.648 B**. Không khởi động inference ở cả hai lượt; số RAM trống không phải peak inference. Tiến trình con kiểm ngưỡng lần nữa trước khi nạp. Ngân sách đỉnh và thời gian được đo rồi dừng khi vượt; không quảng cáo đây là ngắt cứng giữa một toán tử ONNX.

Khi máy đủ RAM: đo riêng 36 PNG dev bằng CLI `formula-plusm fp32|int8 DEV_CROPS NEW_JSON`, lưu token/dự đoán và timing thô. Chỉ chọn cấu hình qua cửa tài nguyên và không thay mô hình theo holdout. Sau khi khóa hash EXE/model/runtime/tham số, chạy **một lần** holdout R4. Tách kiểm nghĩa công thức khỏi token, giữ các mẫu chưa có đầu ra và không gộp các nhóm.

## Kiểm thử và vòng sau

Windows: app chính cargo test offline release **1/1**; OCR Lab có feature `formula-ort` **23/23**; Python chấm **11/11** kiểm thử vòng 4 và 72 đầu vào tổng hợp vòng 3; Chrome offline smoke và soát PDF dev qua, 0 HTTP/JS errors. Không thêm mã vào `src/` của app chính. Chưa coi workflow GitHub là xanh trước khi có kết quả run.

**Hướng vòng 5 sau khi đã hoàn tất lần đo R4:** dùng bộ dev riêng để thử chia nhóm sai hình học và công thức bị đổi nghĩa; bổ sung bảng/hình vector và layout không chuẩn trước khi mở rộng tự động. Giữ nguyên cổng soát PNG; chỉ tính cải thiện thay vì gộp bộ dễ với bộ khó.
