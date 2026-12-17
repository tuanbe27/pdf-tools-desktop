# Phiếu việc: tăng độ chính xác OCR Toán–Lý (vòng 3)

Repo: `tuanbe27/pdf-tools-desktop`, nhánh `main`, gốc từ commit `705dea1`. Làm trên nhánh mới `ocr-accuracy-r3`, mỗi bước là một commit riêng, có số đo đi kèm.

## 1. Hiện trạng (đừng đo lại phần này, chỉ đối chiếu)

| Bộ | Hiện tại | Lỗi còn lại |
|---|---|---|
| Chữ Việt, 36 vùng ban đầu | 36/36 với `--scan` (1,5× đã chọn trên chính bộ này, nên không phải số ngoài mẫu) | — |
| Chữ Toán–Lý, 32 vùng holdout (`benchmarks/ocr/vie-stem-holdout`) | 20/32 dòng khớp, 15/1.240 lỗi ký tự | `Ω→©`, `m/s²→m/s°`, `ΔT→AT`, `µm→um`, `3,5→3.5`, mất khoảng trắng; 12/12 vùng nhiều ký hiệu đều sai |
| Công thức, 36 vùng gốc, PP-FormulaNet_plus-M | token 18/36, soát trình bày 30/36 | đổi dấu thập phân (P01, P06), `I→1` (P04), gạch trên `U` thừa |
| Công thức, 32 vùng STIX riêng, +M | token 12/32, soát trình bày 30/32 | `1,96→1.96` (H09) |

Ràng buộc chạy: EXE Windows offline, Tesseract.js 7 vi LSTM ~124 MiB RAM/worker, ~3,6 s cho 36 vùng. +M dùng 1,24 GiB RAM trên CPU Linux nên chưa nhúng vào EXE.

**Quan trọng:** hai bộ 32 vùng trên đã bị nhìn thấy lỗi, từ giờ chỉ là **bộ dev**. Không được báo chúng là số ngoài mẫu sau khi tinh chỉnh dựa trên chúng.

## 2. Mục tiêu

- Chữ Toán–Lý: ≥ 90% dòng khớp trên **holdout mới** (mục 3), không chỉ trên bộ dev.
- Công thức: ≥ 90% "giữ nội dung" và tăng rõ tỷ lệ khớp token trên holdout mới, với model **chạy được trong EXE Windows** (ngân sách gợi ý: RAM đỉnh ≤ 700 MiB, ≤ 5 s/vùng trên Ryzen 7 8845HS, CPU).
- Nếu không đạt, báo đúng số đạt được và nguyên nhân. Không làm tròn hay chọn lượt đẹp nhất.

## 3. Bước 0 — Dựng holdout mới và khóa lại TRƯỚC khi tinh chỉnh

1. Tự soạn ≥ 64 dòng chữ Toán–Lý và ≥ 64 công thức mới (không trùng biểu thức với các bộ cũ), phủ đủ: chữ Hy Lạp (Ω, Δ, λ, µ, π, ρ, ω), mũ/chỉ số (m/s², x₁), đơn vị (µm, kΩ, °C, J/(kg·K)), dấu phẩy thập phân kiểu Việt, phân số, căn, vector, giới hạn, tích phân, hệ phương trình.
2. Hai chất lượng: ảnh rõ, và **in ra giấy rồi scan/chụp thật** nếu có máy; nếu không, scan mô phỏng nhưng ghi rõ là mô phỏng. Dùng font khác bộ dev nếu được (ví dụ Noto Serif, Cambria Math, Arial) để tránh khớp phông.
3. Ghi `expected.json`, SHA-256 từng ảnh, commit vào `benchmarks/ocr/holdout-r3/` **trước** mọi thay đổi engine. Từ đó chỉ chạy holdout ở cuối, một lần cho mỗi cấu hình cuối cùng.
4. Nâng `score.py`: thêm khoảng tin cậy Wilson 95%, bảng lỗi theo nhóm (ký hiệu Hy Lạp, mũ/chỉ số, đơn vị, thập phân, khoảng trắng, dấu tiếng Việt), và cho công thức thêm một cách chấm thứ ba: chuẩn hóa LaTeX an toàn (bỏ `\left`/`\right`, lệnh khoảng cách `\,\;\!\quad`, ngoặc `{}` thừa, `\mathrm{}` quanh đơn vị) — công bố quy tắc, chấm riêng cột, không thay cột token.

## 4. Các hướng tăng độ chính xác, theo thứ tự ưu tiên

Mỗi hướng: thử trên bộ dev, ghi số, giữ lại nếu cải thiện và không làm hỏng bộ chữ Việt 36 vùng.

### A. Chữ — chỉnh Tesseract rẻ tiền (làm trước)
- Thử PSM 7 (một dòng) / PSM 6 cho vùng cắt sẵn; `preserve_interword_spaces=1`.
- Thử kết hợp ngôn ngữ `vie+eng` và `vie+grc` (hoặc `vie+equ`) để có ký tự Hy Lạp; đo cả RAM và thời gian vì thêm traineddata.
- Thử `user_patterns`/`user_words` cho đơn vị và mẫu số thập phân (`\d+,\d+`, `m/s²`, `µm`, `kΩ`…).
- Thử thêm tiền xử lý: phóng 2× so với 1,5×, nhị phân hóa Sauvola/Otsu, thêm viền trắng 10–20 px. Chọn trên bộ dev.

### B. Chữ — hậu xử lý theo ngữ cảnh, hiển thị là **gợi ý** trong màn soát
- Luật có ngữ cảnh, không thay vô điều kiện: `©`/`Q` ngay sau số → `Ω`; `um` sau số → `µm`; `AT`/`At` đứng trước `=` hoặc sau "nhiệt độ" → `ΔT`; `m/s°` → `m/s²`; số dạng `3.5` trong văn bản tiếng Việt → đề xuất `3,5`.
- Trong `review.html`: tô vàng ký tự có confidence thấp (Tesseract trả confidence theo ký tự/từ) và ký tự bị luật đổi, cho người soát chấp nhận/bỏ qua. Ghi trong JSON cả bản gốc, bản sau luật, bản đã duyệt.
- Báo hai số tách biệt: OCR thô và OCR + luật. Cảnh báo nguy cơ khớp quá với bộ dev; holdout mới là thước đo cuối.

### C. Chữ — fine-tune Tesseract vi LSTM cho Toán–Lý
- Dùng tesstrain (Apache-2.0), sinh dòng tổng hợp từ văn bản Toán–Lý tự soạn (không lấy từ holdout) với nhiều font tự do (Noto, DejaVu, STIX, Liberation), có biến dạng nhẹ.
- Fine-tune từ `vie.traineddata` 4.0.0, mở rộng bảng ký tự cho Ω Δ µ ² ³ ° ·. Theo dõi để chữ tiếng Việt thường không bị giảm (bộ 36 vùng phải giữ 36/36 với `--scan`).
- Ghi kích thước traineddata mới, SHA-256, lệnh huấn luyện tái lập được.

### D. Chữ — thử engine khác (chỉ nếu A–C chưa tới 90%)
- Ứng viên: PP-OCRv5 nhận dạng latin/vi xuất ONNX chạy qua crate `ort`, hoặc VietOCR. **Kiểm tra trước**: giấy phép code và trọng số, bảng ký tự có Ω/µ/Δ/mũ không, RAM/thời gian trên CPU.
- Cân nhắc chạy song song Tesseract và engine thứ hai, tô vàng chỗ hai engine bất đồng để soát.

### E. Công thức — đưa model vào EXE
- Xuất PP-FormulaNet-S và +M sang ONNX (paddle2onnx), chạy bằng `ort` trong Rust, không cần Python. Đo RAM đỉnh/thời gian trên Windows.
- Thử lượng tử hóa INT8 động và FP16; đo độ chính xác giảm bao nhiêu so với bản gốc trên bộ dev.
- Tiền xử lý: thêm viền, chuẩn chiều cao theo input model, thử nhị phân hóa cho bản scan. Thử beam search (nếu model hỗ trợ) so với greedy.
- Hậu xử lý gợi ý (không tự sửa): dấu thập phân `1.96` → `1{,}96` khi chế độ tiếng Việt bật; `1` ↔ `I` theo ngữ cảnh (ví dụ sau `=` trong công thức điện `U = I R`); `\overline` thừa trên chữ đơn khi ảnh scan.
- Nếu muốn so thêm model (UniMERNet, pix2tex…), kiểm tra giấy phép trọng số trước khi đưa vào gói.

### F. Định tuyến vùng hỗn hợp
- Dòng chữ chứa nhiều ký hiệu (tỷ lệ ký tự không phải chữ cái cao, confidence thấp) → đề xuất người dùng chuyển sang nhận dạng công thức hoặc tách đoạn. Chỉ là gợi ý trong màn soát, chưa tự tách vùng.

## 5. Ràng buộc bắt buộc

- Chạy offline. Không gọi API OCR cloud, không gọi OpenCode/LLM để sửa kết quả.
- Không sửa tay dự đoán để tăng điểm. Không chọn hệ số/luật bằng holdout mới.
- Chỉ dùng tài liệu, font, dữ liệu có quyền phân phối; không commit font Windows hay đề/bài của người dùng/học sinh. Ghi nguồn và giấy phép mọi model, traineddata, thư viện mới vào `THIRD-PARTY.txt`.
- Không đổi hành vi mặc định của EXE hiện tại nếu chưa có số đo; tính năng mới bật bằng cờ (ví dụ `--stem`, `--formula-model`).
- Không làm ảnh hưởng app Gọn PDF 0.1.

## 6. Bàn giao

1. Nhánh `ocr-accuracy-r3` với commit cho từng bước, `cargo test` và `tests/smoke.py` qua.
2. `benchmarks/ocr/ROUND-3.md`: bảng so sánh mọi cấu hình đã thử trên bộ dev (kể cả cấu hình bị loại), rồi kết quả **một lần** trên holdout mới cho cấu hình được chọn, kèm khoảng tin cậy, bảng lỗi theo nhóm, RAM đỉnh, thời gian trung vị/P95, máy và phiên bản.
3. Thư mục `evidence/` chứa dự đoán thô, điểm, timing; lệnh chấm lại được.
4. Nếu có model/traineddata mới: ZIP Windows mới, SHA-256, kích thước, và README cập nhật.
5. Một đoạn kết luận ngắn: đạt/chưa đạt 90% ở từng bộ, hướng tiếp theo đề xuất.
