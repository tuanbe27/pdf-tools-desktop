# Hướng dẫn buổi thử OCR Lab với giáo viên

Mục đích là trả lời một câu hỏi mà benchmark không trả lời được: **soát công thức trong OCR Lab có nhanh hơn và đủ an toàn so với gõ lại bằng tay không**, trên đề thật của giáo viên, trên máy của họ.

Đây không phải benchmark. Số đo ở buổi thử không gộp vào các bảng trong `benchmarks/ocr/` và không dùng để chỉnh tham số. Bản thử không phải bản phát hành.

## 1. Người tham gia và máy

- 2–3 giáo viên Toán hoặc Vật lý THCS/THPT, quen soạn đề bằng Word (Equation hoặc MathType).
- Máy Windows 10/11 x64, RAM ≥ 8 GB. Lúc chạy phải còn trống ít nhất 2 GiB, nên đóng bớt trình duyệt và Zalo trước khi chạy.
- Chrome hoặc Edge để mở trang soát `review.html`.
- Giáo viên mang **một đề do chính họ soạn bằng Word**, có khoảng 20–30 công thức gồm phân số, mũ, căn, chỉ số, vectơ, và đơn vị Vật lý nếu có.

Chỉ dùng đề do chính giáo viên soạn, vì họ còn giữ tệp Word gốc. Tệp gốc là đáp án để đếm lỗi còn sót sau khi soát. Trong buổi thử, coi bản PDF như đề nhận từ nơi khác, không có Word.

## 2. Quyền riêng tư

Trước buổi thử, nói rõ với giáo viên và xin đồng ý:

- Mọi việc chạy trên máy của họ. OCR Lab không gọi mạng. Muốn yên tâm, giáo viên có thể ngắt Wi-Fi trong lúc chạy.
- Đề, PDF, ảnh cắt, kết quả và bản nháp **ở lại máy của họ**. Người hướng dẫn không chép, không chụp màn hình nội dung đề, không gửi qua Zalo, email hay ổ đám mây.
- Người hướng dẫn chỉ ghi **số đếm và thời gian** vào phiếu ở mục 6. Phiếu không chép công thức, không ghi tên trường, lớp hay học sinh.
- Sau buổi thử, giáo viên tự quyết giữ hay xóa thư mục làm việc.

Nếu đề có tên học sinh hoặc thông tin cá nhân, bỏ phần đó khỏi Word trước khi xuất PDF.

## 3. Chuẩn bị bản thử (người phát triển, trước buổi thử)

1. Build OCR Lab có tính năng công thức:

   ```powershell
   cd experiments\formula-review
   cargo build --release --locked --features formula-ort
   ```

2. Đóng gói bằng `.\package-experiment.ps1 -NodeExe <đường dẫn node.exe có chữ ký> -BuildName Gon-PDF-OCR-Lab-thu-giao-vien`.
   - **Kiểm trước:** script đang lấy thông báo giấy phép Rust bằng `cargo tree` **không có** `--features formula-ort`, nên có thể thiếu giấy phép của crate `ort` và các phụ thuộc của nó. Sửa script hoặc bổ sung tay `THIRD-PARTY.txt` trước khi đưa cho người khác. Có thể dùng subagent `license-auditor`.
3. Chuẩn bị riêng thư mục `formula-plusm-pack` theo [FORMULA-PACK.md](../experiments/formula-review/FORMULA-PACK.md). Chỉ cần `onnxruntime.dll`, `LICENSE`, `ThirdPartyNotices.txt`, `plusm-int8.onnx` và `vocab.json`, tổng khoảng 560 MB. Đối chiếu SHA-256 từng tệp. Chép bằng USB, không qua mạng xã hội.
4. Thử trọn ba lệnh ở mục 4 trên một máy sạch, bằng một đề mẫu tự soạn. Nếu được, dùng máy RAM 8 GB.
5. Gắn nhãn thư mục là **"Bản thử, không phát hành"**. Không đưa lên GitHub Release.

## 4. Lệnh chạy (người hướng dẫn gõ giúp)

Giáo viên xuất đề ra PDF bằng **Tệp → Lưu dưới dạng → PDF** trong Word. Không dùng Microsoft Print to PDF: ở vòng 7, gần như mọi công thức in bằng cách đó đều phải soát tay.

Từ thư mục bản thử, mỗi lần dùng **thư mục đầu ra mới**:

```powershell
.\gon-pdf-ocr.exe extract "D:\DeThu\de.pdf" ".\lam-viec\tach" --route --formula-check
.\gon-pdf-ocr.exe formula-plusm int8 ".\lam-viec\tach\crops" ".\lam-viec\cong-thuc.json"
.\gon-pdf-ocr.exe formula-check ".\lam-viec\tach" ".\lam-viec\cong-thuc.json" ".\lam-viec\soat"
```

Mở `.\lam-viec\soat\review.html` bằng Chrome hoặc Edge. Ghi riêng thời gian máy chạy ba lệnh; con số này không tính vào thời gian soát của giáo viên.

## 5. Kịch bản buổi thử (khoảng 60 phút)

Chia đề thành hai nửa có độ khó tương đương: nửa A và nửa B, mỗi nửa khoảng 10–15 công thức. Với giáo viên thứ nhất làm A bằng tay trước rồi B bằng OCR Lab. Với giáo viên thứ hai làm ngược lại, để bớt ảnh hưởng của việc đã quen đề.

| Phút | Việc |
|---:|---|
| 0–5 | Giải thích mục đích, xin đồng ý theo mục 2. Hỏi giáo viên thường làm gì khi nhận đề PDF cần sửa |
| 5–10 | Xuất PDF, chạy ba lệnh, trong lúc đó hướng dẫn màn soát bằng **một công thức không thuộc nửa A hay B** |
| 10–25 | **Gõ tay:** giáo viên gõ lại các công thức của một nửa vào Word trống, nhìn PDF, theo cách họ vẫn làm. Bấm giờ |
| 25–40 | **Soát:** với nửa còn lại, giáo viên soát trong `review.html`: duyệt, sửa, hoặc so ảnh rồi duyệt. Bấm giờ. Người hướng dẫn **không gợi ý** công thức nào sai |
| 40–50 | Người hướng dẫn cùng giáo viên so cả hai nửa với tệp Word gốc, đếm lỗi còn sót |
| 50–60 | Phỏng vấn ngắn, mục 7 |

Trong lúc soát, chỉ quan sát và ghi. Không giải thích thêm về trạng thái "Bắt buộc so ảnh" hay "Lệch" ngoài lời hướng dẫn ban đầu: một phần của buổi thử là xem giáo viên có hiểu các trạng thái này không.

## 6. Phiếu ghi (chỉ số, không nội dung)

Mỗi giáo viên một phiếu. Mã người thử: GV1, GV2…

| Mục | Gõ tay | OCR Lab |
|---|---:|---:|
| Số công thức trong nửa | | |
| Thời gian (phút:giây) | | |
| Số công thức sai sau khi xong, so với Word gốc | | |
| Trong đó, sai đổi nghĩa (dấu, mũ, tử/mẫu, phạm vi căn, số) | | |

Riêng phần OCR Lab:

| Mục | Số |
|---|---:|
| Thời gian máy chạy ba lệnh | |
| Công thức ở "Đã xác nhận" / "Bắt buộc so ảnh" / "Lệch" | / / |
| Công thức không có vùng (phải gõ thêm) | |
| Công thức giáo viên sửa | |
| **Công thức sai mà giáo viên vẫn duyệt** (ghi trạng thái lúc duyệt) | |
| Lần giáo viên bối rối hoặc hỏi về giao diện (ghi ngắn, không chép công thức) | |

Chỉ số quan trọng nhất là **công thức sai mà giáo viên vẫn duyệt**. Đây là mức an toàn thực khi có người soát. Benchmark không đo được con số này.

## 7. Câu hỏi phỏng vấn

1. Nếu làm cả đề, thầy/cô chọn cách nào? Vì sao?
2. Kết quả LaTeX có dùng được ngay trong công việc của thầy/cô không, hay cần đưa vào Word hoặc MathType? Nếu cần, thầy/cô đang mong định dạng nào?
3. Thầy/cô có hiểu vì sao một công thức bị khóa "Bắt buộc so ảnh" không? Việc phải tích "Đã so với ảnh" có phiền không?
4. Có lúc nào thầy/cô duyệt mà không thật sự nhìn ảnh không?
5. Thầy/cô thường nhận đề PDF từ đâu, và PDF đó được tạo bằng cách nào (Word, scan, máy chụp)?

## 8. Đọc kết quả và quyết định

Với 2–3 giáo viên thì không tính phần trăm hay khoảng tin cậy. Đọc từng phiếu và ghi lại nhận định.

| Thấy gì | Hướng tiếp |
|---|---|
| Soát nhanh hơn gõ tay rõ rệt, không có công thức sai được duyệt | Làm tiếp: xuất ra định dạng giáo viên dùng (câu 2), rồi mới tính đến bản phát hành |
| Nhanh hơn nhưng có công thức sai được duyệt | Xem trạng thái lúc duyệt. Nếu sai ở "Đã xác nhận", đây là lỗi an toàn, phải sửa trước mọi việc khác. Nếu ở "Bắt buộc so ảnh", phải xem lại giao diện so ảnh |
| Không nhanh hơn, hoặc LaTeX không dùng được | Dừng mở rộng phần công thức. Tập trung vào phần chữ và các tính năng PDF đã chắc chắn |
| Đề giáo viên nhận được chủ yếu là scan hoặc ảnh chụp | Đây là bài toán khác: phải dựng benchmark mới cho OCR nguyên trang, không suy từ kết quả vòng 7 |

Ghi tóm tắt vào `benchmarks/ocr/user-trial/` nếu muốn lưu vào repo. Chỉ ghi phiếu số và nhận định, không ghi nội dung đề, tên người hay tên trường.
