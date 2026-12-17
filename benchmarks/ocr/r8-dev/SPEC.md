# Vòng 8 · phiếu nhập MathType DEV

Mẫu tự soạn để thử nhận dạng, không phải bài tập từ sách hay đề thật.
Hai tài liệu độc lập, mỗi tài liệu 24 đối tượng MathType (12 trong dòng,
12 đứng riêng), cùng 5 cặp đối chứng. Chưa phải holdout.

## Cách soạn và xuất

1. Tạo hai tệp Word mới, đặt tên cơ sở **r8-dev-mach-den** và
   **r8-dev-ban-rung**. Gợi ý A4, Times New Roman 12 cho văn bản,
   căn trái, dùng cài đặt MathType thường dùng của trường. Mỗi nhóm
   dưới đây là một trang; chèn ngắt trang thật giữa các nhóm.
2. Tiêu đề trang đúng như bên dưới. Với mỗi hàng, gõ mã [D1-01]... và
   câu dẫn bằng chữ Word thường. Nếu ghi **Trong dòng**, đặt đối tượng
   MathType ngay sau dấu hai chấm trên cùng dòng. Nếu ghi **Đứng riêng**,
   đặt một đoạn MathType riêng ngay dưới câu dẫn, không gõ mã ở trong đối tượng.
   Giữ đủ khoảng trống để chữ hàng trước/sau không chạm công thức.
3. Mỗi công thức phải là **đối tượng MathType**. Có thể dán mã TeX để
   nhập nhanh nếu bản MathType đang dùng hỗ trợ, rồi mở lại từng công
   thức để kiểm tra. Không dùng Equation của Word, ảnh chụp hay gõ
   trực tiếp chuỗi TeX vào Word. Bản in đúng hình quan trọng hơn việc
   dùng được mọi lệnh TeX; nếu lệnh không nhập được, dựng bằng nút
   MathType và ghi mã hàng. Không tự thay biểu thức tương đương.
4. Từ cùng mỗi DOCX, xuất **Lưu dưới dạng PDF** và **Microsoft Print to PDF**.
   Đặt đúng tên:
   `r8-dev-mach-den-export.pdf`, `r8-dev-mach-den-print.pdf`,
   `r8-dev-ban-rung-export.pdf`, `r8-dev-ban-rung-print.pdf`. Không in chồng
   từ PDF, không qua phần mềm tối ưu PDF; ghi lại nếu đã thay cấu hình in.
5. Ghi bản đầy đủ trong **About Word** và **About MathType**, Windows
   nếu biết, cách chèn từng nhóm (Insert Equation / dán TeX rồi chèn),
   font/cỡ chữ và thiết lập xuất khác mặc định. Chỉ cần gửi mình **4
   PDF** và thông tin phiên bản, không cần gửi DOCX. Có thể báo đường
   dẫn thư mục cục bộ thay vì tải tệp lên. Mình sẽ đưa bảng ảnh cắt +
   nhãn để Tuấn duyệt trước khi chạy bộ nhận dạng.

Không đưa tên trường, tên học sinh hay đề thật vào mẫu. Nếu gửi tệp,
kiểm thông tin tác giả và tiêu đề trong metadata PDF trước.

Lưu ý: dấu phẩy thập phân không phải dấu chấm; ký hiệu µ chỉ hiện một
lần trước đơn vị. Các cặp có mã A1a/A1b, B1a/B1b, v.v. cố ý cho nghĩa
khác nhau. Không di chuyển số mũ qua tử/mẫu, bỏ ngoặc tròn hoặc đổi hỗn
số thành phép nhân.

## D1 · Giá thử mạch đèn

### Trang 1: Gá lắp và tỉ số

**[D1-01] Trong dòng · A1a**

Mục ghi mũ trên toàn tỉ số:

```tex
\left(\frac{31}{46}\right)^{4}
```

**[D1-02] Trong dòng · A1b**

Mục ghi mũ chỉ trên tử:

```tex
\frac{31^{4}}{46}
```

**[D1-03] Trong dòng**

Điện áp thay đổi giữa hai lần đọc:

```tex
\Delta U=1{,}47\,\mathrm{V}
```

**[D1-04] Đứng riêng · A2a**

Dấu âm đứng ngoài lũy thừa:

```tex
-h^{4}
```

**[D1-05] Đứng riêng · A2b**

Dấu âm ở trong cơ số:

```tex
\left(-h\right)^{4}
```

**[D1-06] Đứng riêng**

Dòng thử quy đổi về microampe:

```tex
I=27{,}8\,\mu\mathrm{A}
```

### Trang 2: Đọc vạch chia

**[D1-07] Trong dòng · A3a**

Căn bao trọn tổng:

```tex
\sqrt{42+h}
```

**[D1-08] Trong dòng · A3b**

Hạng cộng đứng ngoài căn:

```tex
\sqrt{42}+h
```

**[D1-09] Trong dòng · A4a**

Bậc đo có chỉ số là tổng:

```tex
h_{r+2}
```

**[D1-10] Đứng riêng · A4b**

Phép cộng đứng sau bậc đo:

```tex
h_{r}+2
```

**[D1-11] Đứng riêng**

Vectơ chỉ chiều mũi tên trên sơ đồ:

```tex
\vec{j}
```

**[D1-12] Đứng riêng**

Dòng dành cho góc có chỉ số dài:

```tex
\gamma_{462}
```

### Trang 3: Đo điện trở và thời gian

**[D1-13] Trong dòng · A5a**

Vạch đọc ở dạng hỗn số:

```tex
8\frac{1}{14}
```

**[D1-14] Trong dòng · A5b**

Vạch kiểm với dấu nhân viết rõ:

```tex
8\times\frac{1}{14}
```

**[D1-15] Trong dòng**

Trở của nhánh đèn thử:

```tex
R=12{,}6\,\Omega
```

**[D1-16] Đứng riêng**

Thời gian giữa hai lần quan sát:

```tex
\Delta t=0{,}73\,\mathrm{s}
```

**[D1-17] Đứng riêng**

Giá trị đặt và sai số:

```tex
U=\left(5{,}2\pm0{,}3\right)\,\mathrm{V}
```

**[D1-18] Đứng riêng**

Tỉ số có phép trừ ở mẫu:

```tex
\frac{28}{34-9}
```

### Trang 4: Ghi sổ thử đèn

**[D1-19] Trong dòng**

Điện lượng ghi ở đơn vị microculông:

```tex
q=3{,}75\,\mu\mathrm{C}
```

**[D1-20] Trong dòng**

Nhãn góc cho lần đo kế tiếp:

```tex
\theta_{408}
```

**[D1-21] Trong dòng**

Hai đại lượng nhân bằng dấu chấm giữa:

```tex
W=U\cdot q
```

**[D1-22] Đứng riêng**

Phân số lồng ở mẫu:

```tex
\frac{29}{\frac{7}{19}}
```

**[D1-23] Đứng riêng**

Phân số kèm mũ ở mẫu:

```tex
\frac{17}{k^{3}}
```

**[D1-24] Đứng riêng**

Căn bậc ba được ghi riêng:

```tex
\sqrt[3]{64}
```

## D2 · Bàn rung và đường chuẩn

### Trang 1: Đặt mốc tọa độ

**[D2-01] Trong dòng · B1a**

Lũy thừa của toàn phân số tại mốc đầu:

```tex
\left(\frac{37}{52}\right)^{5}
```

**[D2-02] Trong dòng · B1b**

Lũy thừa chỉ thuộc tử số:

```tex
\frac{37^{5}}{52}
```

**[D2-03] Trong dòng**

Độ dời của đầu bút trên đường chuẩn:

```tex
\Delta x=4{,}28\,\mathrm{mm}
```

**[D2-04] Đứng riêng · B2a**

Lũy thừa chẵn có dấu âm đặt ngoài:

```tex
-p^{6}
```

**[D2-05] Đứng riêng · B2b**

Cùng mũ nhưng dấu âm thuộc cơ số:

```tex
\left(-p\right)^{6}
```

**[D2-06] Đứng riêng**

Thời điểm lấy mẫu theo microgiây:

```tex
t=62{,}4\,\mu\mathrm{s}
```

### Trang 2: Chuyển động của bàn

**[D2-07] Trong dòng · B3a**

Căn áp dụng trên hiệu:

```tex
\sqrt{76-p}
```

**[D2-08] Trong dòng · B3b**

Phép trừ nằm ngoài căn:

```tex
\sqrt{76}-p
```

**[D2-09] Trong dòng · B4a**

Nhãn vị trí dùng cả tổng ở chỉ số:

```tex
p_{u+3}
```

**[D2-10] Đứng riêng · B4b**

Cộng sau ký hiệu vị trí:

```tex
p_{u}+3
```

**[D2-11] Đứng riêng**

Vectơ dịch chuyển trên bàn:

```tex
\vec{d}
```

**[D2-12] Đứng riêng**

Số thứ tự của góc lệch:

```tex
\beta_{573}
```

### Trang 3: Đơn vị và sai số

**[D2-13] Trong dòng · B5a**

Mốc trên thước ghi bằng hỗn số:

```tex
7\frac{2}{17}
```

**[D2-14] Trong dòng · B5b**

Mốc kiểm ghi rõ phép nhân:

```tex
7\times\frac{2}{17}
```

**[D2-15] Trong dòng**

Điện trở của mạch cảm biến:

```tex
R=16{,}8\,\Omega
```

**[D2-16] Đứng riêng**

Sai số lặp lại của khoảng cách:

```tex
d=\left(2{,}84\pm0{,}07\right)\,\mathrm{cm}
```

**[D2-17] Đứng riêng**

Độ thay đổi lúc bàn dừng:

```tex
\Delta v=0{,}96\,\mathrm{m}/\mathrm{s}
```

**[D2-18] Đứng riêng**

Phân số có phép cộng ở tử:

```tex
\frac{21+14}{58}
```

### Trang 4: Rà lại ký hiệu

**[D2-19] Trong dòng**

Độ dài trên bản vẽ theo micromét:

```tex
\ell=35{,}2\,\mu\mathrm{m}
```

**[D2-20] Trong dòng**

Nhãn góc gồm ba chữ số, bắt đầu bằng 0:

```tex
\varphi_{076}
```

**[D2-21] Trong dòng**

Tích có dấu chấm giữa hai biến:

```tex
P=F\cdot v
```

**[D2-22] Đứng riêng**

Phân số lồng ở tử:

```tex
\frac{\frac{11}{26}}{43}
```

**[D2-23] Đứng riêng**

Chỉ số chứa cả tỉ số cần giữ nhóm:

```tex
p_{\frac{19}{27}}
```

**[D2-24] Đứng riêng**

Bậc căn khác ba:

```tex
\sqrt[4]{81}
```
