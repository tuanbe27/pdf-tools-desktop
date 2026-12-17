# Cách chấm PDF vòng 4

Script `score_r4.py` chỉ so JSON nhãn và dự đoán đã có. Không xem hoặc chạy PDF, không tự định tuyến hay chạy OCR. Ghi đích bằng tạo mới; không sửa dự đoán.

- Một tài liệu/một nhóm mỗi lượt; `units: "pt-top-left"`. Trang cỡ chuẩn lệch quá 1 pt là lỗi. Nhóm thiếu dự đoán vẫn tính trượt.
- Chữ: gán mỗi dòng dự đoán vào một vùng nhãn nếu ít nhất một nửa diện tích dòng nằm trong đó. Ghép các dòng cùng vùng theo thứ tự đầu ra. Chấm chính xác từng vùng dòng/đoạn và CER trên Unicode NFC + gom khoảng trắng theo bộ chấm vòng 3. Dòng dự đoán ngoài vùng chữ/bảng/công thức/hình là lỗi chèn. Một đoạn nhiều dòng chỉ được gọi là khớp vùng, không phải nhiều dòng in khớp. Chữ trong vùng bảng không được tính thành chữ văn xuôi.
- Thứ tự: số vị trí khớp tuyệt đối của vùng chữ và của các vùng đã đối sánh, mẫu số bao gồm vùng bị bỏ sót; cộng tỷ lệ cặp vùng chữ đúng thứ tự riêng, không dùng Wilson trên các cặp phụ thuộc nhau.
- Công thức: ghép tối đa một-một theo IoU ≥ 0,5, không dùng nội dung công thức để ghép. Báo precision/recall, khớp token và chuẩn hóa bảo thủ trên **toàn bộ** công thức nhãn. Công thức chưa phát hoặc không phát ra LaTeX không được tính đúng.
- Lỗi đổi nghĩa: nhãn đọc tay độc lập, chỉ cho công thức đã có chuỗi nhưng không khớp chuẩn hóa. `--meaning-review` nhận JSON theo ID trang:vị trí vùng với `changes_meaning`, `reason`, `categories`; không chỉnh sửa dự đoán. Báo trường hợp thiếu đánh giá riêng, không coi thiếu đánh giá hay thiếu LaTeX là không sai.
- Wilson 95% là khoảng mô tả từng nhóm và đại lượng nhị thức; không gộp nhóm hoặc gán khoảng cho CER vốn là tỷ lệ lượt sửa ký tự. Các vùng trên cùng trang có thể phụ thuộc nhau.

```powershell
python -B benchmarks/ocr/test_score_r4.py
python -B benchmarks/ocr/score_r4.py --expected NHAN.json --group TEN_NHOM --actual DU_DOAN.json --out DIEM-MOI.json
```
