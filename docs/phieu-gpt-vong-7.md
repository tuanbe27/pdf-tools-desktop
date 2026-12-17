# Phiếu việc vòng 7: chưa xác nhận được cấu trúc thì bắt buộc so ảnh

Repo `tuanbe27/pdf-tools-desktop`, nhánh `main` mới nhất (đã gộp vòng 6 ở `c46527a`). Làm trên nhánh `ocr-r7-review-states`. Mỗi bước một commit, có số đo. Repo private, giữ mọi quyền, không thêm LICENSE mở. Không rebase hay amend sau khi đã commit holdout.

## 1. Bối cảnh từ vòng 6 (đọc `benchmarks/ocr/ROUND-6.md`)

- **Lỗi lọt:** ở cả ba bản "Lưu dưới dạng PDF", `(59/67)^2` thành `59^2/67`. Tập ký tự không đổi nên kiểm chéo trả `characters_match`, `warning:false`; bộ dựng (`formula_geometry.rs`) bỏ qua vì hình dạng phức hợp. Lời nhắc "chưa xác nhận cấu trúc" có hiện nhưng không chặn duyệt.
- **Báo nhầm** trên công thức đúng ở bản Lưu: 6/19, 5/20, 3/18, vượt mục tiêu 10%. Phần lớn do ngoặc nhóm và chữ đậm.
- **Print to PDF:** 16/24 công thức "chưa kiểm chéo". Bộ dựng **bỏ mất phần mũ** khi glyph mũ thiếu ánh xạ (dựng từ glyph còn lại thay vì từ chối). Hai mảnh dự đoán (ví dụ `^{59}`) không ghép được vào vùng nào và không có cảnh báo.
- **Chữ:** 14/16 dòng mỗi tệp (87,5%), CER 33/218–33/240; cả hai dòng sai do chữ "So sánh" bị gộp với biến vectơ trong dòng. Times New Roman 3/4.
- Bộ dựng khớp 13–14/24 ở bản Lưu, 2/24 ở bản Print.
- Tài nguyên trong ngân sách: tiến trình +M khoảng 987 MiB, khoảng 430 ms/vùng sau nạp.
- Holdout r6 đã dùng xong, từ giờ là **bộ dev**.

## 2. Mục tiêu vòng 7 (theo thứ tự ưu tiên)

1. **Không có công thức sai nghĩa nào ở trạng thái "Đã xác nhận".** Chỉ số chính, mục tiêu 0.
2. **Gánh nặng soát** (tỷ lệ công thức không ở trạng thái "Đã xác nhận") được đo và báo theo từng tài liệu × cách xuất. Mục tiêu mềm cho bản Lưu: ≤ 40%. Bản Print chỉ báo số.
3. Báo nhầm (công thức đúng mà ở trạng thái "Lệch") ≤ 10%.
4. Chữ ≥ 95% dòng khớp, kể cả trang có biến vectơ trong dòng; Times New Roman báo riêng.

## 3. Ba trạng thái soát công thức

Thay cho cờ `warning` đơn lẻ. Mỗi vùng công thức nhận đúng một trạng thái, ghi trong JSON và hiện rõ trong `review.html`:

| Trạng thái | Khi nào (theo `formula_check.rs`) | Màn soát |
|---|---|---|
| **Đã xác nhận** | `structures_match`: bộ dựng từ lớp chữ và +M cho cùng cấu trúc, mọi glyph trong vùng có ánh xạ | Hiện ảnh; được duyệt trực tiếp |
| **Bắt buộc so ảnh** | Mọi trường hợp còn lại không lệch: `characters_match`, `unchecked`, `reconstructed`, `plusm`, `no_prediction`, mảnh không ghép được | Nút duyệt **khóa** cho tới khi người soát mở ảnh phóng to và tích "Đã so với ảnh". Lưu dấu này trong bản nháp |
| **Lệch** | `mismatch`, `structure_mismatch` | Cảnh báo đỏ, tô đoạn lệch, hiện cả hai bản; nút duyệt khóa như trên |

Không có trạng thái nào tự sửa nội dung. Sửa tay sau khi duyệt thì bỏ dấu duyệt và dấu "Đã so với ảnh" của vùng đó.

## 4. Các bước, theo đúng thứ tự

### Bước 0 — Dọn nợ vòng 6
- Ghi ở đầu `ROUND-6.md` một câu: ca `(59/67)^2` mang trạng thái "tập ký tự khớp" và không bị chặn duyệt. Không sửa số.

### Bước 1 — Chẩn đoán trên dev r6, chưa sửa code
- Lỗi gộp "So sánh" với biến vectơ: glyph nào, khoảng cách nào, bước tách từ/dòng nào gây gộp.
- Bộ dựng bỏ mũ ở bản Print: xác nhận rằng glyph thiếu ánh xạ bị loại khỏi danh sách trước khi dựng.
- Mảnh dự đoán không ghép: vì sao vùng bị tách.
- Phân loại toàn bộ báo nhầm ở bản Lưu theo nguyên nhân. Ghi vào `benchmarks/ocr/r7-dev/DIAGNOSIS.md`.

### Bước 2 — Dựng và KHÓA holdout r7 trước mọi sửa đổi
`benchmarks/ocr/holdout-r7/`, Word, cả hai cách xuất, **≥ 3 tài liệu nội dung khác nhau**, ≥ 24 công thức mỗi tài liệu. Bắt buộc có **cặp đối chứng** trong cùng tài liệu:
- `(a/b)^n` và `a^n/b`; `-a^2` và `(-a)^2`; `\sqrt{a+b}` và `\sqrt{a}+b`; `a_{n+1}` và `a_n+1`; hỗn số thật và số đứng trước phân số.
- Biến vectơ, chỉ số, chữ Hy Lạp đứng sát chữ thường trong câu.
- Dấu phẩy thập phân kiểu Việt.
- Thân bài Times New Roman ít nhất một tài liệu; font Windows và PDF nhúng font Windows chỉ lưu cục bộ, commit nhãn + SHA-256.
Không trùng nội dung các bộ dev. Commit **trước** bước 3.

### Bước 3 — Ba trạng thái soát
- Cài đặt bảng mục 3 trong `formula_check.rs` và `review.html`. Thêm trạng thái cho mảnh dự đoán không ghép được.
- Smoke test Chrome offline: nút duyệt khóa ở "Bắt buộc so ảnh" và "Lệch" cho tới khi tích "Đã so với ảnh"; mở lại bản nháp giữ đúng dấu; sửa tay bỏ dấu.

### Bước 4 — Bộ dựng phải từ chối khi thiếu glyph
- Nếu vùng có bất kỳ glyph thiếu ánh xạ hay glyph không dùng tới khi dựng, bộ dựng trả "không dựng", không dựng từ phần còn lại.
- Test riêng cho ca Print bỏ mũ của dev r6.

### Bước 5 — Mở rộng bộ dựng có kiểm soát (tùy chọn, nếu còn thời gian)
- Chỉ thêm hai hình dạng: nhóm ngoặc có mũ/chỉ số, gồm `(a/b)^n`; và dấu âm đứng trước nhóm. Không làm căn, tích phân, ma trận.
- Mỗi hình dạng có test đối chứng cặp (đúng/sai cấu trúc). Đo gánh nặng soát trước và sau trên dev.

### Bước 6 — Giảm báo nhầm chỉ khi an toàn
- Chỉ bỏ qua một khác biệt trình bày (ngoặc nhóm thừa, `\mathrm`, khoảng trắng) khi có test đối chứng cho thấy nó không làm mất phân biệt mũ/tử/mẫu, dấu cộng/trừ, dấu phẩy. **Không** coi chữ đậm là vô hại mặc định: trong Vật lý, chữ đậm có thể là vectơ.
- Đo báo nhầm và lỗi lọt trước/sau trên dev.

### Bước 7 — Sửa gộp chữ với biến trong dòng và Times New Roman
- Sửa theo chẩn đoán bước 1, có test với PDF nhỏ tự tạo. Bộ hồi quy chữ các vòng trước phải giữ nguyên điểm.

### Bước 8 — Khóa cấu hình và chạy holdout r7 một lần
Khóa hash EXE, gói model, tham số, ngưỡng trong một commit, rồi chạy holdout r7 **một lần**. Rà nghĩa từng công thức và ghi vào tệp rà nghĩa riêng.

## 5. Cách đo

| Phần | Chỉ số |
|---|---|
| An toàn | Công thức sai nghĩa theo trạng thái: Đã xác nhận / Bắt buộc so ảnh / Lệch. Mục tiêu: 0 ở "Đã xác nhận" |
| Gánh nặng soát | Số công thức không ở "Đã xác nhận" / tổng, theo tài liệu × cách xuất |
| Báo nhầm | Công thức đúng ở "Lệch" / tổng công thức đúng |
| Cặp đối chứng | Mỗi cặp: cả hai vế đúng trạng thái hay không |
| Chữ | Dòng khớp, CER, theo font; riêng dòng có biến trong dòng |
| Tài nguyên | Thời gian/trang, RAM đỉnh EXE cha và tiến trình +M |

Wilson 95% mỗi nhóm, không gộp tài liệu hay cách xuất. Ghi cả cấu hình bị loại.

## 6. Ràng buộc

- Offline. Không API OCR/LLM cloud, không OpenCode. Không tự tải model/DLL.
- Không sửa tay dự đoán. Không chọn ngưỡng, quy tắc hay hình dạng dựng theo holdout r7.
- Không trạng thái nào tự sửa nội dung; người soát quyết định.
- Không commit EXE, ZIP, ONNX, DLL, traineddata, font Windows, PDF nhúng font Windows, tài liệu hay dữ liệu học sinh thật.
- Không đổi mặc định EXE và app Gọn PDF 0.1. Giữ ngân sách RAM/thời gian đã duyệt.

## 7. Bàn giao

- PR `ocr-r7-review-states` → `main`, không tự merge. CI Windows xanh, kể cả `formula-ort`.
- `benchmarks/ocr/ROUND-7.md`: chẩn đoán, bảng dev cho mọi cấu hình (kể cả bị loại), holdout r7 một lần với bảng an toàn theo trạng thái, gánh nặng soát, báo nhầm, cặp đối chứng, chữ, tài nguyên.
- `evidence/` chấm lại được bằng một lệnh; cập nhật `CHANGELOG.md` và hướng dẫn màn soát trong `PORTABLE.md`.
- Trả lời bằng tiếng Việt: đạt/chưa đạt từng mục tiêu, số chính, gánh nặng soát thực tế, việc chưa làm và lý do, đề xuất vòng 8.

**Dừng lại và hỏi** nếu: gánh nặng soát bản Lưu trên dev vượt 60% sau bước 5; bước 5 đòi viết bộ dàn trang toán đầy đủ; cần nới ngân sách; hoặc muốn bỏ một bước.

---

## Prompt dán cho GPT

```text
Bạn tiếp tục dự án Gọn PDF trong repo GitHub riêng tuanbe27/pdf-tools-desktop, nhánh main mới nhất (đã gộp vòng 6).

ĐỌC TRƯỚC và coi là ràng buộc bắt buộc:
1. AGENTS.md
2. docs/phieu-gpt-vong-7.md (phiếu việc này: bối cảnh, mục tiêu, ba trạng thái soát, bước 0–8, cách đo, ràng buộc, bàn giao)
3. benchmarks/ocr/ROUND-6.md và .claude/skills/ocr-benchmark/SKILL.md

TRỌNG TÂM VÒNG 7: ở vòng 6, (59/67)^2 thành 59^2/67 mà không bị chặn, vì tập ký tự khớp và bộ dựng bỏ qua. Thay cờ cảnh báo đơn lẻ bằng ba trạng thái: "Đã xác nhận" (bộ dựng và +M cùng cấu trúc, đủ ánh xạ) được duyệt trực tiếp; "Bắt buộc so ảnh" (mọi trường hợp chưa xác nhận) và "Lệch" khóa nút duyệt cho tới khi người soát tích "Đã so với ảnh". Chỉ số chính: 0 công thức sai nghĩa ở "Đã xác nhận". Đo và báo gánh nặng soát. Bộ dựng phải từ chối khi thiếu glyph. Sửa lỗi gộp chữ với biến vectơ trong dòng.

LÀM ĐÚNG THỨ TỰ bước 0 → 8, mỗi bước một commit trên nhánh ocr-r7-review-states. Bước 1 chỉ chẩn đoán, chưa sửa code. Holdout r7 (≥ 3 tài liệu khác nhau, có cặp đối chứng cấu trúc như (a/b)^n với a^n/b, cả hai cách xuất) phải commit nhãn + SHA-256 ở bước 2, TRƯỚC mọi sửa đổi, và chỉ chạy một lần ở bước 8. Holdout r6 nay là bộ dev. Không rebase hay amend sau khi đã commit holdout.

CẤM: gọi mạng/API cloud/OpenCode; sửa tay dự đoán; chọn ngưỡng, quy tắc hay hình dạng dựng theo holdout r7; tự sửa nội dung; coi chữ đậm là vô hại mặc định; commit EXE, ZIP, ONNX, DLL, traineddata, font Windows, PDF nhúng font Windows, tài liệu hay dữ liệu học sinh thật. Không đổi mặc định EXE và app Gọn PDF 0.1.

BÀN GIAO: PR ocr-r7-review-states → main, không tự merge, CI Windows xanh kể cả formula-ort; benchmarks/ocr/ROUND-7.md có chẩn đoán, bảng dev (kể cả cấu hình bị loại), holdout r7 một lần với bảng an toàn theo trạng thái, gánh nặng soát, báo nhầm, cặp đối chứng, Wilson 95%, theo từng tài liệu × cách xuất; evidence/ chấm lại được.

Trả lời tôi bằng tiếng Việt: đạt/chưa đạt từng mục tiêu, số chính, gánh nặng soát thực tế, việc chưa làm và lý do, đề xuất vòng 8. Nói thẳng nếu chưa đạt.

Dừng lại và hỏi tôi nếu: gánh nặng soát bản Lưu trên dev vượt 60% sau bước 5; mở rộng bộ dựng đòi bộ dàn trang toán đầy đủ; cần nới ngân sách; hoặc muốn bỏ một bước.
```
