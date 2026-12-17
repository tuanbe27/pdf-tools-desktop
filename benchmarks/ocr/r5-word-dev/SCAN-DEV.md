# Bước 6 · cột của trang không có lớp chữ

Chỉ tìm dải trắng dọc trên thân trang nếu không tìm thấy dòng lớp chữ.
Dải nằm trong 35–65% chiều rộng, rộng ít nhất 3%; hai phía phải có
nét chữ đồng thời. Đầu/chân trang giữ riêng nếu có chữ. Nếu đường cắt ngang có nét mực thì giữ nguyên trang. Nếu không đủ
tín hiệu hoặc chia vượt hạn số crop cũ, giữ nguyên OCR cả trang.

- Scan R4 DEV: 8 yêu cầu OCR cho 8 trang (không chia nhầm), 33/56 vùng
  chữ; CER 25/2256, trùng mốc R4. Lệnh hết 6.616,16 ms, RAM đỉnh cha
  tuyệt đối 276.619.264 B.
- Trang ảnh hai cột tự soạn: chia thành đúng 2 yêu cầu OCR; trả đúng
  8 dòng trái rồi 8 dòng phải và 16/16 dòng sau chuẩn hóa khoảng trắng.
  Đo 1.388,63 ms đầu-cuối, đỉnh cha 194.494.464 B.
- Kiểm thử Rust 30/30 với formula-ort. Timing JSON tách phần xử lý theo
  trang (không gồm batch OCR dùng chung hoặc ghi output cuối) khỏi thời
  gian đầu-cuối theo tài liệu. Không dùng số chia đều để gọi là số đo
  từng trang.

Dự đoán thô và timing trong scan-dev-evidence.json. Không dùng các kết
quả này để suy rộng sang scan giấy thật hay đánh giá công thức.
