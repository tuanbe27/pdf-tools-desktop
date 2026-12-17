# Vòng 4 · DEV lớp chữ TCVN3 / VNI

**Không dùng holdout R4.** Bộ DEV do script [legacy_pdf_dev.py](../../../experiments/formula-review/tests/legacy_pdf_dev.py) tự tạo: 10 trang, không lấy lời từ holdout, không lấy dữ liệu học sinh. PDF thử luồng trích byte trên các phông đơn định danh theo bảng mã và các ca lỗi; không dùng bộ DEV nhỏ này để suy ra tỷ lệ ngoài mẫu hay độ chính xác với mọi PDF do ứng dụng thật xuất.

## Bảng mã và quyết định

- Đối chiếu đủ **134/134** giá trị ký tự ngoài ASCII cho từng bảng mã bằng [bảng byte độc lập](../../../experiments/formula-review/tests/fixtures/legacy-byte-reference.tsv). Nguồn đối chiếu: [UniKey](https://www.unikey.org/) 4.6 RC2 Build 230919 đã có trên máy từ trước, EXE SHA-256 b732b1c198e7b0ebfcb0ef2f5d99f1888b5900460c1fa36ea27d47e8386684b1. Chỉ ghi sự kiện giá trị byte, không sao chép mã nguồn, cài thêm phụ thuộc hay phát hành tệp UniKey.
- Ưu tiên ánh xạ ToUnicode hợp lệ. Chỉ đoán định dạng dựa vào tên phông **.Vn… / VNI-…** với phông đơn chữ và không có ToUnicode; bỏ tiền tố subset chính xác 6 chữ hoa + dấu cộng. TCVN3 mặt chữ H cho phép khôi phục chữ hoa có dấu dùng chung byte; không tự viết hoa ASCII. Không dùng tên phông để suy mã từ CID.
- VNI ghép cặp hợp lệ cùng lệnh PDF trước sắp xếp hình học; giữ riêng độ tiến từng byte theo PDF, gồm dấu có độ tiến bằng 0. Hai đoạn liền kề trong `TJ` có dịch nhỏ vẫn có thể ghép. Nếu không có bằng chứng, chẳng hạn cặp bị ngắt bởi lệnh khác/đoạn dịch lớn, byte lạc hoặc sai hoa thường, chưa ghép và đánh dấu cần OCR.
- `layout.json` và `predictions.json` lưu bản trích chữ thô để chẩn đoán. Hộp glyph là hộp độ tiến **từ nhìn thấy**, không phải dump byte theo PDF: khoảng trắng có thể được giữ ở dạng ngắt từ, cặp VNI ghi chung `code_hex` và hộp/chỉ số byte đầu, không có geometry riêng của dấu chồng. PDF đầu vào không bị sửa; `source_sha256` cho phép đối chiếu đúng nguồn.
- Dòng nghi hỏng có `source: ocr-text` và `status: pending-ocr`, hiện lý do nhưng không đưa chuỗi hỏng vào bản đọc/duyệt trong HTML. Bước 3 đánh dấu **chờ** OCR, chưa có nhận dạng ảnh. ToUnicode có vẻ đọc được nhưng chứa chữ ngôn ngữ khác, một số ánh xạ sai vẫn không thể xác định tự động từ tên phông hoặc mã ký tự.

## Kết quả DEV Windows

Windows 11 build 26100 x64, AMD Ryzen 7 8845HS, CPython 3.12.10, lopdf 0.38.0. Chạy đúng CLI `extract` trên cùng một PDF dev; SHA-256 nguồn 270a469c081b806ec9cacabb6bb5fe66bb60a520a0986a2ca0ff7b336f178ded. So trước/sau chuyển mã, không OCR, không hậu xử lý theo lời giải, không dùng mạng. Khớp dòng theo chuỗi Unicode; CER theo Levenshtein từng dòng, không tính ký tự xuống dòng.

| Nhóm | Trước: khớp dòng (Wilson 95%) | Trước: lỗi ký tự | Sau: khớp dòng (Wilson 95%) | Sau: lỗi ký tự |
|---|---:|---:|---:|---:|
| TCVN3 | 0/3 (0%–56,15%) | 18/55 | 3/3 (43,85%–100%) | 0/55 |
| VNI | 0/3 (0%–56,15%) | 26/49 | 3/3 (43,85%–100%) | 0/49 |
| ToUnicode hợp lệ dù tên phông legacy | 1/1 (20,65%–100%) | 0/3 | 1/1 (20,65%–100%) | 0/3 |
| ASCII mã đơn đã khai báo | 1/1 (20,65%–100%) | 0/11 | 1/1 (20,65%–100%) | 0/11 |

Định tuyến đúng nguồn theo nhãn từng trang: **2** trang `text-layer-converted`, **2** trang `text-layer`, **6** trang `ocr-text` chưa chạy OCR (CMap hỏng, CID không ánh xạ, dấu hiệu mojibake, byte dấu lạc, trang trống và dấu bị tách bằng bước dịch TJ lớn). HTML chứa 14 dòng, 6 dòng chỉ thông báo; đã kiểm tra các dòng đó không chứa chữ hỏng dưới dạng nội dung người dùng có thể duyệt.

| Cấu hình (3 tiến trình độc lập) | p50 (ms/lượt 10 trang) | P95 nearest-rank | Windows PeakWorkingSet tối đa |
|---|---:|---:|---:|
| EXE bước 2, không đổi mã | 24,366 | 135,185 | 9.039.872 B |
| EXE bước 3, định tuyến và đổi mã | 24,819 | 179,401 | 9.129.984 B |

Đây là thời gian đầu-cuối đọc PDF và ghi JSON/HTML, gộp chi phí khởi động tiến trình; không có lượt nạp model. P95 ở 3 lượt là max, không đủ để suy rộng hiệu năng. RAM là đỉnh tuyệt đối của tiến trình con EXE qua K32GetProcessMemoryInfo, không gồm Python. Ba lượt cho từng cấu hình có cùng byte đầu ra layout/dự đoán. [Số đo và SHA của cả hai EXE](evidence/timing.json) chỉ nhận diện artefact đã chạy, không phân phối EXE.

## Chấm lại

```powershell
python -B -X utf8 experiments/formula-review/tests/legacy_pdf_dev.py --score-only --out benchmarks/ocr/r4-legacy-dev/evidence
```

Giữ [nhãn](evidence/labels.json), [điểm](evidence/score.json), [dự đoán trước](evidence/baseline/predictions.json), [dự đoán sau](evidence/candidate/predictions.json), layout của cả hai và timing. Chấm lại dùng layout đã lưu; không gọi EXE, không sửa tay dự đoán.
