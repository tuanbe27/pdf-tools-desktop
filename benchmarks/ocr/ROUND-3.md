# Gọn PDF · Benchmark OCR vòng 3

**Chưa đạt 90% trên holdout Toán–Lý**, ở cả chữ và công thức. Không thay model mặc định, không thay Gọn PDF 0.1. Các bước 0 → A → B → C → E → D → F được commit theo thứ tự; D/F chạy vì OCR chữ tự động sau A–C vẫn dưới 90%.

**Cách đọc số liệu:** 30/32 trên dev là kết quả giả định áp dụng mọi gợi ý từ luật viết theo bộ dev; trên holdout, mỗi nhóm rõ/scan chỉ tăng 1/64 so với OCR thô. Điểm công thức holdout vòng 3 là của PP-FormulaNet S, không so trực tiếp với +M vòng 2.

## Giao thức đã khóa trước khi đo

- Freeze tại `bfa5f74`: [256 PNG](holdout-r3/README.md) gồm 64 dòng chữ và 64 biểu thức mới, mỗi mẫu có hai chất lượng. Đã kiểm SHA-256 từng ảnh và độc lập với các bộ dev; scan **mô phỏng**, không phải đề thật.
- Cấu hình cuối khóa tại `b1eee47` ([hash EXE, Node/model, graph và DLL](holdout-r3-run.json)). Một lượt chữ Windows, một lượt công thức Windows từ tensor. Không đổi cấu hình sau kết quả. Bản giả định áp mọi gợi ý chỉ tính từ dự đoán có sẵn, không OCR lần hai.
- [Cách chấm](SCORING.md): chữ so khớp nguyên dòng và CER; công thức chấm token, thêm chuẩn hóa LaTeX bảo thủ. Wilson mô tả từng chất lượng, không gộp cặp rõ và scan thành mẫu độc lập. Không sửa tay dự đoán; không dùng API OCR/LLM hoặc OpenCode.

## Kết quả holdout đã khóa

| Loại và chất lượng | Khớp thô | Wilson 95% | Giả định áp mọi gợi ý / chuẩn hóa bảo thủ | Wilson 95% |
|---|---:|---:|---:|---:|
| Chữ rõ | 38/64 (59,375%) | 47,1452%–70,5431% | 39/64 (60,9375%) | 48,6919%–71,9444% |
| Chữ scan | 39/64 (60,9375%) | 48,6919%–71,9444% | 40/64 (62,5%) | 50,2504%–73,334% |
| Công thức rõ | 3/64 (4,6875%) | 1,6069%–12,8997% | 24/64 (37,5%) | 26,666%–49,7496% |
| Công thức scan | 7/64 (10,9375%) | 5,4001%–20,8986% | 20/64 (31,25%) | 21,2311%–43,3923% |

Chữ: lỗi ký tự thô **32/3.091 (1,0353%)** cho mỗi chất lượng; giả định áp mọi gợi ý còn **30/3.091 (0,9706%)**. Mỗi chất lượng có 2 vị trí gợi ý và **0/64** nhắc tách vùng. Không suy ra khả năng của người duyệt.

Công thức: chuẩn hóa an toàn không phải chấm tương đương toán học đầy đủ. Mỗi chất lượng có ít nhất 8 lỗi đổi nội dung rõ ràng: rõ `R3F07,22,25,28,46,53,62,63`; scan `R3F02,07,20,21,22,25,60,63`. Kể cả coi tất cả ca còn lại đúng nghĩa, trần vẫn **56/64 (87,5%)** mỗi nhóm. Ví dụ S bỏ `sin` khỏi tích phân rõ F46, mất dấu âm F25 ở cả hai chất lượng, và bỏ phân số lồng ở scan F07. Không sửa dự đoán để tính điểm.

### Nhóm lỗi

| Kết quả | Hy Lạp | Mũ/chỉ số | Đơn vị | Thập phân | Khoảng trắng | Dấu Việt | Khác |
|---|---:|---:|---:|---:|---:|---:|---:|
| Chữ thô rõ | 14 | 9 | 8 | 0 | 1 | 0 | 4 |
| Chữ giả định rõ | 13 | 9 | 6 | 0 | 1 | 0 | 4 |
| Công thức token rõ | 0 | 38 | 4 | 5 | 0 | 0 | 55 |
| Công thức chuẩn hóa rõ | 1 | 16 | 11 | 5 | 0 | 0 | 36 |
| Chữ thô scan | 14 | 9 | 7 | 0 | 0 | 0 | 4 |
| Chữ giả định scan | 13 | 9 | 5 | 0 | 0 | 0 | 4 |
| Công thức token scan | 1 | 38 | 4 | 5 | 0 | 0 | 53 |
| Công thức chuẩn hóa scan | 6 | 24 | 15 | 7 | 0 | 0 | 40 |

Một vùng có thể thuộc nhiều nhóm. Ví dụ chữ T10 rõ nhầm `Ω → 9`, T15 rõ `m/s² → m/s?`, T35 rõ dính `1,4m`. Dữ liệu theo ID có trong score.json.

### Tài nguyên holdout

Windows 11 build 26100 x64, Ryzen 7 8845HS, khoảng 14,83 GiB RAM. Chữ: Node 24.13.1, Tesseract.js/core 7.0.0, vie 4.0.0 số nguyên, PSM 6, GDI+ bicubic 1,5×, một worker. Nạp worker 169,99 ms, tiền xử lý cả lô 687 ms, tiến trình con 6.572 ms, RSS Node+worker **125.976.576 B (120,14 MiB)** lấy mẫu 25 ms, không phải đỉnh cả app. Công thức: ORT 1.32.0 CPU, Rust release, intra/inter 2/1. Nạp 757,55 ms, Windows PeakWorkingSetSize tuyệt đối **663.166.976 B (632,445 MiB)**. Đây là số đo từ tensor; không phải đỉnh của quy trình Windows đầu-cuối.

| Đường chạy | p50 vùng (ms) | P95 vùng (ms) | Max (ms) |
|---|---:|---:|---:|
| Chữ: OCR + gợi ý rõ | 52,07 | 62,01 | 109,96 |
| Công thức: đọc tensor + ORT rõ | 243,72 | 368,38 | 393,98 |
| Chữ: OCR + gợi ý scan | 43,67 | 51,71 | 60,35 |
| Công thức: đọc tensor + ORT scan | 240,09 | 367,18 | 469,02 |

P95 ở bảng theo chất lượng dùng nearest-rank trên các vùng của nhóm; thời gian nạp đo riêng. Công thức toàn lượt sau vùng đầu p50/p95 **240,19/368,38 ms**, max cả lượt **469,03 ms**. Tiền xử lý cùng PaddleX trên máy Linux 2,839 s/lô, giải mã tokenizer 5,202 s/lô (gồm khởi động Python); Windows không chạy hai đoạn đó, không cộng RAM qua hai máy. Chỉ tensor đạt ngân sách máy Windows; **chưa xác minh OCR đầu-cuối Windows**.

## Các cấu hình dev đã thử (giữ cả cấu hình bị loại)

### A · Tesseract.js, 10 cấu hình × 2 bộ chữ

[Thiết lập, phiên bản, mã băm, lệnh và timing từng vùng](r3-text-a/README.md). Các cột thời gian tính ms, RSS Node lấy mẫu mỗi 25 ms. Hai bảng lần lượt là hồi quy 36 và STEM 32, không gộp:

| Cấu hình | Thay đổi |
|---|---|
| psm7 | Cắt đúng một dòng bằng PSM 7 |
| spaces | Giữ khoảng trắng giữa từ (`preserve_interword_spaces=1`) |
| eng / grc | Cùng `vie`, thêm `eng` hoặc `grc` |
| words | Từ đơn vị và mẫu thập phân dùng cú pháp Tesseract nạp vào MEMFS trước khi tái khởi tạo dùng chúng |
| scan2 | Phóng 2× thay vì 1,5× |
| border15 | Thêm viền trắng 15 px sau khi phóng |
| sauvola | Nhị phân hóa cục bộ Sauvola (`thresholding_method=2`) thay vì Otsu |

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

Không cấu hình nào tăng điểm dòng vượt 20/32 của `scan15`. PSM 7 làm hỏng vùng nhiều dòng. Chọn giữ `--scan`; không đổi mặc định.

### B · Gợi ý và confidence

| Bộ dev | OCR thô rõ / nhỏ | Thô tổng, lỗi ký tự | Giả định áp dụng mọi gợi ý rõ / nhỏ | Giả định tổng, lỗi ký tự |
|---|---:|---:|---:|---:|
| Hồi quy chữ Việt | 18/18 · 18/18 | **36/36**, 0/2.634 | 18/18 · 18/18 | **36/36**, 0/2.634 |
| Toán–Lý | 10/16 · 10/16 | **20/32**, 15/1.240 | 15/16 · 15/16 | **30/32 (93,75%)**, 4/1.240 |

| Bộ dev | Phóng cả lô (ms) | Nạp worker (ms) | OCR p50/P95 (ms/vùng) | RSS Node (MiB) | Luật p50/P95 (ms/vùng) |
|---|---:|---:|---:|---:|---:|
| 36 hồi quy | 257 | 173,51 | 74,18 / 110,91 | 120,55 | 0,003 / 1,779 |
| 32 Toán–Lý | 81 | 164,83 | 30,49 / 43,35 | 121,04 | 0,010 / 1,826 |

Ngưỡng confidence thử 75 và 95: cùng điểm OCR thô và phép chiếu; chuyển 75→95 có thêm vùng được tô (0→8/32 dev STEM). Lựa chọn chỉ đổi hiển thị. [Dữ liệu, cách tính và chi tiết](r3-text-b/README.md). 30/32 chỉ là giả định trên bộ dev đã dùng xây quy tắc, không phải điểm nhận dạng.

### C · Ba model chữ trên cùng input

| Lõi | Mô hình | Bộ dev | Khớp rõ + scan | CER (lỗi/ký tự) | Nạp ms | Trung vị/P95 ms | RSS đỉnh B |
|---|---|---|---:|---:|---:|---:|---:|
| Tự động | current-int | regression36 | 18/18 + 18/18 | 0/2634 | 212.698 | 75.124 / 108.171 | 128516096 |
| Tự động | current-int | stem32 | 10/16 + 10/16 | 15/1240 | 150.541 | 30.949 / 46.145 | 128880640 |
| Tự động | finetuned-int | regression36 | 17/18 + 13/18 | 7/2634 | 150.258 | 74.118 / 107.913 | 118386688 |
| Tự động | finetuned-int | stem32 | 9/16 + 9/16 | 20/1240 | 173.444 | 30.303 / 43.432 | 115032064 |
| SIMD cố định | current-int | regression36 | 18/18 + 18/18 | 0/2634 | 174.759 | 72.855 / 110.303 | 129277952 |
| SIMD cố định | current-int | stem32 | 10/16 + 10/16 | 15/1240 | 88.658 | 30.063 / 43.954 | 126369792 |
| SIMD cố định | finetuned-int | regression36 | 17/18 + 13/18 | 7/2634 | 86.655 | 72.548 / 111.38 | 114216960 |
| SIMD cố định | finetuned-int | stem32 | 9/16 + 9/16 | 20/1240 | 84.754 | 30.48 / 45.916 | 107061248 |
| SIMD cố định | initial-float | regression36 | 18/18 + 18/18 | 0/2634 | 94.103 | 140.689 / 195.774 | 152621056 |
| SIMD cố định | initial-float | stem32 | 10/16 + 11/16 | 14/1240 | 89.657 | 58.948 / 80.385 | 149065728 |
| Tự động (relaxed SIMD) | initial-float | regression36, stem32 | Không có | Không có | Không ghi được | Không ghi được | Không ghi được |

| Mô hình | .traineddata (B) | SHA-256 |
|---|---:|---|
| current-int, đóng gói hiện tại | 7763728 | `164d9bed7e5a6444586d39434cc1adf4df976cfe23cffd6468e444c94703640a` |
| initial-float, base được duyệt | 12435550 | `b6b49293d95d0b6dbd8780174627e82c75be957b6f4ed9862155540d6b00bb45` |
| finetuned-int, bị loại | 1600514 | `78b9fb6f24a4a1ec778879274bc0c5a959dab2c6efaebc8ce37575e5f521402f` |

Đo cùng lõi SIMD cố định và tiền xử lý, trước/sau đổi thành số nguyên. Float base ở lõi tự động bị lỗi DotProductSSE nên không có điểm ở hai lượt đó. Probe một vùng: 4 lõi thường/không relaxed nhận dạng được, relaxed SIMD non-LSTM lỗi. Bản fine-tune số nguyên **30/36**, thấp hơn yêu cầu 36/36; không đóng gói. [Nguồn float, SHA, dung lượng, corpus 576 dòng, lệnh tesstrain và kết quả tất cả probe](r3-text-c/README.md). Không đưa weight vào repo.

### E · ONNX công thức

| Model / đường chạy | Vùng | Khớp thô / chuẩn hóa | Nạp | p50 | p95 | max | RAM đỉnh |
|---|---:|---:|---:|---:|---:|---:|---:|
| S FP32 Windows native, chỉ tensor | 36 | 14/36 / 14/36 (token giống Linux) | 942,86 | 174,63 | 418,87 | 443,66 | 663.519.232 B (632,781 MiB) |
| +M FP32 Windows native, thử ngân sách | 3 | không chấm | 2094,07 | — | — | 972,46 | 1.373.339.648 B (1309,719 MiB) |
| +M FP32 Linux CPU | 36 | 18/36 / 22/36 | 6744,17 | 1040,26 | 1436,12 | 1552,84 | 1.786.368 KiB |
| S INT8 Linux CPU, chuyển hằng số | 36 | 13/36 / 13/36 | 565,03 | 205,31 | 270,88 | 312,99 | 882.012 KiB |
| +M INT8 Linux CPU, chuyển hằng số | 36 | 18/36 / 22/36 | 2180,79 | 918,32 | 1267,98 | 1310,42 | 1.444.252 KiB |
| +M INT8 trực tiếp Linux CPU (no-op) | 36 | 18/36 / 22/36 | xem JSON | 893,93 | 1501,36 | 1534,74 | 1.789.960 KiB |
| S/+M FP16 Linux CPU; S cũng thử Windows CPU | 0 | — | — | — | — | — | không nạp được (kiểu Cast.5) |

| Cấu hình bổ sung | Bộ | Token / chuẩn hóa an toàn | p50/P95/max (ms) |
|---|---|---:|---:|
| S FP32 Linux, cùng phiên chạy | 36 gốc | 14/36 · 14/36 | (230.7, 355.19, 366.12) |
| S FP32 Linux, đợt tiếp theo cùng session | 32 STIX dev vòng 2 | 0/32 · 4/32 | (255.88, 349.55, 350.46) |
| S INT8 trực tiếp, Linux | Dev gốc | Không có lượt đủ; graph không lượng tử hóa | — |

S Linux FP32 nạp 888,97 ms, đỉnh 987.788 KiB **chung tiến trình chạy nối hai bộ**, không dùng làm RAM riêng mỗi bộ và không gộp điểm. +M INT8 chưa chạy trên Windows; FP16 không nạp được ở cấu hình CPU đã thử. Không đo beam/preprocess khác vì probe không được tích hợp làm OCR đầu-cuối. [Đường chạy, số đo, lỗi, giấy phép và tái lập](../../experiments/formula-review/ort-probe/README.md). Bộ STIX cũ [chấm riêng](evidence/dev-r2-stix32-s) từ dự đoán đã có, không chạy lại model.

### D · Engine chữ thay thế

| Bộ dev | Tiền xử lý trước bộ nhận dạng dòng | Chính xác clear / scan | CER clear / scan (%) | Nạp model / vùng đầu (ms) | Median / P95 vùng sau (ms) | RSS đỉnh lấy mẫu (MiB) |
|---|---|---|---|---|---|---|
| Regression 36 | Toàn vùng | 0/18 · 0/18 | 93.6978 · 93.8497 | 58.80 · 58.92 | 25.60 · 28.69 | 88.008 |
| Regression 36 | Chiếu hàng/tách dòng, cắt lề | 0/18 · 0/18 | 11.4655 · 12.9841 | 55.43 · 76.44 | 84.44 · 108.97 | 100.027 |
| STEM 32 | Toàn vùng | 0/16 · 0/16 | 14.6774 · 54.6774 | 58.94 · 40.46 | 24.86 · 31.59 | 92.941 |
| STEM 32 | Chiếu hàng/tách dòng, cắt lề | 0/16 · 0/16 | 13.8710 · 12.7419 | 59.60 · 46.67 | 34.37 · 57.22 | 97.359 |

Cả bốn lượt đều không khớp toàn dòng; model thiếu nhóm nguyên âm Việt và các dấu tổ hợp, không thay Tesseract. [Thiết lập và bằng chứng](r3-text-d/README.md).

### F · Nhắc soát thủ công

| Bộ dev | Có nhắc ký hiệu | Có nhắc confidence thấp | Tiền xử lý (ms/lô) | Nạp (ms) | OCR p50/P95 (ms/vùng) | RSS lấy mẫu (MiB) |
|---|---:|---:|---:|---:|---:|---:|
| Hồi quy 36 | 0/36 | 0/36 | 245 | 220,17 | 73,73 / 111,01 | 120,09 |
| Toán–Lý 32 | 2/32 | 0/32 | 78 | 159,10 | 30,82 / 42,91 | 120,19 |

| Bộ | OCR thô | Giả định áp dụng mọi luật |
|---|---|---|
| Hồi quy 36 | `473bd30c1e21a71094cf615fe7057dca8497a062baf6da19ca50d6e4d0df2a5a` | cùng SHA thô |
| Toán–Lý 32 | `77cf1c5a72399aa2c04fb2e32cfe7028184a8ba6de99c374a8f5352cf37c581a` | `c5c160f805d475460aca612147b90ed53d935131230ce0245fe4dd3d7ab985e6` |

0/36 và 2/32 dev có nhắc tách vùng; không tự cắt, không chuyển engine, dự đoán thô và phép chiếu giống B từng byte. [Chi tiết trigger và test](r3-text-f/README.md). Lượt cuối 0/64 rõ và 0/64 scan có nhắc; không dùng nhắc này để bảo đảm đã phát hiện lỗi.

## Chấm lại từ bằng chứng (không chạy OCR lại)

    python benchmarks/ocr/score.py --expected benchmarks/ocr/holdout-r3/expected.json --verify-reference
    python benchmarks/ocr/score.py --expected benchmarks/ocr/holdout-r3/expected.json --kind text benchmarks/ocr/evidence/holdout-r3/text/predictions.json
    python benchmarks/ocr/score.py --expected benchmarks/ocr/holdout-r3/expected.json --kind text benchmarks/ocr/evidence/holdout-r3/text/projection.json
    python benchmarks/ocr/score.py --expected benchmarks/ocr/holdout-r3/expected.json --kind formula benchmarks/ocr/evidence/holdout-r3/formula/predictions.json

[Evidence chữ](evidence/holdout-r3/text) và [evidence công thức](evidence/holdout-r3/formula) lưu dự đoán thô, timing, điểm, trạng thái gợi ý/token gốc. Không có trọng số, file build, dữ liệu thật hay ảnh đầu ra người dùng.

## Đề xuất vòng 4

1. Chữ: tách vùng ký hiệu ra khỏi vùng chữ ngay khi có bằng chứng hình học hoặc lớp text PDF. Tập huấn luyện mới giữ đủ chữ Việt phổ thông và biến thể đơn vị, rồi dùng cổng 36/36 loại sớm mô hình quên kiến thức gốc. Đo riêng nhóm Hy Lạp, mũ và đơn vị; dùng một holdout mới.
2. Công thức: đưa tiền xử lý/tokenizer tương đương vào chương trình Windows trước khi đo tài nguyên đầu-cuối; đo thực INT8 trên Windows. Ưu tiên sửa khả năng nhận dạng dấu âm/phân số lồng/hệ phương trình, không nới chuẩn LaTeX chỉ để nâng điểm.
3. Chưa tự đổi engine, nới ngân sách hay áp gợi ý. Giữ luồng soát ảnh gốc, bổ sung phép đo thời gian sửa đề thực tế khi có người đánh giá.
