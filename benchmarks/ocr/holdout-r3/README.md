# Holdout khóa trước vòng 3

64 dòng chữ Toán–Lý **mới** và 64 biểu thức **mới**, mỗi mẫu có hai mức chất lượng, tổng cộng **256 ảnh PNG**. Bốn nhóm khi báo cáo: chữ rõ 64, chữ scan mô phỏng 64, công thức rõ 64, công thức scan mô phỏng 64. Hai ảnh của cùng một nội dung không phải quan sát độc lập; không gộp hai mức để suy ra khoảng tin cậy chung. Không dùng học sinh, tài liệu thật, nội dung đi thi, hay ảnh scan thật.

- **Chữ:** Noto Serif 34 px, phông tự do, khác các phông DejaVu, Segoe UI, Times New Roman đã dùng. Đủ biến số Hy Lạp, đơn vị SI, dấu thập phân Việt, dấu tiếng Việt, mũ và chỉ số dưới.
- **Công thức:** BaKoMa Computer Modern/MathText 13 pt ở 192 dpi, khác DejaVu và STIX. Có phân số, căn, mũ/chỉ số, giới hạn, tích phân, vector, hệ phương trình và đơn vị. Các hệ hai phương trình gồm 2 dòng và ngoặc lớn ghép từ đúng glyph MathText; nhãn đích dùng môi trường LaTeX `cases`. Các dấu phẩy thập phân trong công thức được ghi `{,}` để kiểm tra giữ ký hiệu, không mã hóa dấu chấm như tương đương.
- **Scan là mô phỏng:** giảm mỗi chiều còn 53%, 60% hoặc 66%, xoay nhẹ, blur Gaussian, nền sáng không đều, nhiễu cố định và nén JPEG trước khi lưu PNG. Các bin mô phỏng xấp xỉ 102–127 dpi so với ảnh rõ. Không suy rộng sang máy quét, mực hoặc ảnh chụp thật.

## Khóa và phân tách dữ liệu

Các mẫu được tự viết trước thử engine. So trùng chuỗi sau bỏ khoảng trắng với hai bộ dev trong repo (`../expected.json`, `../vie-stem-holdout/expected.json`) và 16 biểu thức STIX khác biệt ở bộ dev vòng 2 lưu ngoài Git: không trùng. Không dùng ảnh/nhãn này để tinh chỉnh, viết luật, huấn luyện, hoặc chọn tham số. Chỉ chạy holdout một lần sau khi đã khóa cấu hình cuối. Việc dựng/kiểm SHA không chạy OCR.

`expected.json` ghi (ID, ảnh, nhãn, nhóm/ký hiệu, SHA-256) của **từng ảnh**. SHA-256 của chính tệp:
`6bd99d440e100ef9cd547591bfcfc788bb869b9ebdc7a238a39295baed793cb9`.

`R3Tnn-text-{clear,scan}` và `R3Fnn-formula-{clear,scan}` chỉ ID ảnh. Mỗi cặp lưu chung mã `specimen`. `tags` là mặt phủ dữ liệu, không phải nhãn lỗi hay đầu ra OCR. Giữ nguyên ảnh đã commit làm chuẩn khi chạy benchmark; không thay bằng ảnh dựng trên môi trường khác.

## Dựng lại (không bắt buộc khi chấm)

Cần Windows x64, Python 3.12.10, pillow 11.2.1, matplotlib 3.10.3 (FreeType 2.6.1), numpy 2.2.6 và fonttools 4.69.1. Phụ thuộc chỉ dùng để dựng fixture, không phải phụ thuộc EXE. Chuẩn bị Noto Serif đúng nguồn/hash trong NOTICE, không dùng font Windows. Khi đã có môi trường, lệnh chạy offline:

```powershell
python benchmarks/ocr/holdout-r3/generate.py --font NotoSerif.ttf --out rebuild-holdout
```

`--out` phải chưa tồn tại. Hai lần dựng cùng môi trường tạo cùng SHA của manifest và cả 256 ảnh. Kiểm tra mọi tệp PNG giải mã được, không rỗng, không trùng SHA, đúng số lượng và phủ 8 cặp mẫu bằng quan sát trực tiếp, không ước tính độ chính xác ở bước này.
