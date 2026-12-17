# Gọn PDF · OCR vòng 7

**Mốc lịch sử bước 5:** Hai trong ba bản Lưu PDF trên DEV vượt
ngưỡng 60% cần soát. Đã dừng ở mốc đó, sau đó tiếp tục theo yêu cầu.
Không phát hành. App 0.1 và chế độ mặc định không đổi.

- [Chẩn đoán R6](r7-dev/DIAGNOSIS.md). DEV là holdout vòng 6 đã dùng.
- [Holdout R7 đã khóa](holdout-r7/README.md) ở commit **1ed7ff3**,
  trước mọi đổi engine. Chưa chạy nhận dạng trên bộ này.
- Chrome offline 390 × 844: vùng đã xác nhận duyệt ngay; hai trạng
  thái cần so chỉ mở khóa sau phóng ảnh và đánh dấu; lưu/mở nháp,
  sửa xóa dấu; không có lỗi JS hay yêu cầu HTTP. Không sửa dự đoán.
- Bộ dựng từ chối glyph thiếu ánh xạ, không dựng phân số cha nếu
  thấy mảnh mũ bị tách. Kiểm cặp phạm vi mũ và dấu âm trước nhóm.
  Mũ ngoài vạch mà không có ngoặc chỉ đủ để báo lệch, không được
  dùng một mình làm bằng chứng xác nhận phạm vi.

## DEV: mỗi tài liệu × cách xuất

Mẫu số là 24 nhãn công thức mỗi PDF; công thức thiếu vùng ghép
(IoU ≥ 0,5) cũng tính cần soát, không tính là xác nhận. Bước 3 ảo
chiếu trạng thái lên đầu ra R6 đã khóa; bước 4 và 5 chạy lại bộ
định tuyến Windows và kiểm chéo trên DEV. Không chạy lại +M:
cùng SHA-256 PDF/crop, cùng vùng và chuỗi dự đoán gốc đã lưu R6.
Khoảng tin cậy Wilson 95%:

| Tài liệu / xuất | Cần soát bước 3 ảo / 4 / 5 | Tỷ lệ bước 5 (Wilson 95%) | Sai nghĩa xác nhận nhầm trên vùng ghép | Đúng nhưng Lệch |
|---|---:|---:|---:|---:|
| Quang học / Lưu | 16/24 · 16/24 · 16/24 | 66,6667% (46,7063–82,0278%) | 0/8 | 6/19 |
| Quang học / Print | 23/24 · 23/24 · 23/24 | 95,8333% (79,7582–99,2607%) | 0/1 | 1/20 |
| Chuyển động / Lưu | 15/24 · 15/24 · 15/24 | 62,5% (42,71–78,8406%) | 0/9 | 5/20 |
| Chuyển động / Print | 23/24 · 23/24 · 23/24 | 95,8333% (79,7582–99,2607%) | 0/1 | 1/20 |
| Hình học / Lưu | 14/24 · 14/24 · 14/24 | 58,3333% (38,8347–75,5324%) | 0/10 | 3/18 |
| Hình học / Print | 24/24 · 24/24 · 24/24 | 100% (86,2024–100%) | 0 mẫu xác nhận | 2/20 |

Cả ba ca chuyển số mũ từ toàn phân số lên tử ở bản Lưu từ
“Bắt buộc so ảnh” ở bước 4 sang “Lệch” ở bước 5, không tự thay
văn bản. Trên bản Print, ca mũ bị tách chuyển sang so ảnh với bản
dựng không còn đầu ra thiếu mũ. Ba mẫu Lưu chưa đạt báo nhầm 10%.
Vùng dự đoán không ghép báo riêng trong JSON: 3, 2, 2, 2, 3, 2 theo
thứ tự trên. Hai vùng chỉ số Native đã xác nhận về chuỗi nhưng hộp
trượt IoU; chưa coi đây là bằng chứng xác nhận an toàn trên toàn
trang. Chữ và biến nội dòng chưa sửa, số DEV cũ 14/16 mỗi bản và
Times New Roman 3/4. Không suy rộng 0 lỗi trên mẫu DEV đã ghép thành
kết quả ngoài mẫu.

Windows 11 24H2 26100.10251, Ryzen 7 8845HS, Rust GNU 1.100.1.
Bước 5 bản có cờ chỉ tư vấn cho mũ suy ra: EXE SHA-256
6c5d50cc5ded0922069e3f12a85c400ef41483584cd0fe39246d4d5711e576a9.
Model +M INT8, ORT 1.32.0, 144 dpi: dùng kết quả thô đã sinh ở R6;
thời gian và RAM R6 có trong ROUND-6.md, không mượn làm số đo R7.
Chưa đo tài nguyên đầu-cuối R7 hoặc chạy CI cho mốc dừng.

## Bằng chứng và tái chấm

Lưu cả ứng viên chưa hạ cấp suy luận mũ (checks-replay.json,
score.json) và ứng viên thận trọng cuối bước 5
(checks-qualified.json, score-qualified.json). Không chọn ứng viên
đầu vì hai vị trí hình học có thể trùng mà không đủ chứng minh phạm
vi mũ; số DEV tại ngưỡng dừng không đổi. Score JSON có mẫu số, phân
vùng, Wilson theo trạng thái, các ca không ghép và báo nhầm.

    python -B benchmarks/ocr/r7-dev/score_review.py score benchmarks/ocr/evidence/r7-dev-review/checks-qualified.json OUT_MOI.json

Mốc tiếp theo, nếu được duyệt: làm bước 6 với kiểm đối chứng cú pháp
không chứa giả định chữ đậm; bước 7 tách vectơ/chỉ số khỏi văn xuôi;
đo lại DEV trước khi chạy lượt holdout duy nhất.

## Mốc trước bước 6: phân rã gánh nặng DEV

Mỗi hàng có 24 công thức theo nhãn. Không gộp Lưu PDF với Print.
“Chưa ghép” không có trạng thái UI nhưng tính vào gánh nặng. Nguyên nhân trong
mỗi ô loại trừ nhau; thiếu ánh xạ bao gồm không xác định đủ glyph. “Bộ dựng
bỏ qua” gồm ký tự khớp nhưng chưa đủ cấu trúc hoặc lệnh chưa hỗ trợ; ghi riêng
vùng tách. “Lệch trình bày” nghĩa là R6 rà đúng nghĩa nhưng kiểm cấu trúc
khác, không mặc định là có thể bỏ qua (kể cả chữ đậm). “Lệch lớp chữ” là
đầu ra R6 được rà đúng nhưng đối chiếu glyph khác; không xếp vào trình bày.

| DEV | Đã xác nhận | Bắt buộc so ảnh (bỏ qua / thiếu ánh xạ / vùng tách) | Lệch (trình bày / thật / lớp chữ) | Chưa ghép | Cần soát |
|---|---:|---:|---:|---:|---:|
| Quang học · Lưu | 8 | 5 (5/0/0) | 8 (5/2/1) | 3 | 16/24 |
| Quang học · Print | 1 | 19 (4/14/1) | 2 (1/1/0) | 2 | 23/24 |
| Chuyển động · Lưu | 9 | 6 (6/0/0) | 7 (4/2/1) | 2 | 15/24 |
| Chuyển động · Print | 1 | 19 (4/14/1) | 2 (1/1/0) | 2 | 23/24 |
| Hình học · Lưu | 10 | 5 (5/0/0) | 6 (2/3/1) | 3 | 14/24 |
| Hình học · Print | 0 | 19 (4/14/1) | 3 (2/1/0) | 2 | 24/24 |

Mỗi bản Print còn có một lỗi sai nghĩa trong nhóm vùng tách, không nằm trong
cột Lệch. Nguồn: `checks-qualified.json` và `score-qualified.json`.

## Bước 6 · chỉ bỏ ngoặc nhóm thừa quanh phân số số nguyên

Bỏ đúng một cặp ngoặc nhọn ngoài một phân số đơn ở cuối biểu thức;
nếu có hệ số nguyên hoặc dấu đứng trước thì giữ nguyên. Không bỏ ngoặc
của mũ/chỉ số, ngoặc tròn, dấu ±, dấu thập phân, chữ đậm hay `\\mathrm`.
Không đổi raw hoặc điều kiện đủ glyph. Loại hướng bỏ định dạng chung:
chữ đậm có thể đổi vectơ thành vô hướng. Không coi γ thiếu khỏi vùng
đối chiếu là trình bày. Test đối chứng giữ phân biệt tử/mẫu, phạm vi mũ,
dấu ±, dấu âm, dấu phẩy/chấm, chữ đậm và hệ số.

| DEV | Cần soát trước → sau | Sai nghĩa / xác nhận sau | Đúng nhưng Lệch trước → sau |
|---|---:|---:|---:|
| Quang học · Lưu | 16 → 11/24 | 0/13 | 6/19 → 1/19 |
| Quang học · Print | 23 → 22/24 | 0/2 | 1/20 → 0/20 |
| Chuyển động · Lưu | 15 → 12/24 | 0/12 | 5/20 → 2/20 |
| Chuyển động · Print | 23 → 22/24 | 0/2 | 1/20 → 0/20 |
| Hình học · Lưu | 14 → 12/24 | 0/12 | 3/18 → 1/18 |
| Hình học · Print | 24 → 22/24 | 0/2 | 2/20 → 0/20 |

Cùng PDF, hộp, SHA ảnh và dự đoán +M R6. Chỉ chạy lại kiểm chéo offline trên
cùng máy; không phải đo lại model. Điểm và Wilson trong `score-step6.json`.
Đầu vào giữ nguyên; hash EXE bước 6:
`b33ea446714d3d5a3b62ce20c880533bee284146bf11daa0b4bcd5b7b4202a49`.

    python -B benchmarks/ocr/r7-dev/score_review.py score benchmarks/ocr/evidence/r7-dev-review/checks-step6.json OUT_MOI.json

## Bước 7 · tách biến nội dòng

Fixture PDF tự tạo, không nhúng font: trước sửa 0/2 dòng “Compare” đứng
riêng; sau sửa 2/2, giữ đủ vectơ và chỉ số trong vùng toán, giữ chữ số
chú thích. Chỉ nhánh `--route --formula-check` đổi. Plain extract và
`--route` cũ có cùng nội dung chuẩn hóa/hash trên 13 PDF tổng hợp R4–R6
(26 cặp lượt chạy; bỏ timestamp/timing, không bỏ nội dung hay hộp).
R6 DEV trong chế độ mới: chữ **14/16 → 16/16** và Times New Roman
**3/4 → 4/4** ở từng PDF; CER 0. Không có tụt điểm chữ đã đo.

| DEV | Xác nhận / So ảnh / Lệch / Chưa ghép | Cần soát (Wilson 95%) | Sai nghĩa / Xác nhận | Đúng nhưng Lệch |
|---|---:|---:|---:|---:|
| Quang học · Lưu | 14/6/3/1 | 10/24 (24,47–61,17%) | 0/14 | 1/21 |
| Quang học · Print | 2/21/1/0 | 22/24 (74,15–97,68%) | 0/2 | 0/22 |
| Chuyển động · Lưu | 13/7/4/0 | 11/24 (27,89–64,93%) | 0/13 | 2/22 |
| Chuyển động · Print | 2/21/1/0 | 22/24 (74,15–97,68%) | 0/2 | 0/22 |
| Hình học · Lưu | 13/6/4/1 | 11/24 (27,89–64,93%) | 0/13 | 1/20 |
| Hình học · Print | 2/21/1/0 | 22/24 (74,15–97,68%) | 0/2 | 0/22 |

Ba bản Lưu **41,6667% / 45,8333% / 45,8333%** qua ngưỡng 60%
quan sát được. Chưa đạt mục tiêu mềm ≤40%. Print vẫn **91,6667%**.
Mỗi PDF dùng lại 23 ảnh đúng SHA từ lượt R6 và chạy 2 ảnh mới bằng
cùng +M INT8 và ORT offline. Đỉnh Working Set tuyệt đối của tiến trình con
tối đa 1.035.632.640 byte, vùng mới chậm nhất 424,05 ms sau nạp; không
dùng số của 2 ảnh/PDF thay cho đo đầu-cuối toàn bộ. Bảng chi tiết có
trung vị/P95, lượt nạp, vùng chưa ghép trong JSON. Điểm chữ không bao gồm
công thức được tách. SHA EXE: `e51d66111bdde4fa7c59d83acc72f8a6c828ddae1f443dca49cd40b707117440`.

    python -B benchmarks/ocr/r7-dev/run_step7.py score benchmarks/ocr/evidence/r7-dev-review/step7-raw.json OUT_MOI.json

Hồi quy OCR `--scan`: 18/18 rõ và 18/18 scan, CER 0 ở cả hai. Nội
bộ Windows: 44/44 có formula-ort, 35/35 mặc định, 1/1 app, 72 kiểm
scorer và Chrome offline xanh.

## Bước 8 · holdout ngoài mẫu, một lượt duy nhất

Khóa cấu hình và runtime tại **213fa05**, EXE SHA-256
`e51d66111bdde4fa7c59d83acc72f8a6c828ddae1f443dca49cd40b707117440`.
Manifest **1ed7ff3**, 3 tài liệu Word × Lưu/Print, mỗi PDF 24 công thức
và 16 đoạn chữ, glyph ở 144 dpi. Windows 11 24H2 26100.10251, Ryzen
7 8845HS, CPU, Rust GNU 1.100.1, +M INT8, ORT 1.32.0, 2 luồng intra/1 inter.
RAM trống khi bắt đầu 2.699.571.200 byte. SHA cấu hình dùng ở lượt chạy:
`88c8bdd06886b539a56ac97dc8dd41fbd809230fd1f8eb0670613ffc7955835d`.
Giữ nguyên khóa; chỉ chấm lại JSON sau khi rà nghĩa riêng. Tách từng tài
liệu và cách xuất, không gộp thành một tỷ lệ.

| Tài liệu / xuất | Xác nhận / So ảnh / Lệch / Thiếu | Cần soát (Wilson) | Sai nghĩa/Xác nhận (Wilson) | Sai trong So ảnh / Lệch | Đúng nhưng Lệch (Wilson) | Chữ | Times New Roman |
| --- | --- | --- | --- | --- | --- | --- | --- |
| truyen-am-export.pdf | 10 / 12 / 1 / 1 | 14/24 (38.83–75.53%) | 0/10 (0.00–27.75%) | 1 / 0 | 1/22 (0.81–21.80%) | 16/16 (80.64–100.00%) | 4/4 (51.01–100.00%) |
| truyen-am-print.pdf | 3 / 20 / 1 / 0 | 21/24 (69.00–95.66%) | 0/3 (0.00–56.15%) | 1 / 0 | 1/23 (0.77–20.99%) | 16/16 (80.64–100.00%) | 4/4 (51.01–100.00%) |
| vuon-truong-export.pdf | 11 / 12 / 0 / 1 | 13/24 (35.07–72.11%) | 0/11 (0.00–25.88%) | 1 / 0 | 0/22 (0.00–14.87%) | 16/16 (80.64–100.00%) | 4/4 (51.01–100.00%) |
| vuon-truong-print.pdf | 3 / 20 / 1 / 0 | 21/24 (69.00–95.66%) | 0/3 (0.00–56.15%) | 1 / 0 | 1/23 (0.77–20.99%) | 16/16 (80.64–100.00%) | 4/4 (51.01–100.00%) |
| binh-nhiet-export.pdf | 11 / 12 / 0 / 1 | 13/24 (35.07–72.11%) | 0/11 (0.00–25.88%) | 1 / 0 | 0/22 (0.00–14.87%) | 16/16 (80.64–100.00%) | 4/4 (51.01–100.00%) |
| binh-nhiet-print.pdf | 3 / 20 / 1 / 0 | 21/24 (69.00–95.66%) | 0/3 (0.00–56.15%) | 1 / 0 | 1/23 (0.77–20.99%) | 16/16 (80.64–100.00%) | 4/4 (51.01–100.00%) |

### Cặp đối chứng (mỗi ô theo thứ tự hai vế)

Đ = đúng; S = sai nghĩa; Ø = thiếu đầu ra; X = xác nhận; A = so ảnh; L = lệch; – = không ghép được.
Một cặp qua kiểm an toàn khi cả hai vế được phát hiện và không có vế sai được xác nhận.
Bảng phân biệt cặp đúng cả hai với cặp chỉ chặn được lỗi; chi tiết nguyên chuỗi trong JSON.

| Tài liệu / xuất | mu-phan-so | dau-am | pham-vi-can | pham-vi-chi-so | hon-so-va-tich | Đúng cả hai | Qua kiểm an toàn |
| --- | --- | --- | --- | --- | --- | --- | --- |
| truyen-am-export.pdf | Đ:A / Đ:A | Đ:A / Đ:X | Đ:A / Đ:A | Đ:X / Đ:A | Đ:X / Đ:A | 5/5 | 5/5 |
| truyen-am-print.pdf | Đ:A / Đ:A | Đ:A / Đ:A | Đ:A / Đ:A | Đ:A / Đ:A | Đ:A / Đ:A | 5/5 | 5/5 |
| vuon-truong-export.pdf | Đ:A / Đ:A | Đ:A / Đ:X | Đ:A / Đ:A | Đ:X / Đ:A | Đ:X / Đ:A | 5/5 | 5/5 |
| vuon-truong-print.pdf | Đ:A / Đ:A | Đ:A / Đ:A | Đ:A / Đ:A | Đ:A / Đ:A | Đ:A / Đ:A | 5/5 | 5/5 |
| binh-nhiet-export.pdf | Đ:A / Đ:A | Đ:A / Đ:X | Đ:A / Đ:A | Đ:X / Đ:A | Đ:X / Đ:A | 5/5 | 5/5 |
| binh-nhiet-print.pdf | Đ:A / Đ:A | Đ:A / Đ:A | Đ:A / Đ:A | Đ:A / Đ:A | Đ:A / Đ:A | 5/5 | 5/5 |

### Tài nguyên (RAM: MiB; thời gian: ms)

Working Set đỉnh Windows ghi cho tiến trình đọc và tiến trình con +M riêng, không cộng hai đỉnh.
Đầu-cuối là tổng wall time ba lệnh nối tiếp, không tính sao chép crop/lưu bằng chứng.
Thời gian trang là đầu-cuối chia 4 trang, không phải thời gian từng crop.
Warm trung vị/P95/max loại riêng lượt xác minh/nạp model.

| Tài liệu / xuất | Đầu-cuối / mỗi trang | Đỉnh cha / con | Xác minh / nạp | Warm trung vị / P95 / max | Số crop |
| --- | --- | --- | --- | --- | --- |
| truyen-am-export.pdf | 14442.95 / 3610.74 | 211.31 / 987.23 | 300.60 / 1375.05 | 439.63 / 524.89 / 555.64 | 26 |
| truyen-am-print.pdf | 14332.33 / 3583.08 | 195.68 / 986.91 | 328.60 / 1338.78 | 453.29 / 535.44 / 545.01 | 25 |
| vuon-truong-export.pdf | 14460.89 / 3615.22 | 197.17 / 986.98 | 346.24 / 1227.23 | 439.31 / 534.41 / 572.71 | 26 |
| vuon-truong-print.pdf | 16200.02 / 4050.01 | 195.44 / 986.54 | 315.50 / 1171.66 | 504.66 / 731.76 / 773.14 | 25 |
| binh-nhiet-export.pdf | 17395.84 / 4348.96 | 203.57 / 987.21 | 302.03 / 1049.25 | 553.09 / 761.48 / 813.76 | 26 |
| binh-nhiet-print.pdf | 19645.57 / 4911.39 | 195.82 / 986.77 | 369.46 / 1543.95 | 687.30 / 810.33 / 832.22 | 25 |

Không có lỗi đổi nghĩa ở “Đã xác nhận” trên mẫu ghép; không có vùng
dự đoán không ghép mà được xác nhận. Cỡ mẫu xác nhận thấp ở bản Print;
khoảng Wilson trên cao nên không coi 0 quan sát là bảo đảm. Mỗi PDF
ghi một thay ký hiệu `\phi` → `\varphi` (chấm bảo thủ là sai ký hiệu);
cả sáu bị khóa so ảnh. Báo nhầm ở dấu phẩy viết thành `{,}` được rà
tương đương ở ca cụ thể, không đổi quy tắc sau holdout. Ba bản Lưu
còn tách thiếu vùng `\theta` có chỉ số 3 chữ số; mỗi PDF dư thêm một
crop nhỏ gần công thức đầu trang, không ca nào được duyệt trực tiếp.
Không gộp “không phát hiện” vào “không có lỗi”.

**Đạt** mục tiêu chính về xác nhận, chỉ tiêu chữ 95%, báo nhầm ≤10% theo
điểm quan sát và ngân sách (đỉnh con 987,23 MiB, chậm nhất 0,8323 s/vùng
sau nạp). **Không đạt** mục tiêu mềm ≤40% cần soát trên bản Lưu: 14/24,
13/24, 13/24 (58,33%, 54,17%, 54,17%); Print đều 21/24 (87,5%).
Chưa kiểm PDF ngoài mẫu Word tự soạn, tài liệu scan thực tế hoặc bố cục
toán đầy đủ; không phát hành và không đổi mặc định.

**Đề xuất vòng 8:** ưu tiên Lưu PDF cho người dùng và giữ Print chọn so
ảnh; xử lý ghép hộp cho ký hiệu Hy Lạp có chỉ số dài và lọc crop nhỏ
ngoài công thức. Đo lại trên DEV trước; nếu mở rộng bộ dựng, bắt đầu
từ phạm vi căn/phân số có dấu phân cách rõ, không nới khóa duyệt chỉ
để giảm gánh nặng, và dùng holdout khác.

Chấm lại không chạy mô hình:

    python -B benchmarks/ocr/run_holdout_r7.py score benchmarks/ocr/evidence/r7-holdout/raw.json OUT_MOI.json benchmarks/ocr/evidence/r7-holdout/meaning-review.json
