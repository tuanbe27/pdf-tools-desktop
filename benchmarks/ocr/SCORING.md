# Chấm OCR vòng 3

Bộ này dùng Python 3.10+ và thư viện chuẩn, không chạy OCR. Chỉ đưa dự đoán thô do bộ nhận dạng ghi ra. Dùng tệp riêng cho bản sau luật và báo hai điểm riêng; không đưa bản người dùng đã sửa vào benchmark.

    python benchmarks/ocr/score.py --self-test
    python benchmarks/ocr/score.py --kind formula benchmarks/ocr/formula/predictions.plus-m.json
    python benchmarks/ocr/score.py --kind text --expected benchmarks/ocr/vie-stem-holdout/expected.json DU-DOAN.json --out DIEM-MOI.json
    python benchmarks/ocr/score.py --expected benchmarks/ocr/holdout-r3/expected.json --verify-reference
    python benchmarks/ocr/score.py --expected benchmarks/ocr/holdout-r3/expected.json DU-DOAN-DA-GHI.json --out DIEM-MOI.json

Mặc định dùng bộ gốc. Tệp đáp án mới dạng `cases`: ID, loại, chất lượng, đáp án, đường dẫn PNG tương đối và SHA-256 chữ thường. Scorer kiểm chữ ký PNG, mã băm, trùng ID/ảnh và đối chiếu danh sách PNG, không thay thế kiểm tra dựng ảnh. Bộ chữ dev 32 vùng dạng ánh xạ phẳng vẫn chấm được nhưng bản manifest lịch sử không khóa mã băm từng vùng. Đầu vào dự đoán là ánh xạ ID → chuỗi hoặc null; ID dư, khóa JSON trùng hoặc giá trị không hợp lệ bị từ chối. ID thiếu và dự đoán rỗng đều không được tính đúng. `--out` không ghi đè.

- **Chữ khớp cả dòng và CER:** Unicode NFC, gom chuỗi khoảng trắng thành một dấu cách, bỏ khoảng trắng đầu/cuối; không bỏ dấu tiếng Việt, ký hiệu hay thay dấu thập phân.
- **Công thức khớp token:** giữ quy tắc lịch sử (bỏ khoảng trắng, không nhập ranh giới lệnh TeX). Cột này không phải toán học tương đương.
- **Công thức khớp chuẩn hóa an toàn (cột riêng):** bỏ lệnh khoảng cách cho phép ở ngoài nội dung chữ; bỏ `\left` và `\right` trước dấu phân cách hỗ trợ; bỏ ngoặc nhóm của đối số mũ/chỉ số đơn ký tự hoặc lệnh Hy Lạp đã biết; bỏ nhóm ngoài toàn bộ biểu thức đơn giản; bỏ `\mathrm{…}` cho đơn vị trong danh sách allowlist đứng ngay sau số, nhưng giữ kiểu chữ của biến/véc-tơ và trường hợp mơ hồ. Giữ ngăn cách từ trong `\text{…}`, `\mbox{…}`, `\operatorname{…}`. Không rút gọn toán học, đổi hoa thường, đổi dấu thập phân, bỏ chỉ số/cận hay đổi lệnh có nghĩa. Ví dụ `x^2` và `x^{2}` có thể khớp cột này, nhưng `x^12` và `x^{12}` thì không. Khi gặp dấu co giãn không ghép cặp, ngoặc không cân, đối số mơ hồ hoặc lệnh không biết, quay về so sánh nguồn NFC không bỏ khoảng trắng. Đây là quy tắc đủ hẹp để báo tự động, không thay cột token hay đánh giá thủ công giữ nội dung.
- **Nhóm lỗi:** đối chiếu phép sửa tối thiểu trên ký tự NFC/token TeX và gắn nhóm theo ký tự/vùng thay đổi (Hy Lạp, mũ/chỉ số, đơn vị có trong bảng, dấu thập phân, khoảng trắng, dấu Việt, khác). Mỗi vùng sai có thể góp một lần cho mỗi nhóm, nên tổng nhóm có thể lớn hơn số vùng sai. Đây là gợi ý chẩn đoán; các căn chỉnh đồng hạng có thể phân nhóm khác nhau. Xem `cases` để đối chiếu trước khi diễn giải. Riêng công thức có bảng trước và sau chuẩn hóa.
- **Wilson 95%:** theo loại và chất lượng, giới hạn tính từ số khớp chia tất cả vùng của nhóm (kể cả thiếu/rỗng). Đây là khoảng mô tả nhị thức; các ảnh rõ/scan là cặp của cùng nội dung, không dùng khoảng tin cậy gộp như thể các biến thể độc lập. Báo riêng bộ dev và holdout.
