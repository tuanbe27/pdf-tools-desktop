# Phiếu việc vòng 5: đọc ToUnicode khoan dung và kiểm PDF Word thật

> **Đính chính (17/12/2026):** bản đầu của phiếu cho rằng mẫu bố cục r4 là PDF xuất từ Word. Sai: mẫu đó tạo bằng script PyMuPDF với Arial. Chẩn đoán bước 1 cho thấy PDF có 6 mục ToUnicode sai định dạng, không glyph nào dùng các mục đó, nhưng `lopdf` bỏ cả bảng nên 3.840 lượt glyph trên 8 trang rơi sang OCR. Sửa đúng 6 mục trên bản sao đối chứng thì đọc được 8/8 trang. **Chưa có bằng chứng PDF Word bị hỏng.** Phiếu dưới đây đã sửa theo phát hiện này; bước 0 và báo cáo chẩn đoán đã commit trên nhánh `ocr-r5-word-pdf`.

Repo `tuanbe27/pdf-tools-desktop`, nhánh `main` mới nhất (đã gộp vòng 4 ở `b8e966e`). Làm trên nhánh `ocr-r5-word-pdf`. Mỗi bước một commit, có số đo. Repo private, giữ mọi quyền, không thêm LICENSE mở.

## 1. Bối cảnh từ vòng 4 (đọc `benchmarks/ocr/ROUND-4.md`)

- Chữ PDF Unicode Word, TCVN3, VNI: 32/32 mỗi nhóm, CER 0. Cỡ mẫu nhỏ, cận dưới Wilson khoảng 89%.
- **Bố cục hai cột: 8/56, cả 8 trang đi `ocr-text`** với lý do `BrokenCmap`. PDF này **tạo bằng PyMuPDF**, không phải Word. Nguyên nhân: 6 mục ToUnicode sai định dạng khiến `lopdf` bỏ cả bảng ánh xạ, dù không glyph nào dùng 6 mục đó. Đây là lỗi độ bền của bộ đọc: một vài mục sai không được làm mất cả bảng.
- Trang Unicode r4 xuất từ Word đọc `text-layer` bình thường (32/32). Chưa đo PDF Word có bố cục phức tạp và hai cách xuất.
- Trong `pdf_text.rs`, `TextRoute::merge` cho một glyph `ocr-text` lan ra cả từ, cả dòng; `pdf_route.rs` đưa cả trang sang OCR khi không còn dòng tốt. **Một chỗ ánh xạ hỏng có thể làm mất cả trang chữ đúng.**
- Phát hiện công thức: precision 5/15, recall 5/8 (IoU ≥ 0,5); nhận dạng +M INT8 chuẩn hóa 4/8, 1 lỗi đổi nghĩa (`đ` → `d` ở chỉ số dưới).
- Scan mô phỏng 33/56; lỗi chủ yếu là dấu tiếng Việt (22).
- +M INT8 trên Windows: RAM đỉnh 987 MiB, 448–501 ms/vùng. Trong ngân sách.
- CI chỉ build mặc định, **không biên dịch phần `formula-ort`**.
- Holdout r4 đã dùng xong, từ giờ là **bộ dev**. Hai PDF r4 chỉ lưu cục bộ (Word Unicode, bố cục) vẫn dùng được làm dev trên máy có chúng.

## 2. Mục tiêu vòng 5 (theo thứ tự ưu tiên)

1. Đọc ToUnicode khoan dung: mục sai chỉ làm hỏng đúng mã của nó, phần còn lại của bảng vẫn dùng được.
2. Lỗi ánh xạ cục bộ chỉ ảnh hưởng đúng phần hỏng, không làm mất cả dòng/trang.
3. PDF Word thật (hai cách xuất): trang có lớp chữ dùng được thì không rơi sang OCR. Mục tiêu holdout: ≥ 95% dòng khớp và ≥ 95% trang đúng nguồn trên nhóm Word. Nếu DEV Word đã đạt với bộ đọc hiện tại, mục tiêu này là **xác nhận**, không phải sửa.
4. Phát hiện vùng công thức: recall ≥ 90% là ưu tiên (bỏ sót công thức là mất nội dung âm thầm), precision ≥ 70%.
5. Scan và nhận dạng công thức: chỉ đo lại, không phải mục tiêu chính vòng này.

## 3. Các bước, theo đúng thứ tự

### Bước 0 — Dọn nợ vòng 4
- Sửa đầu `ROUND-4.md`: bỏ "(đang kiểm)" và các câu "CI chưa xác nhận xanh"; ghi CI xanh ở run đã merge. Không sửa số.
- CI: thêm bước build và test với `--features formula-ort` cho `experiments/formula-review` (ORT nạp động nên không cần DLL lúc build; test cần DLL thì bỏ qua có ghi lý do). Không thêm DLL hay model vào CI.

### Bước 1 — Chẩn đoán lỗi `BrokenCmap` trên PDF bố cục r4 (dev) — **đã xong**
Kết luận: mẫu tạo bằng PyMuPDF, 6 mục ToUnicode sai, `lopdf` bỏ cả bảng. Còn thiếu đối chiếu PDFium; bổ sung khi làm bước 1a.

### Bước 1a — DEV Word thật, chưa sửa code
- Soạn bằng Word, hai nhóm font: tự do (Noto, Liberation, DejaVu — PDF được commit) và Windows (Times New Roman, Arial, Calibri, Cambria — chỉ cục bộ, commit nhãn + SHA-256).
- Xuất theo cả hai cách: "Lưu dưới dạng PDF" và "Microsoft Print to PDF". Ghi phiên bản Word, Windows.
- Phủ: hai cột, bảng, bullet/số, ligature, chú thích chân trang, đầu/chân trang, text box, ký hiệu Symbol/Wingdings, công thức OMML đứng riêng và trong dòng.
- Chạy bộ đọc **hiện tại**: dòng khớp, trang đúng nguồn, số glyph rơi OCR, theo font và cách xuất. Đối chiếu PDFium. Ghi vào `benchmarks/ocr/r5-word-dev/`.

### Bước 1b — Ca PyMuPDF thành test hồi quy
- Tạo lại một PDF nhỏ bằng **font tự do** có đúng 6 kiểu mục ToUnicode sai như mẫu r4, commit vào `tests/fixtures/`. Không commit PDF nhúng Arial.
- Bản sao r4 đã sửa 6 mục chỉ dùng để chẩn đoán, **không** dùng để chấm điểm.

### Bước 2 — Dựng và KHÓA holdout r5 trước khi sửa bộ đọc
Làm sau bước 1a và 1b. Nếu DEV Word ở bước 1a đã đạt ≥ 95% với bộ đọc hiện tại, vẫn dựng holdout r5 để xác nhận, rồi dồn trọng tâm sang bước 3, 4 và 5.

`benchmarks/ocr/holdout-r5/`, tài liệu tự soạn, không trùng nội dung bước 1a, mỗi nhóm ≥ 8 trang:
- **Word có thể commit:** soạn bằng Word với font tự do (Noto Serif/Sans, Liberation, DejaVu) để PDF được phép đưa vào git.
- **Word font Windows (chỉ cục bộ):** Times New Roman, Arial, Calibri, Cambria/Cambria Math; commit nhãn + SHA-256, không commit PDF.
- Mỗi nhóm phủ: hai cột, bảng, danh sách có bullet/số, ligature (`fi`, `fl`), chú thích chân trang, đầu/chân trang, text box, ký hiệu Symbol/Wingdings, công thức Equation (OMML) đứng riêng và nằm trong dòng.
- Hai cách xuất: Word "Lưu dưới dạng PDF" và "Microsoft Print to PDF". Ghi phiên bản Word, Windows.
- Nhãn: chữ theo thứ tự đọc, khung và loại từng vùng, nguồn mong đợi, LaTeX từng công thức. Không lấy câu/công thức từ các bộ dev. Commit **trước** mọi sửa đổi ở bước 3.

### Bước 3 — Đọc ToUnicode khoan dung
- Bỏ đúng mục sai, giữ phần còn lại của bảng, ghi cảnh báo. Chỉ glyph dùng mã rơi vào mục sai mới bị đánh dấu hỏng. Nếu `lopdf` không cho làm vậy, tự phân tích stream ToUnicode trong crate; **không vá `lopdf`, không thêm phụ thuộc mới.**
- Nếu bước 1a tìm ra thêm cấu trúc CMap Word không đọc được, sửa đúng các cấu trúc đó; mỗi cấu trúc có test riêng với PDF nhỏ tự tạo trong `tests/fixtures/`. Fixture bước 1b phải qua.
- Ánh xạ ra nhiều ký tự (ligature) phải ra đúng chuỗi; ký tự riêng (PUA, Wingdings) đánh dấu "ký hiệu chưa rõ", không làm hỏng dòng.
- Đo lại trên dev r4 (bố cục + Unicode) và dev r5 bước 1. Không chạm holdout r5.

### Bước 4 — Thu hẹp phạm vi rơi sang OCR
- Đổi cách lan lỗi: glyph hỏng chỉ đánh dấu chính nó. Giữ chữ tốt của dòng; trong màn soát, tô vàng đoạn glyph hỏng kèm lý do.
- Chỉ OCR một vùng khi tỷ lệ glyph hỏng trong vùng vượt một ngưỡng chọn trên **dev**; ghi ngưỡng và lý do chọn. Không đưa cả trang sang OCR chỉ vì một số glyph.
- Ghi trong JSON từng vùng: số glyph tốt/hỏng, nguồn, lý do.

### Bước 5 — Phát hiện vùng công thức
- Phân loại 10 dương tính giả và 3 âm tính giả của r4 Unicode (dev): do font Cambria Math dùng cho biến trong câu, do ký hiệu đơn lẻ, do công thức trong dòng…
- Tách hai loại: công thức đứng riêng (vùng lớn) và ký hiệu/biến trong dòng (giữ trong chữ, không cắt ảnh). Chọn quy tắc trên dev, ưu tiên recall.
- Đo precision/recall trên dev; nhận dạng +M INT8 trên các vùng tìm được, đếm riêng lỗi đổi nghĩa.

### Bước 6 — Tách cột cho trang scan (nếu còn thời gian)
- Trang không có lớp chữ: phát hiện cột bằng chiếu dọc khoảng trắng trước khi OCR, giữ thứ tự đọc. Đo trên dev scan r4. Không đụng luật gợi ý vòng 3.

### Bước 7 — Khóa cấu hình và chạy holdout r5 một lần
Khóa hash EXE, gói model (nếu dùng), tham số, ngưỡng trong một commit, rồi chạy holdout r5 **một lần**.

## 4. Cách đo

| Phần | Chỉ số |
|---|---|
| Lớp chữ Word | Dòng khớp, CER, trang đúng nguồn, thứ tự đọc, tách theo nhóm font và cách xuất |
| Phạm vi rơi OCR | Số glyph/vùng/trang đi `ocr-text`; tỷ lệ chữ đúng bị bỏ đi |
| Ligature, bullet, ký hiệu | Đếm riêng đúng/sai |
| Công thức | Precision/recall phát hiện (IoU ≥ 0,5), tách đứng riêng/trong dòng; khớp token, chuẩn hóa an toàn, lỗi đổi nghĩa |
| Tài nguyên | Thời gian/trang, RAM đỉnh EXE cha (tuyệt đối) và tiến trình con |

Wilson 95% cho mỗi nhóm, không gộp nhóm. Báo cả cấu hình bị loại.

## 5. Ràng buộc

- Offline. Không API OCR/LLM cloud, không OpenCode. Không tự tải model/DLL.
- Không sửa tay dự đoán, không chọn ngưỡng hay viết quy tắc theo holdout r5.
- Không commit EXE, ZIP, ONNX, DLL, traineddata, font Windows, PDF có nhúng font Windows, tài liệu hay dữ liệu học sinh thật.
- Không đổi mặc định EXE và app Gọn PDF 0.1. Giữ ngân sách RAM/thời gian và ngoại lệ DLL ORT đã duyệt ở vòng 4.

## 6. Bàn giao

- PR `ocr-r5-word-pdf` → `main`, không tự merge. CI Windows xanh, có bước `formula-ort`.
- `benchmarks/ocr/ROUND-5.md`: chẩn đoán, bảng dev cho mọi cấu hình (kể cả bị loại), holdout r5 một lần với Wilson 95%, nhóm lỗi, tài nguyên, máy và phiên bản Word/Windows.
- `evidence/` chấm lại được bằng một lệnh; cập nhật `CHANGELOG.md`.
- Trả lời bằng tiếng Việt: đạt/chưa đạt từng mục tiêu, số chính, việc chưa làm và lý do, đề xuất vòng 6.

**Dừng lại và hỏi** nếu: bước 1a cho thấy lỗi nằm ở chính PDF Word xuất ra chứ không ở bộ đọc; cần thay `lopdf` bằng PDFium làm bộ đọc chính; cần nới ngân sách; hoặc muốn bỏ một bước.

---

## Prompt dán cho GPT

```text
Bạn tiếp tục dự án Gọn PDF trong repo GitHub riêng tuanbe27/pdf-tools-desktop, nhánh main mới nhất (đã gộp vòng 4).

ĐỌC TRƯỚC và coi là ràng buộc bắt buộc:
1. AGENTS.md
2. docs/phieu-gpt-vong-5.md (phiếu việc này: bối cảnh, mục tiêu, bước 0–7, cách đo, ràng buộc, bàn giao)
3. benchmarks/ocr/ROUND-4.md và .claude/skills/ocr-benchmark/SKILL.md

TRỌNG TÂM VÒNG 5 (đã đính chính, xem đầu phiếu): mẫu bố cục r4 là PyMuPDF, không phải Word; 6 mục ToUnicode sai làm lopdf bỏ cả bảng. Đọc ToUnicode khoan dung theo từng mục, thu hẹp để glyph hỏng chỉ ảnh hưởng chính nó, và đo PDF Word thật theo hai cách xuất trước khi kết luận Word có lỗi hay không. Sau đó cải thiện phát hiện vùng công thức (ưu tiên recall).

Bước 0 và bước 1 đã commit trên nhánh ocr-r5-word-pdf; làm tiếp trên nhánh đó theo thứ tự 1a → 1b → 2 → 3 → 4 → 5 → 6 → 7, mỗi bước một commit. Bước 1a chỉ đo, chưa sửa code. Holdout r5 phải được commit (nhãn + SHA-256) ở bước 2, TRƯỚC khi sửa bộ đọc, và chỉ chạy một lần ở bước 7. Holdout r4 nay là bộ dev.

CẤM: gọi mạng/API cloud/OpenCode; sửa tay dự đoán; chọn ngưỡng hay viết quy tắc theo holdout r5; commit EXE, ZIP, ONNX, DLL, traineddata, font Windows, PDF nhúng font Windows, tài liệu hay dữ liệu học sinh thật. Không đổi mặc định EXE và app Gọn PDF 0.1.

BÀN GIAO: PR ocr-r5-word-pdf → main, không tự merge, CI Windows xanh kể cả bước --features formula-ort; benchmarks/ocr/ROUND-5.md có chẩn đoán, bảng dev (kể cả cấu hình bị loại), holdout r5 một lần với Wilson 95%, tách theo font và cách xuất PDF; evidence/ chấm lại được.

Trả lời tôi bằng tiếng Việt: đạt/chưa đạt từng mục tiêu, số chính, việc chưa làm và lý do, đề xuất vòng 6. Nói thẳng nếu chưa đạt.

Dừng lại và hỏi tôi nếu: bước 1a cho thấy lỗi nằm ở chính PDF Word chứ không ở bộ đọc; cần thay lopdf bằng PDFium làm bộ đọc chính; cần nới ngân sách; hoặc muốn bỏ một bước.
```
