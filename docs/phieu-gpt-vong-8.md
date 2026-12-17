# Phiếu việc vòng 8: công thức MathType

Repo `tuanbe27/pdf-tools-desktop`, nhánh `main` mới nhất (đã gộp vòng 7 ở `3ec4e81`). Làm trên nhánh `ocr-r8-mathtype`. Mỗi bước một commit, có số đo. Repo private, giữ mọi quyền, không thêm LICENSE mở. Không rebase hay amend sau khi đã commit holdout.

## 1. Vì sao có vòng này

- Vòng 4–7 chỉ đo công thức **Equation của Word**. Ở trường của Tuấn, giáo viên chủ yếu soạn công thức bằng **MathType**. Dự án chưa từng đo loại này, nên số của vòng 7 không dùng để đoán được.
- Trong Word, mỗi công thức MathType là một đối tượng nhúng, kèm một ảnh xem trước dạng vector. Khi lưu sang PDF, Word vẽ ảnh xem trước đó bằng font riêng của MathType (MT Extra, Symbol…). Lớp chữ PDF có thể đúng, có thể mất ánh xạ (giống bản Print ở vòng 7, nơi 87,5% công thức phải soát tay), hoặc chỉ còn nét vẽ. **Chưa biết trường hợp nào đúng**: bước 2 phải đo.
- Kết quả vòng 7 (`benchmarks/ocr/ROUND-7.md`): 0 công thức sai nghĩa ở "Đã xác nhận"; gánh nặng soát 54–58% ở bản Lưu, 87,5% ở bản Print; chữ 16/16.
- Holdout r7 đã dùng xong, từ giờ là **bộ dev**. Ba trạng thái soát và khóa so ảnh của vòng 7 **giữ nguyên**.

## 2. Ai làm gì

GPT không tự soạn được tài liệu MathType nếu máy không có MathType có giấy phép. Vì vậy:

- **GPT** viết **bản đặc tả nội dung**: danh sách công thức kèm nhãn LaTeX, đoạn văn xung quanh, vị trí (trong dòng hay đứng riêng).
- **Tuấn** soạn tài liệu Word theo đặc tả bằng MathType trên máy có giấy phép, rồi xuất PDF. Có thể dán mã TeX vào MathType cho nhanh, nhưng phải mở lại xem công thức đã thành đối tượng MathType chưa.
- **GPT** dựng ảnh từng trang, cắt từng công thức, và lập bảng đối chiếu nhãn với ảnh để **Tuấn duyệt bằng mắt** trước khi khóa. Nhãn sai so với ảnh thì sửa nhãn **trước khi chạy bất cứ thứ gì** trên tài liệu đó, và ghi lại.
- Nếu máy GPT có MathType có giấy phép và tự động hóa được mà không cần mạng, GPT có thể tự soạn, nhưng phải hỏi Tuấn trước.

## 3. Mục tiêu (theo thứ tự ưu tiên)

1. **Không có công thức sai nghĩa nào ở trạng thái "Đã xác nhận"** trên tài liệu MathType. Chỉ số chính, mục tiêu 0.
2. **Biết lớp chữ PDF của MathType dùng được đến đâu**: tỷ lệ công thức có đủ ánh xạ, theo cách xuất và theo phiên bản MathType.
3. **Gánh nặng soát** trên MathType, theo từng tài liệu × cách xuất. Không đặt mục tiêu trước; báo số và so với Equation ở vòng 7.
4. Chữ thường trong tài liệu MathType ≥ 95% dòng khớp. Không để font MathType làm hỏng các dòng chữ xung quanh.

## 4. Các bước, theo đúng thứ tự

### Bước 0 — Sửa thông báo giấy phép khi đóng gói
`experiments/formula-review/package-experiment.ps1` gọi `cargo tree` **không có** `--features formula-ort`, nên bản build có công thức có thể thiếu giấy phép của `ort` và các phụ thuộc. Sửa để lấy đủ phụ thuộc theo đúng feature của EXE được đóng gói. Kiểm bằng một lần đóng gói thử và so danh sách crate. Không đóng gói model hay DLL vào ZIP.

### Bước 1 — Bộ dev MathType
- Đặc tả `benchmarks/ocr/r8-dev/SPEC.md`: 2 tài liệu, mỗi tài liệu ≥ 24 công thức, có phân số, mũ, căn, chỉ số, vectơ, Δ, Ω, µ, đơn vị Vật lý, dấu phẩy thập phân, và các cặp đối chứng cấu trúc của vòng 7. Nội dung tự viết, không chép từ sách hay đề.
- Tuấn soạn và xuất cả **Lưu dưới dạng PDF** và **Microsoft Print to PDF**.
- Ghi phiên bản Word, phiên bản MathType và cách chèn (Insert Equation, dán TeX, hay kiểu hiển thị inline/display).

### Bước 2 — Chẩn đoán trên dev, chưa sửa code
Ghi vào `benchmarks/ocr/r8-dev/DIAGNOSIS.md`:
- Font nào xuất hiện trong PDF, font nào được nhúng, có ToUnicode không. Mỗi ký hiệu (Δ, √, vạch phân số, mũi tên vectơ, dấu ×, ·, ±, ngoặc lớn) ra ký tự gì trong lớp chữ.
- Công thức là chữ, nét vẽ, hay ảnh. Vạch phân số và dấu căn là đường kẻ hay ký tự.
- Bộ định tuyến hiện tại xếp vùng MathType vào loại nào, kiểm chéo cho trạng thái gì, và **có ca nào bị "Đã xác nhận" sai không**.
- Gánh nặng soát hiện tại. Đây là số "trước" cho mọi bước sau.

**Dừng lại và hỏi Tuấn** nếu: quá nửa số công thức không có lớp chữ dùng được (khi đó cần quyết định có làm đường chỉ đọc ảnh không), hoặc thấy bất kỳ công thức sai nghĩa nào ở "Đã xác nhận".

### Bước 3 — Dựng và KHÓA holdout r8 trước mọi sửa đổi
- `benchmarks/ocr/holdout-r8/`: ≥ 3 tài liệu MathType nội dung khác dev, cả hai cách xuất, cùng loại cặp đối chứng.
- Nếu được, thêm một tài liệu **trộn** Equation và MathType trong cùng tệp. Báo hai nhóm riêng.
- Tuấn soạn theo đặc tả, duyệt nhãn với ảnh như mục 2, rồi commit nhãn + SHA-256 PDF **trước** bước 4.

### Bước 4 — Ánh xạ ký hiệu font MathType (chỉ khi bước 2 cho thấy cần)
- Thêm bảng ánh xạ mã glyph → Unicode cho các font MathType quan sát được, chỉ cho mã đã thấy trong dev. Mỗi mã có test.
- Mã chưa biết giữ là "thiếu ánh xạ", không đoán.
- Chỉ dùng bảng khi PDF báo đúng tên font. Không áp cho font khác trùng mã.
- Không chép hay đóng gói tệp font MathType. Bảng mã là dữ kiện quan sát, ghi nguồn là PDF dev tự soạn.

### Bước 5 — Bộ dựng và kiểm chéo cho MathType
- Bộ dựng chỉ dựng khi mọi glyph có ánh xạ và hình dạng nằm trong nhóm đã hỗ trợ. Nếu MathType vẽ vạch phân số, căn hay ngoặc lớn khác Equation, thêm nhận dạng có test đối chứng cặp.
- Nếu lớp chữ không dùng được, vùng phải đi đường đọc ảnh bằng +M và ở trạng thái **"Bắt buộc so ảnh"**, không bao giờ "Đã xác nhận".
- Đo gánh nặng soát và lỗi ở "Đã xác nhận" trước và sau trên dev.

### Bước 6 — Không hồi quy
Chạy lại dev r6 và r7 (Equation), bộ hồi quy chữ và `--scan` các vòng trước. Không được đổi trạng thái của bất kỳ công thức Equation nào sang "Đã xác nhận" sai. Mọi thay đổi số phải giải thích.

### Bước 7 — Khóa cấu hình và chạy holdout r8 một lần
Khóa hash EXE, gói model, tham số, bảng ánh xạ trong một commit, rồi chạy holdout r8 **một lần**. Rà nghĩa từng công thức và ghi vào tệp rà nghĩa riêng.

## 5. Cách đo

| Phần | Chỉ số |
|---|---|
| An toàn | Công thức sai nghĩa theo trạng thái: Đã xác nhận / Bắt buộc so ảnh / Lệch. Mục tiêu: 0 ở "Đã xác nhận" |
| Lớp chữ MathType | Công thức đủ ánh xạ / tổng; ký hiệu thiếu ánh xạ theo loại |
| Gánh nặng soát | Số công thức không ở "Đã xác nhận" / tổng, theo tài liệu × cách xuất, tách MathType và Equation |
| Báo nhầm | Công thức đúng ở "Lệch" / tổng công thức đúng |
| Cặp đối chứng | Mỗi cặp: cả hai vế đúng trạng thái hay không |
| Chữ | Dòng khớp, CER, theo font |
| Tài nguyên | Thời gian/trang, RAM đỉnh EXE cha và tiến trình +M |

Wilson 95% mỗi nhóm. Không gộp tài liệu, cách xuất, hay MathType với Equation. Ghi cả cấu hình bị loại. Ghi phiên bản Word và MathType trong mọi bảng.

## 6. Ràng buộc

- Offline. Không API OCR/LLM cloud, không OpenCode. Không tự tải model, DLL, hay MathType.
- **Không commit** PDF hay `.docx` có công thức MathType: PDF có thể nhúng font MathType là font thương mại, và `.docx` chứa đối tượng MathType. Chỉ commit đặc tả, nhãn, SHA-256 và bảng mã. Tài liệu lưu trong `private-inputs/` hoặc thư mục cục bộ đã ignore.
- Không đề thật, không dữ liệu học sinh, kể cả đề Tuấn xin từ trường. Đề thật chỉ dùng cho buổi thử theo `docs/thu-voi-giao-vien.md`, không phải trong vòng này.
- Không sửa tay dự đoán. Không chọn ngưỡng, bảng mã hay quy tắc theo holdout r8.
- Không trạng thái nào tự sửa nội dung. Giữ nguyên khóa so ảnh.
- Không commit EXE, ZIP, ONNX, DLL, traineddata, font.
- Không đổi mặc định EXE và app Gọn PDF 0.1. Giữ ngân sách RAM/thời gian đã duyệt.

## 7. Bàn giao

- PR `ocr-r8-mathtype` → `main`, không tự merge. CI Windows xanh, kể cả `formula-ort`.
- `benchmarks/ocr/ROUND-8.md`: chẩn đoán lớp chữ MathType, bảng dev cho mọi cấu hình (kể cả bị loại), holdout r8 một lần với bảng an toàn theo trạng thái, gánh nặng soát MathType so với Equation, báo nhầm, cặp đối chứng, chữ, tài nguyên.
- `evidence/` chấm lại được bằng một lệnh. Cập nhật `CHANGELOG.md` và `PORTABLE.md` (khuyến nghị khi đề dùng MathType).
- Trả lời bằng tiếng Việt: đạt/chưa đạt từng mục tiêu, số chính, lớp chữ MathType dùng được đến đâu, việc chưa làm và lý do, đề xuất vòng 9.

**Dừng lại và hỏi** nếu: máy không có MathType mà Tuấn chưa gửi tài liệu; bước 2 gặp một trong hai điều kiện dừng; cần nới ngân sách; hoặc muốn bỏ một bước.

---

## Prompt dán cho GPT

```text
Bạn tiếp tục dự án Gọn PDF trong repo GitHub riêng tuanbe27/pdf-tools-desktop, nhánh main mới nhất (đã gộp vòng 7).

ĐỌC TRƯỚC và coi là ràng buộc bắt buộc:
1. AGENTS.md
2. docs/phieu-gpt-vong-8.md (phiếu việc này: lý do, phân công, mục tiêu, bước 0–7, cách đo, ràng buộc, bàn giao)
3. benchmarks/ocr/ROUND-7.md và .claude/skills/ocr-benchmark/SKILL.md

TRỌNG TÂM VÒNG 8: giáo viên ở trường của tôi chủ yếu soạn công thức bằng MathType, còn vòng 4–7 chỉ đo Equation của Word. Đo xem lớp chữ PDF của công thức MathType dùng được đến đâu, giữ 0 công thức sai nghĩa ở "Đã xác nhận", và đo gánh nặng soát trên MathType. Giữ nguyên ba trạng thái soát và khóa so ảnh của vòng 7.

PHÂN CÔNG: bạn viết đặc tả nội dung (công thức + nhãn LaTeX); tôi soạn tài liệu bằng MathType trên máy có giấy phép và xuất PDF; bạn cắt ảnh từng công thức và lập bảng để tôi duyệt nhãn trước khi khóa. Không tự cài hay tải MathType.

LÀM ĐÚNG THỨ TỰ bước 0 → 7, mỗi bước một commit trên nhánh ocr-r8-mathtype. Bước 0 sửa thông báo giấy phép khi đóng gói bản có formula-ort. Bước 2 chỉ chẩn đoán, chưa sửa code. Holdout r8 (≥ 3 tài liệu MathType khác dev, cả hai cách xuất, có cặp đối chứng) phải commit nhãn + SHA-256 ở bước 3, TRƯỚC mọi sửa đổi, và chỉ chạy một lần ở bước 7. Holdout r7 nay là bộ dev. Không rebase hay amend sau khi đã commit holdout.

CẤM: gọi mạng/API cloud/OpenCode; commit PDF hay .docx có công thức MathType (chỉ commit đặc tả, nhãn, SHA-256, bảng mã); dùng đề thật hay dữ liệu học sinh; đoán ánh xạ cho mã glyph chưa thấy; sửa tay dự đoán; chọn ngưỡng, bảng mã hay quy tắc theo holdout r8; tự sửa nội dung; commit EXE, ZIP, ONNX, DLL, traineddata, font. Không đổi mặc định EXE và app Gọn PDF 0.1.

BÀN GIAO: PR ocr-r8-mathtype → main, không tự merge, CI Windows xanh kể cả formula-ort; benchmarks/ocr/ROUND-8.md có chẩn đoán lớp chữ MathType, bảng dev (kể cả cấu hình bị loại), holdout r8 một lần với bảng an toàn theo trạng thái, gánh nặng soát MathType so với Equation, Wilson 95%, theo từng tài liệu × cách xuất, ghi phiên bản Word và MathType; evidence/ chấm lại được.

Trả lời tôi bằng tiếng Việt: đạt/chưa đạt từng mục tiêu, số chính, lớp chữ MathType dùng được đến đâu, việc chưa làm và lý do, đề xuất vòng 9. Nói thẳng nếu chưa đạt.

Dừng lại và hỏi tôi nếu: chưa có tài liệu MathType từ tôi; quá nửa số công thức MathType trên dev không có lớp chữ dùng được; thấy công thức sai nghĩa ở "Đã xác nhận"; cần nới ngân sách; hoặc muốn bỏ một bước.
```
