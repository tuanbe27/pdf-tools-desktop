# Vòng 7 · chẩn đoán trên DEV R6

Chỉ đọc evidence của lượt R6 đã lưu và mã tại main db5b395; không
chạy lại OCR, không đọc hoặc tạo dữ liệu holdout R7 trong bước này.

## Chữ bị ghép với biến nội dòng

Cả sáu PDF có hai sai khác này; ví dụ Quang học / Lưu, trang 1:
chữ h cuối “So sánh” kết thúc x=212,03 pt; glyph toán 𝑚 (0749) bắt
đầu x=218,09 pt, cách ~6,06 pt. Tâm y chênh 0,65 pt. Trên trang 2,
h kết thúc x=212,08 pt; 𝑣 (0752) bắt đầu x=218,09 pt, kèm dấu ⃗
(0526) ở x=220,01; tâm y chênh 0,76 pt. Bản Print có khoảng x
~6,04 và 6,03 pt. Hai run là các từ riêng: x gap vượt ngưỡng ghép
từ 0,19 × 11,05 ≈ 2,10 pt, nhưng cùng dòng vì dưới ngưỡng y
0,37 × 11,05 ≈ 4,09 pt và x gap không đủ để ngắt dòng.

Lỗi định tuyến thực sự là nhánh inline_variable trong
pdf_route.rs::append_line: có 1–2 glyph toán, ≥6 chữ thường, không
gần gạch phân số, không đủ mật độ toán, nên chép nguyên l.text vào
vùng chữ. Trang 1 còn để 59 (hai glyph chỉ số nhỏ ở baseline khác)
thành mảnh riêng; trang 2 mất cả vùng vectơ. Chữ đều có ánh xạ; không
phải lỗi font Times New Roman hay ToUnicode. Không sửa bằng cách xóa
biến khỏi nội dung; cần tách vùng trong chế độ kiểm công thức.

## Math Print thiếu glyph và vùng rời

Quang học / Print, trang 1: glyph mũ 0b36, không ánh xạ, ở
[309,60;586,44;314,24;594,46]. Mảnh p0001-formula-0010 có 0 tốt,
1 thiếu; thân p0001-formula-0011 [297,36;589,28;309,62;616,13]
ghi 4 tốt, 0 thiếu và dựng thành phân số không mũ. Hai hộp chỉ
chồng x ~0,02 pt, không qua điều kiện chồng > nửa chiều rộng nhỏ
nhất; đường phân số không chồng mũ đủ và merge_script_pairs không
ghép cặp qua gạch phân số.

Đính chính tiền đề: glyph thiếu không biến mất khỏi lớp đọc. Nó vẫn
nằm ở dòng/vùng riêng, có text rỗng. region_glyphs vừa chọn theo tâm
nằm trong hộp, vừa bỏ text rỗng; bởi vậy lời gọi dựng chỉ thấy bốn
glyph thân. Kiểm missing_glyphs ở cấp vùng không cứu được khi mũ đã
bị tách sang vùng khác. Tình trạng tương tự 53/61 và 51/63. Bản Lưu
gom đủ 5 glyph nhưng bộ dựng R6 từ chối hình dạng; kiểm tập ký tự
cho qua sai nghĩa cả ba. Một mảnh khác trên Print là chỉ số bị tách
khỏi chữ m vốn đã lọt sang vùng văn bản (ở trên). Đếm mảnh riêng,
không coi mảnh không ghép là “không có lỗi”.

## Báo nhầm đã rà lại

| Tài liệu / xuất | Ngoặc hỗn số | Ngoặc dấu âm | Ngoặc số 0 đứng trước | Chữ đậm | Thiếu γ ở vùng lớp chữ | Tổng |
|---|---|---|---|---|---|---|
| Quang học / Lưu | 1-m1, 2-m3 | 3-m0, 4-m4 | 4-m5 | 0 | 3-m5 | 6/19 |
| Chuyển động / Lưu | 2-m3 | 4-m4 | 4-m5 | 3-m1 | 3-m5 | 5/20 |
| Hình học / Lưu | 2-m3 | 0 | 4-m5 | 0 | 3-m5 | 3/18 |
| Quang học / Print | 2-m3 | 0 | 0 | 0 | 0 | 1/20 |
| Chuyển động / Print | 0 | 0 | 4-m5 | 0 | 0 | 1/20 |
| Hình học / Print | 2-m3 | 0 | 4-m5 | 0 | 0 | 2/20 |

Ba cảnh báo γ: +M đúng theo nhãn; tập ký tự của vùng lớp chữ bỏ
γ và có các vùng lệch/đúp cạnh đó. Không bỏ qua khác biệt ký tự Hy
Lạp nói chung. Ca chữ đậm được rà là tương đương trong ca cụ thể,
không suy rộng sang vectơ hoặc mọi font đậm.

Nguồn: evidence/r6-holdout/{raw,score,meaning-review}.json; layout.json
từng tệp của lần chạy R6 lưu cục bộ; tọa độ trên được làm tròn.
