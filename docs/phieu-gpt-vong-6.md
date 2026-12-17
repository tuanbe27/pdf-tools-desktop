# Phiếu việc vòng 6: công thức không được sai nghĩa mà không ai biết

Repo `tuanbe27/pdf-tools-desktop`, nhánh `main` mới nhất (đã gộp vòng 5 ở `570b5d0`). Làm trên nhánh `ocr-r6-formula-check`. Mỗi bước một commit, có số đo. Repo private, giữ mọi quyền, không thêm LICENSE mở.

## 1. Bối cảnh từ vòng 5 (đọc `benchmarks/ocr/ROUND-5.md`)

- Lớp chữ PDF Word: 52/53 dòng mỗi tệp, 8/8 trang giữ lớp chữ ở cả "Lưu dưới dạng PDF" và "Microsoft Print to PDF". Nhóm Times New Roman 16/17 (94,1%), dưới mục tiêu 95%.
- Phát hiện vùng công thức: precision và recall 8/8.
- Nhận dạng +M INT8: 4/8 mỗi tệp. **Cả 4 ca sai đều chèn số `1` trước phân số trong dòng** (`\frac{8}{21}` → `1\frac{8}{21}`), tức thành hỗn số. Lỗi này đổi nghĩa mà trông vẫn hợp lý, rất dễ lọt qua khi soát.
- Holdout r5 là **một tài liệu xuất theo bốn cách**, nên 4 dòng kết quả không độc lập. Cỡ mẫu thật: 53 dòng chữ, 8 công thức.
- Với "Lưu dưới dạng PDF", mọi chữ số của công thức đã có sẵn trong lớp chữ. Với Print to PDF, một số glyph công thức mất ánh xạ.
- Holdout r5 đã dùng xong, từ giờ là **bộ dev**.

## 2. Mục tiêu vòng 6 (theo thứ tự ưu tiên)

1. **Không có lỗi đổi nghĩa nào lọt qua mà không bị cảnh báo.** Chỉ số chính: số lỗi đổi nghĩa *không được cảnh báo* trên holdout r6. Mục tiêu: 0.
2. Báo nhầm thấp: trong các công thức đúng, tỷ lệ bị cảnh báo ≤ 10%.
3. Công thức "Lưu dưới dạng PDF": ≥ 90% đúng sau chuẩn hóa an toàn. Print to PDF báo riêng, không gộp.
4. Chữ Times New Roman ≥ 95% dòng khớp.

## 3. Các bước, theo đúng thứ tự

### Bước 0 — Dọn nợ vòng 5
- Ghi rõ ở đầu `ROUND-5.md`: bốn dòng là một tài liệu × bốn cách xuất, không phải bốn phép đo độc lập; ghi cỡ mẫu thật.
- Cho bộ chấm đọc tệp rà nghĩa (`meaning-review.json`) và in tổng số lỗi đổi nghĩa đã xác nhận, thay vì để "chưa xác định".

### Bước 1 — Chẩn đoán lỗi chèn `1` trên dev r5, chưa sửa code
- Mở từng ảnh cắt của 4 ca sai: bên trái phân số có gì (mép glyph liền kề, ngoặc, dấu `=`, vạch phân số kéo dài, khoảng trắng quá hẹp)?
- Thử cắt lại bằng tay ở vài mức lề trên **dev** để biết lỗi do ảnh cắt hay do model. Ghi vào `benchmarks/ocr/r6-dev/DIAGNOSIS.md`.

### Bước 2 — Dựng và KHÓA holdout r6 trước mọi sửa đổi
`benchmarks/ocr/holdout-r6/`, tài liệu tự soạn bằng Word, cả hai cách xuất:
- **Ít nhất 3 tài liệu có nội dung khác nhau**, không phải một tài liệu xuất nhiều lần. Báo kết quả theo từng tài liệu.
- ≥ 24 công thức mỗi tài liệu, cả đứng riêng lẫn trong dòng: phân số, phân số lồng, mũ/chỉ số, căn, chữ Hy Lạp, vectơ, dấu âm, số thập phân kiểu Việt.
- **Bắt buộc có hỗn số thật** (ví dụ `2\frac{1}{3}`) và số đứng ngay trước phân số. Nếu không, một bộ kiểm chỉ cần "luôn cảnh báo số trước phân số" cũng đạt điểm giả.
- Font thân bài gồm Times New Roman, Arial, Calibri và một font tự do. Font Windows và PDF nhúng font Windows chỉ lưu cục bộ, commit nhãn + SHA-256.
- Không trùng nội dung với các bộ dev. Commit **trước** bước 3.

### Bước 3 — Kiểm chéo kết quả +M với lớp chữ
- Khi mọi glyph trong vùng công thức đều có ánh xạ: lấy tập ký tự (chữ số, chữ cái, toán tử, chữ Hy Lạp) từ lớp chữ của vùng; lấy tập ký tự tương ứng từ LaTeX của +M (đổi `\alpha` → α, bỏ lệnh trình bày).
- Ký tự +M có mà lớp chữ không có, hoặc lớp chữ có mà +M thiếu: **cảnh báo** trong màn soát, tô đoạn lệch, ghi lý do. **Không tự xóa hay sửa** kết quả.
- Vùng thiếu ánh xạ (Print to PDF): không kiểm chéo được, ghi rõ "chưa kiểm chéo" trong màn soát.
- Đo trên dev: tỷ lệ lỗi đổi nghĩa bị bắt, tỷ lệ báo nhầm trên công thức đúng.

### Bước 4 — Dựng công thức đơn giản trực tiếp từ lớp chữ
- Chỉ cho các cấu trúc: phân số (tử, vạch, mẫu), phân số lồng một cấp, mũ, chỉ số. Vạch phân số trong PDF Word thường là **đường vẽ** (path), không phải glyph: đọc lệnh vẽ đường ngang trong content stream.
- Dựng LaTeX từ vị trí và cỡ glyph. Chỉ dùng kết quả này khi **mọi** glyph có ánh xạ và cấu trúc được nhận ra trọn vẹn; ngược lại bỏ qua, không dựng một phần.
- Khi có cả kết quả dựng lại và +M: giống nhau thì nhận; khác nhau thì cảnh báo, hiện cả hai trong màn soát.
- Không viết bộ dàn trang toán học đầy đủ. Cấu trúc khác (căn, tích phân, ma trận, hệ phương trình) vẫn đi +M.

### Bước 5 — Cắt ảnh công thức trong dòng chính xác hơn
- Cắt theo mép glyph và đường vẽ của vùng công thức, loại glyph chữ liền kề. Chọn lề trên **dev**, ghi lý do.
- Đo lại +M trên dev trước và sau. Giữ cả cấu hình bị loại.

### Bước 6 — Times New Roman
- Chẩn đoán dòng sai trong nhóm Times New Roman của dev r5, sửa nếu là lỗi bộ đọc. Có test riêng.

### Bước 7 — Khóa cấu hình và chạy holdout r6 một lần
Khóa hash EXE, gói model, tham số, ngưỡng trong một commit, rồi chạy holdout r6 **một lần**. Rà nghĩa từng công thức sai và ghi vào tệp rà nghĩa riêng.

## 4. Cách đo

| Phần | Chỉ số |
|---|---|
| An toàn | Lỗi đổi nghĩa đã xác nhận, chia hai loại: **có** cảnh báo / **không** cảnh báo |
| Báo nhầm | Số công thức đúng bị cảnh báo / tổng công thức đúng |
| Công thức | Khớp token, chuẩn hóa an toàn; tách đứng riêng/trong dòng; tách nguồn (dựng lại, +M, cả hai đồng ý) |
| Chữ | Dòng khớp, CER, trang giữ lớp chữ, theo font |
| Tài nguyên | Thời gian/trang, RAM đỉnh EXE cha và tiến trình +M |

Báo theo từng tài liệu × cách xuất; Wilson 95%; không gộp nhóm. Ghi cả cấu hình bị loại.

## 5. Ràng buộc

- Offline. Không API OCR/LLM cloud, không OpenCode. Không tự tải model/DLL.
- Không sửa tay dự đoán. Không chọn ngưỡng, lề hay quy tắc theo holdout r6.
- Cảnh báo không bao giờ tự sửa nội dung; người soát quyết định.
- Không commit EXE, ZIP, ONNX, DLL, traineddata, font Windows, PDF nhúng font Windows, tài liệu hay dữ liệu học sinh thật.
- Không đổi mặc định EXE và app Gọn PDF 0.1. Giữ ngân sách RAM/thời gian đã duyệt.
- Không viết lại lịch sử commit (rebase/amend) sau khi đã commit holdout; nếu cần sửa thì thêm commit mới.

## 6. Bàn giao

- PR `ocr-r6-formula-check` → `main`, không tự merge. CI Windows xanh, kể cả `formula-ort`.
- `benchmarks/ocr/ROUND-6.md`: chẩn đoán, bảng dev cho mọi cấu hình (kể cả bị loại), holdout r6 một lần, số lỗi đổi nghĩa có/không cảnh báo, báo nhầm, theo tài liệu × cách xuất.
- `evidence/` chấm lại được bằng một lệnh; cập nhật `CHANGELOG.md`.
- Trả lời bằng tiếng Việt: đạt/chưa đạt từng mục tiêu, số chính, việc chưa làm và lý do, đề xuất vòng 7.

**Dừng lại và hỏi** nếu: bước 1 cho thấy lỗi nằm ở model chứ không ở ảnh cắt và không có cách kiểm chéo; bước 4 đòi viết bộ dàn trang toán đầy đủ; cần thay `lopdf` bằng PDFium làm bộ đọc chính; cần nới ngân sách; hoặc muốn bỏ một bước.

---

## Prompt dán cho GPT

```text
Bạn tiếp tục dự án Gọn PDF trong repo GitHub riêng tuanbe27/pdf-tools-desktop, nhánh main mới nhất (đã gộp vòng 5).

ĐỌC TRƯỚC và coi là ràng buộc bắt buộc:
1. AGENTS.md
2. docs/phieu-gpt-vong-6.md (phiếu việc này: bối cảnh, mục tiêu, bước 0–7, cách đo, ràng buộc, bàn giao)
3. benchmarks/ocr/ROUND-5.md và .claude/skills/ocr-benchmark/SKILL.md

TRỌNG TÂM VÒNG 6: ở vòng 5, cả 4 công thức sai đều chèn số 1 trước phân số (thành hỗn số), một lỗi đổi nghĩa trông vẫn hợp lý. Mục tiêu số một là không có lỗi đổi nghĩa nào lọt qua mà không bị cảnh báo. Cách làm: chẩn đoán trước; kiểm chéo ký tự của +M với lớp chữ PDF; dựng phân số/mũ/chỉ số trực tiếp từ vị trí glyph khi mọi glyph có ánh xạ; cắt ảnh công thức trong dòng chính xác hơn. Cảnh báo không bao giờ tự sửa nội dung.

LÀM ĐÚNG THỨ TỰ bước 0 → 7, mỗi bước một commit trên nhánh ocr-r6-formula-check. Bước 1 chỉ chẩn đoán, chưa sửa code. Holdout r6 (ít nhất 3 tài liệu nội dung khác nhau, có hỗn số thật, cả hai cách xuất) phải commit nhãn + SHA-256 ở bước 2, TRƯỚC mọi sửa đổi, và chỉ chạy một lần ở bước 7. Holdout r5 nay là bộ dev. Không rebase hay amend sau khi đã commit holdout.

CẤM: gọi mạng/API cloud/OpenCode; sửa tay dự đoán; chọn ngưỡng, lề hay quy tắc theo holdout r6; tự sửa nội dung khi cảnh báo; commit EXE, ZIP, ONNX, DLL, traineddata, font Windows, PDF nhúng font Windows, tài liệu hay dữ liệu học sinh thật. Không đổi mặc định EXE và app Gọn PDF 0.1.

BÀN GIAO: PR ocr-r6-formula-check → main, không tự merge, CI Windows xanh kể cả formula-ort; benchmarks/ocr/ROUND-6.md có chẩn đoán, bảng dev (kể cả cấu hình bị loại), holdout r6 một lần với số lỗi đổi nghĩa có/không cảnh báo, tỷ lệ báo nhầm, Wilson 95%, theo từng tài liệu × cách xuất; evidence/ chấm lại được.

Trả lời tôi bằng tiếng Việt: đạt/chưa đạt từng mục tiêu, số chính, việc chưa làm và lý do, đề xuất vòng 7. Nói thẳng nếu chưa đạt.

Dừng lại và hỏi tôi nếu: lỗi nằm ở model và không kiểm chéo được; bước dựng công thức đòi bộ dàn trang toán đầy đủ; cần thay lopdf bằng PDFium; cần nới ngân sách; hoặc muốn bỏ một bước.
```
