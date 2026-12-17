# Dựng cấu trúc từ glyph trên DEV (bước 4)

Đối chứng Word riêng, 6 công thức OMML trong một trang, mỗi cách
xuất dùng cùng một DOCX. Lưu PDF: dựng đúng 5/5 cấu trúc được hỗ trợ
(phân số, hỗn số thật, phân số lồng một cấp, mũ và chỉ số), bỏ qua căn.
Print to PDF: dựng đúng 1/5; bỏ qua 4 (mất glyph hoặc đường vẽ không
đủ cho cấu trúc), cũng bỏ qua căn. Cả hai bản có 6 vùng; không dựng
một phần chỉ số thiếu ánh xạ. Xem bằng chứng với mã SHA của PDF.

Giới hạn: đường ngang và vị trí glyph là chứng cứ hình học, không
phải cây toán; các bố cục mơ hồ vẫn cần so với ảnh. Với hai phép
nhận dạng, kết quả +M được giữ nguyên, đề xuất từ lớp chữ nằm riêng.
Khác cấu trúc thì hiện cảnh báo và cả hai kết quả. Không tự thay
giá trị. Nếu chỉ có lớp chữ, vẫn phải duyệt trước khi xuất.

Trên mỗi bản R5 DEV, dùng lại đúng crop và LaTeX thô bước 3: cả 8/8
phân số bản Lưu PDF có bản dựng. Bản Print dựng 4/8 (4 vùng thiếu
ánh xạ, chỉ so ảnh hoặc +M). Tỷ lệ cảnh báo trên R5 không đổi.
