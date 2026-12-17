# Hướng D: PP-OCRv5 Latin ONNX (chẩn đoán, không đưa vào EXE)

Chạy cục bộ trên Windows 11 build 26100, Ryzen 7 8845HS. Mỗi cấu hình/mỗi bộ dùng một tiến trình mới, một session CPU, một thread intra/inter-op. Khóa SHA-256 trước khi nạp model. Không dùng API, không sửa dự đoán, không đọc holdout-r3. Số dưới đây là số đo của dự án, không lấy từ hãng.

| Bộ dev | Tiền xử lý trước bộ nhận dạng dòng | Chính xác clear / scan | CER clear / scan (%) | Nạp model / vùng đầu (ms) | Median / P95 vùng sau (ms) | RSS đỉnh lấy mẫu (MiB) |
|---|---|---|---|---|---|---|
| Regression 36 | Toàn vùng | 0/18 · 0/18 | 93.6978 · 93.8497 | 58.80 · 58.92 | 25.60 · 28.69 | 88.008 |
| Regression 36 | Chiếu hàng/tách dòng, cắt lề | 0/18 · 0/18 | 11.4655 · 12.9841 | 55.43 · 76.44 | 84.44 · 108.97 | 100.027 |
| STEM 32 | Toàn vùng | 0/16 · 0/16 | 14.6774 · 54.6774 | 58.94 · 40.46 | 24.86 · 31.59 | 92.941 |
| STEM 32 | Chiếu hàng/tách dòng, cắt lề | 0/16 · 0/16 | 13.8710 · 12.7419 | 59.60 · 46.67 | 34.37 · 57.22 | 97.359 |

Đo thời gian vùng từ mở PNG đến hết giải mã, P95 nearest-rank loại vùng đầu. Thời gian nạp không gồm import Python hoặc kiểm SHA. RSS là working set của tiến trình Python/ORT lấy mẫu mỗi 10 ms, không phải peak tuyệt đối. `score.json` lưu Wilson 95%, số lỗi và nhóm lỗi theo từng chất lượng; không gộp hai bộ. Với tách dòng, tất cả vùng đều cho chuỗi nhưng vẫn không có vùng nào đúng hoàn toàn, so với 36/36 và 20/32 của EXE mặc định với `--scan` trên hai bộ tương ứng. Không đề xuất đưa Latin vào engine mặc định hoặc đóng gói thêm model/Python.

## Giới hạn bộ ký tự

Đầu ra ONNX có 838 lớp = 836 mục trong YAML + blank + dấu cách. Có Ω, Ω, µ, μ, Δ, ∆, ¹²³, √. Không có dấu kết hợp U+0300–036F, nhóm nguyên âm Việt mở rộng U+1EA0–U+1EF9 (ví dụ ấ, ộ, ễ, ỳ), hay ₀ ₁ ₙ; không thể tái tạo những ký tự đó bằng chuẩn hóa NFC. Một số ký tự toán có mặt trong bảng vẫn bị nhầm, không có căn cứ chọn model này cho ký hiệu. Tách dòng của cấu hình D chỉ hỗ trợ đầu vào cho cùng một model, không định tuyến theo lớp vùng giữa các engine.

## Đo/chấm lại

Từ root repo, dùng Python 3.12.10 với ONNX Runtime 1.32.0, NumPy 2.5.4, Pillow 12.1.1, PyYAML 6.0.3, psutil 7.2.2 (chỉ môi trường chẩn đoán). Tải đúng hai tệp từ [revision chính thức](https://huggingface.co/PaddlePaddle/latin_PP-OCRv5_mobile_rec_onnx/tree/89d3a50e2c27e2e7cceeab0e944c25c807d5db4f) vào thư mục ngoài repo. Chạy lại hoàn toàn offline. Với cấu hình chiếu hàng thêm `--projection` và chọn thư mục kết quả mới.

```powershell
python benchmarks/ocr/r3-text-d/run.py C:/scratch/paddle-latin regression36 C:/scratch/d-regression
python benchmarks/ocr/score.py --kind text C:/scratch/d-regression/predictions.json --out C:/scratch/d-regression/score.json
python benchmarks/ocr/r3-text-d/run.py C:/scratch/paddle-latin stem32 C:/scratch/d-stem
python benchmarks/ocr/score.py --kind text --expected benchmarks/ocr/vie-stem-holdout/expected.json C:/scratch/d-stem/predictions.json --out C:/scratch/d-stem/score.json
```
