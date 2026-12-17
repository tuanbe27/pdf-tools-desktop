# Bước 5 · phát hiện vùng trên Unicode R4 DEV

Bộ 8 công thức Word/OMML R4 đã dùng để chọn cấu hình này; không phải
ước lượng ngoài mẫu. Cùng nhãn và IoU ≥ 0,5; 32/32 vùng chữ DEV giữ
nguyên và nguồn đúng 8/8 trang.

| Cấu hình | Precision | Recall |
|---|---:|---:|
| R4, vùng ghép theo từ/font và mật độ (không chọn) | 5/15 | 5/8 |
| R5, nhóm vạch phân số có glyph toán trên/dưới và giữ biến đơn trong câu | 8/8 | 8/8 |

Nhóm 10 dương tính giả R4: toàn bộ là mảnh của biểu thức lệch khung
(IoU riêng 0,03–0,27), trang 1 có 3, trang 4 có 3, trang 7 có 4.
Không thấy ứng viên R4 nào thuộc nhóm biến trong phần văn xuôi theo đối
chiếu hình học của bộ này. Ba âm tính giả là ba phân số trên cùng các
trang này. Đừng cộng 10 mảnh như 10 công thức độc lập.

Vạch mỏng 0,05–1,6 pt, ngang rộng 5–90 pt qua toán tử vẽ PDF có hỗ trợ.
Cần tâm glyph toán cách 1–18 pt ở cả hai phía; lấy thêm vế kế tiếp
trên đường cơ sở nếu gần. Biến đơn/tối đa hai glyph toán trong một
dòng văn đủ dài giữ ở lớp chữ nếu không có vạch gần và không thiếu
ánh xạ. Đây là ngưỡng hình học chọn với DEV, không nhìn holdout.

+M INT8 cục bộ trên 8 crop R5: token 1/8, chuẩn hóa an toàn 4/8.
Rà bốn nonmatch: hai cặp ngoặc nhóm ngoài phân số không đổi nghĩa;
cách viết dấu phẩy thập phân ở trang 7 không đổi giá trị; trang 6
đổi chỉ số đ thành d, 1 lỗi đổi nghĩa. Không sửa dự đoán.
RAM đỉnh tuyệt đối của con 1.034.764.288 B (~986,83 MiB),
nạp 1.470,13 ms, xác minh 431,63 ms; trung vị/P95 768,82/876,99 ms
sau nạp, đạt ngân sách. Máy Windows 11 24H2, Ryzen 7 8845HS.

formula-dev-evidence.json lưu lỗi định vị R4, dự đoán thô, hình học
và timing. Chỉ các số R5 trên DEV trong báo cáo này.
