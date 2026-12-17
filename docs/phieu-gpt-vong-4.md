# Phiếu việc vòng 4: lấy chữ từ PDF trước, OCR sau, chế độ công thức +M

Repo `tuanbe27/pdf-tools-desktop`, nhánh `main` từ commit `91982c9` (đã gộp vòng 3). Làm trên nhánh `ocr-r4-text-layer`. Mỗi bước một commit, có số đo. Repo vẫn private, giữ mọi quyền, không thêm LICENSE mở.

## 1. Bối cảnh từ vòng 3 (đọc `benchmarks/ocr/ROUND-3.md`)

- OCR chữ Toán–Lý trên holdout r3 chỉ đạt khoảng 60% dòng khớp. Các luật gợi ý tăng 20→30/32 trên dev nhưng chỉ +1/64 trên holdout: **luật khớp với bộ dev, không đúng cho câu mới**.
- Fine-tune Tesseract bằng 576 dòng Toán–Lý làm model quên chữ Việt thường (36/36 → 30/36).
- Số công thức holdout là của **PP-FormulaNet S**, không phải +M. S có lỗi đổi nghĩa (mất dấu âm, bỏ `sin`). +M FP32 cần khoảng 1,31 GiB RAM trên Windows.
- Công thức trên Windows mới chạy phần lõi model từ tensor chuẩn bị bằng Python/Linux. Chưa có luồng trọn vẹn trong EXE.
- Holdout r3 đã dùng xong, từ giờ là **bộ dev**.

## 2. Hướng đã chốt

1. **Ưu tiên lớp chữ có sẵn trong PDF.** Đề giáo viên phần lớn soạn bằng Word rồi xuất PDF. Chỉ OCR trang hoặc vùng không có chữ dùng được.
2. **Không dùng PP-FormulaNet S cho người dùng.** Công thức dùng +M trong một **chế độ công thức tùy chọn**: model là gói tải riêng do người dùng tự đặt cạnh EXE, app chỉ kiểm SHA-256, **không tự tải từ mạng**.
3. Mặc định của EXE và app Gọn PDF 0.1 không đổi. Mọi tính năng mới nằm sau cờ.

## 3. Các bước, theo đúng thứ tự

### Bước 0 — Sửa cách đọc báo cáo vòng 3
Thêm vào đầu `ROUND-3.md` một đoạn ngắn: (a) 30/32 trên dev là do luật viết theo dev, holdout chỉ +1/64; (b) điểm công thức holdout là của S, không so được với +M vòng 2. Không sửa số.

### Bước 1 — Dựng và KHÓA holdout r4 trước mọi code mới
`benchmarks/ocr/holdout-r4/`, tài liệu **tự soạn**, mỗi loại ≥ 8 trang:
- PDF xuất từ trình soạn thảo với font Unicode (chữ + công thức Equation/OMML hoặc LaTeX).
- PDF có chữ mã **TCVN3** (.VnTime…) và **VNI**. Kiểm giấy phép font trước. Nếu không được phân phối PDF nhúng font đó, giữ tệp ngoài git, chỉ commit nhãn + SHA-256, và ghi rõ là không tái lập công khai được.
- PDF hai cột, có bảng, có hình kèm chú thích.
- PDF chỉ chứa ảnh (in ra rồi scan thật nếu có máy; nếu không thì mô phỏng và ghi rõ).
Nhãn cho mỗi trang: chữ chuẩn theo thứ tự đọc, khung và loại từng vùng (chữ / công thức / bảng / hình), LaTeX chuẩn cho mỗi công thức. Commit kèm SHA-256 **trước** khi viết bộ lấy chữ. Ghi công cụ và phiên bản dùng để tạo PDF.

### Bước 2 — Lấy chữ từ lớp text PDF (Rust)
- So sánh ứng viên trên bộ dev, ghi giấy phép và kích thước: `lopdf` (đang dùng), một crate trích chữ thuần Rust, PDFium (DLL đi kèm, kiểm giấy phép và dung lượng). Chọn một, nêu lý do.
- Xuất từng ký tự/từ kèm khung tọa độ (ghi đơn vị và gốc trục), font, trang.
- Dựng thứ tự đọc cho trang một cột và hai cột; không tự sửa chữ.
- CLI mới (ví dụ `gon-pdf-ocr extract input.pdf out-dir`), ghi bản nháp JSON cùng schema với màn soát hiện có, mở được bằng `review.html`.

### Bước 3 — Nhận biết lớp chữ hỏng và đổi TCVN3/VNI → Unicode
- Nhận biết theo tên font (`.Vn*`, `VNI-*`…), thiếu ToUnicode, và phân bố ký tự bất thường.
- Bảng chuyển đổi TCVN3 và VNI → Unicode NFC, có test cho **từng** ký tự có dấu và các ca chữ hoa.
- Không chắc thì không đoán: đánh dấu trang/vùng cần OCR và hiện lý do trong màn soát.

### Bước 4 — Định tuyến trang/vùng
- Mỗi trang và vùng nhận một nguồn: `text-layer`, `text-layer-converted`, `ocr-text`, `formula-candidate`, `image`. Ghi lý do định tuyến trong JSON.
- Ứng viên công thức trong PDF có chữ: font ký hiệu (Symbol, MT Extra, Cambria Math…), glyph không map Unicode, ký tự toán dày đặc. Vẽ vùng bằng Windows.Data.Pdf ở DPI cố định rồi cắt ảnh.
- Trang không có chữ: OCR chữ bằng đường Tesseract hiện có (`--scan`). Không đưa lại các luật gợi ý vòng 3 vào điểm số.

### Bước 5 — Chế độ công thức +M chạy trọn vẹn trên Windows
- Viết lại phần chuẩn bị ảnh (resize, pad, normalize) và giải mã token bằng **Rust**, không cần Python. Chứng minh tương đương với PaddleX trên bộ dev: so tensor (sai số tối đa) và chuỗi LaTeX giải mã.
- Chạy ORT CPU trong **tiến trình con riêng**, xử lý xong thì thoát. Trước khi chạy, kiểm RAM trống ≥ 2 GiB; thiếu thì báo bằng tiếng Việt, không chạy.
- Gói model: tệp ONNX + vocab đặt trong thư mục cố định cạnh EXE, kiểm SHA-256 khi nạp; ghi nguồn, revision, giấy phép Apache-2.0 trong thông báo bên thứ ba. Không commit trọng số.
- Đo trên Windows: FP32 và INT8 (đo INT8 thật trên Windows), RAM đỉnh tuyệt đối của tiến trình con, thời gian nạp, trung vị/P95 mỗi vùng, đầu-cuối từ PNG đến LaTeX.
- Ngân sách: RAM đỉnh tiến trình con ≤ 1,6 GiB, ≤ 3 s/vùng sau lượt nạp. Không đạt thì báo số và dừng ở mức thử nghiệm.

### Bước 6 — Chạy holdout r4 một lần
Khóa cấu hình cuối (hash EXE, model, tham số) trong một commit, rồi chạy holdout r4 **một lần**.

## 4. Cách đo (thêm vào `score.py` hoặc script riêng)

| Phần | Chỉ số |
|---|---|
| Lớp chữ | CER, khớp nguyên dòng, tỷ lệ trang định tuyến đúng nguồn |
| TCVN3/VNI | Tỷ lệ trang nhận biết đúng; CER sau chuyển đổi |
| Thứ tự đọc | Số vùng đúng thứ tự trên trang hai cột |
| Phát hiện công thức | Precision/recall vùng công thức (IoU ≥ 0,5) |
| Công thức +M | Khớp token, chuẩn hóa an toàn, và **số lỗi đổi nghĩa** (dấu, hàm, phân số, mũ) tách riêng |
| Tài nguyên | Thời gian/trang đầu-cuối, RAM đỉnh mặc định và chế độ công thức |

Wilson 95% cho mỗi nhóm, không gộp nhóm. Báo cả cấu hình bị loại.

## 5. Ràng buộc

- Offline: không gọi mạng, không API OCR/LLM cloud, không OpenCode. Gói model do người dùng tự đặt, app không tải.
- Không sửa tay dự đoán, không chọn tham số bằng holdout r4, không viết luật theo lỗi của holdout.
- Không commit EXE, ZIP, ONNX, traineddata, DLL PDFium, font không có quyền phân phối, tài liệu hay dữ liệu học sinh thật.
- Không đổi mặc định EXE và app 0.1. Gọi tiến trình con bằng mảng đối số, đường dẫn cố định.

## 6. Bàn giao

- PR `ocr-r4-text-layer` → `main`, không tự merge. CI Windows xanh, `cargo test` hai crate, smoke test.
- `benchmarks/ocr/ROUND-4.md`: bảng dev cho mọi cấu hình đã thử, kết quả holdout r4 một lần, Wilson 95%, nhóm lỗi, tài nguyên, máy và phiên bản.
- `evidence/` có dự đoán thô, điểm, timing; lệnh chấm lại được.
- Hướng dẫn trong `PORTABLE.md` cách đặt gói model công thức và kiểm SHA-256.
- Trả lời bằng tiếng Việt: đạt/chưa đạt từng phần, số chính, việc chưa làm được và lý do, đề xuất vòng 5.

**Dừng lại và hỏi** nếu: cần nới ngân sách RAM/thời gian, cần phụ thuộc có giấy phép không phải MIT/Apache/BSD, cần DLL lớn hơn 20 MB, không có cách hợp lệ tạo PDF TCVN3/VNI, hoặc muốn bỏ một bước.

---

## Prompt dán cho GPT

```text
Bạn tiếp tục dự án Gọn PDF trong repo GitHub riêng tuanbe27/pdf-tools-desktop, nhánh main từ commit 91982c9.

ĐỌC TRƯỚC và coi là ràng buộc bắt buộc:
1. AGENTS.md
2. docs/phieu-gpt-vong-4.md (phiếu việc này: hướng đã chốt, bước 0–6, cách đo, ràng buộc, bàn giao)
3. benchmarks/ocr/ROUND-3.md và .claude/skills/ocr-benchmark/SKILL.md

HƯỚNG ĐÃ CHỐT, không tự đổi:
- Lấy chữ từ lớp text PDF trước; chỉ OCR trang/vùng không có chữ dùng được; đổi TCVN3/VNI sang Unicode.
- Không dùng PP-FormulaNet S cho người dùng. Công thức dùng +M trong chế độ tùy chọn, chạy trọn vẹn bằng Rust + ONNX Runtime trên Windows, tiến trình con riêng, kiểm RAM trống ≥ 2 GiB. Gói model do người dùng tự đặt cạnh EXE, app kiểm SHA-256, không tải từ mạng.
- Mặc định EXE và app Gọn PDF 0.1 không đổi; tính năng mới sau cờ.
- Repo private, giữ mọi quyền, không thêm LICENSE mở.

LÀM ĐÚNG THỨ TỰ bước 0 → 6 trong phiếu, mỗi bước một commit trên nhánh ocr-r4-text-layer. Holdout r4 phải được commit (nhãn + SHA-256) TRƯỚC khi viết bộ lấy chữ, và chỉ chạy một lần sau khi khóa cấu hình cuối. Holdout r3 nay là bộ dev.

CẤM: gọi mạng/API cloud/OpenCode; sửa tay dự đoán; chọn tham số hay viết luật theo holdout r4; commit EXE, ZIP, ONNX, traineddata, DLL, font không được phép phân phối, tài liệu hay dữ liệu học sinh thật.

BÀN GIAO: PR ocr-r4-text-layer → main, không tự merge, CI Windows xanh; benchmarks/ocr/ROUND-4.md có bảng dev (kể cả cấu hình bị loại), holdout r4 một lần với Wilson 95%, nhóm lỗi, số lỗi đổi nghĩa của công thức tách riêng, RAM đỉnh và thời gian đầu-cuối trên Windows; evidence/ chấm lại được.

Trả lời tôi bằng tiếng Việt: đạt/chưa đạt từng phần, số chính, việc chưa làm và lý do, đề xuất vòng 5. Nói thẳng nếu chưa đạt.

Dừng lại và hỏi tôi nếu cần nới ngân sách, thêm phụ thuộc có giấy phép lạ hoặc DLL > 20 MB, không tạo hợp lệ được PDF TCVN3/VNI, hoặc muốn bỏ một bước.
```
