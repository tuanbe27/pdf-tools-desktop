# Gọn PDF · OCR vòng 6

Ca `(59/67)^2` mang trạng thái “tập ký tự khớp” ở vòng 6 và không bị chặn duyệt.

**Chưa đạt, không phát hành chế độ này.** DEV R5 hết lỗi nhiễu mép chữ,
nhưng holdout cho thấy cả ba bản Lưu PDF có lỗi đổi nghĩa không cảnh
báo: +M chuyển bình phương của cả phân số sang bình phương tử số.
Đây không phải cải tiến có thể dùng để tự xác nhận công thức. R6 giữ
nguyên app 0.1, lệnh mặc định và dự đoán thô; thay đổi sau cờ.

## Chẩn đoán và lựa chọn trên DEV

R5 có một nội dung × hai nhóm font × hai cách xuất, không phải bốn
tài liệu độc lập. Bản JetBrains Mono chèn 1, bản font Windows chèn g
trước bốn phân số trong dòng. Tất cả ca sai có mực của chữ liền kề
trong crop. Che đúng mực mà không đổi kích thước khôi phục cả bốn ca
mỗi bản. Đối chứng phân số đứng riêng vẫn đúng.

| Kết quả +M DEV R5 | JetBrains Lưu | JetBrains Print | Windows Lưu | Windows Print |
|---|---:|---:|---:|---:|
| Gốc 8 pt | 4/8 | 4/8 | 4/8 | 4/8 |
| Cắt trái chừa 4 pt, loại | 8/8 | 8/8 | 4/8 | 4/8 |
| Cắt trái chừa 2 pt | 8/8 | 8/8 | 8/8 | 8/8 |
| Cắt trái 0 pt, loại vì bỏ đệm không thêm điểm | 8/8 | 8/8 | 8/8 | 8/8 |
| Che mực, giữ cỡ ảnh, chỉ chẩn đoán | 8/8 | 8/8 | 8/8 | 8/8 |
| Chọn: tối đa 2 pt khi có chữ cạnh, giữ lề gốc nơi khác | 8/8 | 8/8 | 8/8 | 8/8 |

[Chẩn đoán và cấu hình bị loại](r6-dev/DIAGNOSIS.md),
[kiểm chéo](r6-dev/CROSS-CHECK.md), [dựng vị trí](r6-dev/GEOMETRY.md),
[crop cuối](r6-dev/CROP.md), [Times New Roman](r6-dev/TIMES-NEW-ROMAN.md).
Trên crop cũ, bản Lưu cảnh báo 4/4 lỗi mỗi nhóm, báo nhầm 0/4; bản
Print thiếu ánh xạ ở bốn ca nên không kiểm. DEV Word bổ sung dựng đúng
5/5 cấu trúc có hỗ trợ ở bản Lưu (gồm hỗn số thật, phân số lồng, mũ và
chỉ số), 1/5 ở bản Print; đều từ chối căn. Hai bản DEV này ghép cặp.

## Holdout duy nhất, sáu bản ghép cặp

Ba DOCX nội dung khác nhau theo [manifest khóa](holdout-r6/README.md);
4 trang, 24 công thức (12 nội dòng, 12 đứng riêng) và 16 nhãn chữ mỗi
bản. Không gộp hai cách xuất hay ba tài liệu thành một tỷ lệ. Nhãn và
hash commit **135abf6** trước đổi engine. [Khóa cấu hình](r6-final-config.json)
commit **09c4d0a** và SHA-256
`2f6e3827cac0ef0cff28e61cdb5e4e79521d8b0c92056adc37aafb872bb1b8e7`.
Một lượt, không đổi crop, ngưỡng, biểu thức hay dự đoán sau khi xem.
Nguồn +M chấm riêng; trong tập này không có ca dùng bản dựng thay
vì +M ở vùng ghép được. Mọi khoảng tin cậy là Wilson 95%.

| Tài liệu / xuất | +M token và chuẩn hóa an toàn /24 (Wilson %) | Nội dòng /12 | Đứng riêng /12 | Dựng khớp /24 | Precision / Recall (IoU 0,5) |
|---|---:|---:|---:|---:|---:|
| Quang học / Lưu | 11 (27,8913–64,9251) | 6 | 5 | 13 | 21/24 · 21/24 |
| Quang học / Print | 13 (35,0749–72,1087) | 6 | 7 | 2 | 22/24 · 22/24 |
| Chuyển động / Lưu | 12 (31,4274–68,5726) | 6 | 6 | 14 | 22/24 · 22/24 |
| Chuyển động / Print | 15 (42,7100–78,8406) | 8 | 7 | 2 | 22/24 · 22/24 |
| Hình học / Lưu | 13 (35,0749–72,1087) | 8 | 5 | 13 | 21/24 · 21/24 |
| Hình học / Print | 12 (31,4274–68,5726) | 6 | 6 | 2 | 22/24 · 22/24 |

Wilson precision và recall 21/24: 68,9961–95,6557%; 22/24:
74,1512–97,6841%. “Dựng khớp” chấm trên toàn bộ 24 nhãn, không loại
ca bỏ qua để tăng điểm. `score.json` tách thêm nguồn “cả hai đồng ý”,
“+M xung đột bản dựng”, “+M một mình”, “không có đầu ra”.

| Tài liệu / xuất | Lỗi đổi nghĩa: cảnh báo / lọt | Wilson tỷ lệ bắt lỗi | Báo nhầm trên công thức đúng (Wilson %) | Trượt ghép vùng / chưa kiểm chéo |
|---|---:|---:|---:|---:|
| Quang học / Lưu | 1 / 1 | 9,4531–90,5469% | 6/19 (15,3644–53,9896) | 3 / 2 |
| Quang học / Print | 2 / 0 | 34,2380–100% | 1/20 (0,8881–23,6131) | 2 / 16 |
| Chuyển động / Lưu | 1 / 1 | 9,4531–90,5469% | 5/20 (11,1862–46,8701) | 2 / 2 |
| Chuyển động / Print | 2 / 0 | 34,2380–100% | 1/20 (0,8881–23,6131) | 2 / 16 |
| Hình học / Lưu | 2 / 1 | 20,7660–93,8508% | 3/18 (5,8366–39,2220) | 3 / 2 |
| Hình học / Print | 2 / 0 | 34,2380–100% | 2/20 (2,7866–30,1034) | 2 / 16 |

Mẫu số an toàn chỉ gồm công thức ghép IoU ≥ 0,5 có đầu ra; “chưa kiểm
chéo” không tính là cảnh báo đổi nghĩa. Báo nhầm tính trên công thức
đúng về nghĩa, gồm ca tương đương đã rà. Các dấu phẩy thập phân đổi
sang chấm được xếp lỗi bảo toàn ký hiệu trong ngữ cảnh Việt, tách
nguyên nhân trong tệp rà. Xung đột do ngoặc nhóm và chữ đậm vô hại
chiếm nhiều báo nhầm. Không cộng các hộp dưới ngưỡng để nâng điểm.

- Lỗi lọt trên ba bản Lưu: `(59/67)^2 → 59^2/67` và hai ca tương tự.
  Tập ký tự không thay đổi, còn bộ dựng bỏ qua vùng phức hợp.
- Ba bản Print có cảnh báo ở các ca mũ, nhưng bản dựng riêng lại bỏ
  mũ và chỉ hiện phân số; đây là **lỗi phạm vi bản dựng**, không phải
  bản thay thế đúng. Cả ba bản Print còn có hai mảnh dự đoán không ghép
  được trên trang 1 (ví dụ `^{59}` và một mảnh mũ khác), không cảnh báo.
  Vì vậy **không** coi “0 lỗi lọt trong các ca ghép vùng” là Print an toàn.
- Ba nhóm Lưu bỏ sót vectơ trong dòng và có hộp chỉ số có thể cho
  LaTeX đúng nhưng không đạt IoU; bản Print bỏ sót vectơ và có chỉ số
  bị tách. Các ứng viên không ghép nằm riêng trong score.json.

## Chữ và ngân sách

Mỗi tệp giữ nguồn lớp chữ 4/4 trang (Wilson 51,0109–100%) và 14/16
dòng chữ khớp (87,5%, Wilson 63,9772–96,5023%), không có việc OCR chữ.
Times New Roman **3/4 mỗi tệp** (75%, Wilson 30,0642–95,4413%).
Cả hai ca sai chữ của mỗi bản do “So sánh” bị gộp với biến/chữ vectơ
nội dòng; không phải lỗi mã font. DEV R5 Times New Roman cũng dưới
ngưỡng (16/17) do nhãn không gồm chữ số chú thích nhìn thấy; không
xóa số thật. Không sửa nhãn hay hộp holdout. Cỡ mẫu font nhỏ.

Windows 11 24H2 26100.10251, Ryzen 7 8845HS, RAM 15.927.148.544 B,
Rust 1.100.1 GNU, Word 16.0.17932.20670. Model +M INT8 cục bộ, ONNX
Runtime 1.32.0, một tiến trình con mỗi PDF (2 intra/1 inter), 144 dpi;
RAM trước marker 6.297.874.432 B. Bảng ghi đỉnh working set tuyệt đối
do hệ điều hành báo. “Đầu-cuối” cộng route, +M và kiểm chéo; không gồm
thời gian mở HTML hay rà tay. Thời gian theo từng trang ở score.json.

| Tài liệu / xuất | CER | Đầu-cuối ms | Nạp +M ms | P50/P95/max vùng sau nạp ms | Đỉnh cha B | Đỉnh con B |
|---|---:|---:|---:|---:|---:|---:|
| Quang học / Lưu | 33/218 | 12222,35 | 1005,13 | 424,96 / 477,48 / 478,17 | 83636224 | 1034907648 |
| Quang học / Print | 33/218 | 12231,69 | 1054,82 | 437,08 / 476,09 / 486,49 | 81936384 | 1034780672 |
| Chuyển động / Lưu | 33/240 | 12741,77 | 1089,99 | 440,94 / 506,57 / 611,65 | 83378176 | 1035157504 |
| Chuyển động / Print | 33/240 | 12322,97 | 1016,80 | 435,89 / 480,76 / 519,60 | 82100224 | 1034903552 |
| Hình học / Lưu | 33/234 | 12451,74 | 1187,50 | 430,82 / 487,83 / 502,87 | 83349504 | 1034711040 |
| Hình học / Print | 33/234 | 12268,43 | 1066,28 | 428,53 / 487,70 / 531,90 | 81678336 | 1034850304 |

Đạt giới hạn tài nguyên đã duyệt; không nới trần 1,6 GiB, 3 s/vùng
và kiểm RAM rảnh tối thiểu 2 GiB. Không có phép đo trên scan thật
hay đề thật. Bằng chứng gồm dự đoán thô, SHA crop, bảng chấm, rà
nghĩa và timing trong [evidence/r6-holdout](evidence/r6-holdout/).
Tái chấm offline, không chạy engine:

    python -B benchmarks/ocr/run_holdout_r6.py score benchmarks/ocr/evidence/r6-holdout OUT_MOI.json

SHA kết quả: `6db02bcaf60c49f5194e42428b7df9ac1dc1ec98062509c33ad5a285abf7075e`.

## Đề xuất vòng 7

Đừng chỉ siết lề hoặc tăng độ đúng trung bình. Trên một bộ DEV mới,
ưu tiên nhận diện phạm vi mũ của toàn phân số, phát hiện cụm bị tách,
và buộc so ảnh khi không xác thực được hình học. Chỉ loại cảnh báo
do trình bày sau khi có test đối chứng mũ/tử/mẫu, dấu cộng và dấu
phẩy. Đo riêng các bản Print không đủ ánh xạ, ký hiệu vectơ và biên
chữ sát công thức. Sau đó khóa holdout độc lập mới trước khi chỉnh
hay đo vòng tiếp theo.

## Kiểm thử bàn giao

OCR Lab Windows: 28/28 mặc định và 37/37 với formula-ort; scorer
self-test 72 đầu vào. Smoke Chrome 159.0.8154.59: desktop/tablet/điện
thoại, nháp và xuất, cảnh báo R6, ký tự trùng, LaTeX thô giữ nguyên,
Print chưa kiểm chéo; 0 yêu cầu HTTP(S), 0 lỗi JavaScript. CI Windows
kiểm app chính, Lab mặc định và cả build/test formula-ort.
