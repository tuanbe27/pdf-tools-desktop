# 09 · Chuyển đề PDF sang văn bản bằng Google (bên ngoài app)

Trạng thái 19/12/2026: hướng OCR công thức của OCR Lab **tạm dừng** sau
vòng 8 (xem [ROUND-8](../benchmarks/ocr/ROUND-8.md)). Để chuyển đề sang
văn bản sửa được, hiện dùng Google bản miễn phí, làm tay, **ngoài** app.
Tài liệu này ghi lại các bước và chỗ cần chú ý.

Đây là quy trình người dùng tự làm. App Gọn PDF và OCR Lab vẫn offline,
không gọi Google hay bất kỳ dịch vụ cloud nào (quy tắc 1 trong
[AGENTS.md](../AGENTS.md)).

## Trước khi tải lên

- Chỉ tải lên tài liệu mình có quyền dùng. Tệp sẽ nằm trên tài khoản
  Google của bạn. Không đưa bài làm, tên hay ảnh học sinh lên.
- Không commit tệp gốc hay tệp đã chuyển vào repo này (quy tắc 3).

## Bước 1 · Xem PDF dùng font gì

Đề cũ hay soạn bằng font một byte: **TCVN3/ABC** (`.VnTime`,
`.VnTimeH`, `.VnArial`…) hoặc **VNI** (`VNI-Times`…). Chữ trông đúng khi
in, nhưng lớp chữ trong PDF chỉ chứa byte của bảng mã cũ, không phải
Unicode. Bất cứ công cụ nào đọc lớp chữ (sao chép, Google, Word) đều cho
ra chữ lỗi kiểu `Ph­¬ng tr×nh` thay vì `Phương trình`.

Cách kiểm:

- Adobe Reader / trình xem PDF: File → Properties → Fonts. Tên bắt đầu
  bằng `.Vn` (có thể có tiền tố kiểu `ABCDEF+.VnTime`) là TCVN3; tên bắt
  đầu bằng `VNI-` là VNI. Font kết thúc bằng `H` (`.VnTimeH`) là bộ chữ
  in hoa của TCVN3.
- Hoặc chạy OCR Lab:
  `formula-review.exe extract INPUT.pdf THU_MUC_MOI --route`. Trong
  `layout.json`, vùng có `routing_reason` là “Đổi byte TCVN3 sang tiếng
  Việt Unicode.” nghĩa là PDF dùng TCVN3. Lệnh này chạy offline.

## Bước 2 · Đổi font cũ sang Unicode trước

Phải có chữ Unicode **trước** khi đưa lên Google. Hai cách:

1. **Có tệp Word gốc:** mở bằng Word, đổi bảng mã bằng Unikey
   (Công cụ… → Bảng mã nguồn TCVN3 (ABC) hoặc VNI Windows → đích
   Unicode), đổi font sang Times New Roman rồi lưu PDF mới. Công thức
   MathType/Equation không bị Unikey đổi; cần soát riêng.
2. **Chỉ có PDF:** OCR Lab `extract` đổi byte TCVN3/VNI sang Unicode
   (NFC) theo bảng trong `experiments/formula-review/src/legacy_pdf.rs`,
   đã kiểm đủ 134 chữ mỗi bảng mã. Chỉ nhận font có tên đúng mẫu ở bước 1.
   Font cũ đổi tên lạ hoặc không có tên thì không nhận, và phải dùng OCR
   ảnh.

Không dùng PDF có font cũ cho Google rồi sửa sau: chữ đã lỗi từ đầu vào,
sửa tay rất dễ sót dấu.

## Bước 3 · Chuyển bằng Google (free tier)

> **Cần Tuấn bổ sung trước khi merge.** Repo và các phiên làm việc không
> ghi lại phần này. Điền đúng những gì đã làm:
>
> - Dịch vụ: Drive “Mở bằng Google Tài liệu”, Gemini (web/AI Studio/API
>   free tier) hay dịch vụ khác; tài khoản/mô hình nào.
> - Đầu vào (PDF có chữ, PDF scan, ảnh) và đầu ra (Google Doc, .docx,
>   LaTeX/Markdown).
> - Các bước, prompt (nếu có), cách tách tệp dài.
> - Giới hạn miễn phí đã gặp: số trang, dung lượng, lượt/ngày.
> - Công thức ra dạng gì và hay sai ở đâu.

## Bước 4 · Soát kết quả

Không tin kết quả vì nhìn “có vẻ đúng”. Đối chiếu với trang gốc:

- Dấu tiếng Việt, nhất là chữ in hoa (lỗi hay gặp ở bộ `.VnTimeH`).
- Ký hiệu: Ω, Δ, µ, °, √, ², ³, dấu “·” và “×”.
- Chỉ số trên/dưới, phân số (tử/mẫu), số mũ nằm đúng vị trí.
- Dấu phẩy thập phân kiểu Việt (`2,5`) không bị đổi thành dấu chấm.
- Không mất dòng ở trang hai cột, bảng, hình.

Tệp nào có công thức thì soát hết từng công thức với ảnh trang. Số đo
benchmark của repo (R4–R7) cho thấy lỗi số mũ, phạm vi phân số vẫn có
thể lọt qua dù ký tự khớp.

## Ghi chú

- Kết quả của Google **không** phải số đo của repo, không đưa vào bảng
  benchmark (xem quy tắc benchmark trong AGENTS.md).
- Nếu làm lại OCR offline: bắt đầu từ
  [R8 SPEC](../benchmarks/ocr/r8-dev/SPEC.md).
