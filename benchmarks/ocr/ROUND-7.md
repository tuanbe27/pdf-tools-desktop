# Gọn PDF · OCR vòng 7, mốc dừng sau bước 5

**Chưa hoàn thành vòng 7.** Hai trong ba bản Lưu PDF trên DEV vượt
ngưỡng 60% cần soát. Dừng theo phiếu; không làm bước 6–8, không
chạy holdout R7, không phát hành. App 0.1 và chế độ mặc định không đổi.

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
