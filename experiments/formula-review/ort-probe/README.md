# PP-FormulaNet: thử nghiệm Rust/ONNX Runtime có cờ riêng (R3 E)

Đây là công cụ benchmark độc lập, không tích hợp vào Gọn PDF 0.1 hay OCR Lab. Không đổi mặc định, không OCR qua mạng, không tải tự động và không đưa model vào Git. Kết quả Windows chỉ đo đường suy luận từ tensor đã chuẩn bị, **không phải toàn bộ quy trình OCR trên Windows**. Tiền xử lý và giải mã dùng thư viện Python của nhà phát hành. Không dùng holdout R3 cho thử nghiệm E này.

## Số đo trên bộ dev

Đơn vị thời gian: ms. Tách thời gian nạp model; p50/P95 bỏ vùng đầu; max tính cả vùng đầu. Thời gian vùng Windows đo đọc/copy tensor và chạy ORT, không phải thời gian chạy ORT riêng. Linux ghi RSS cực đại của tiến trình (KiB, gồm Python); Windows ghi PeakWorkingSetSize tuyệt đối trước khi ghi báo cáo (byte). Ngân sách: 5.000 ms/vùng và 700 MiB. Điểm trên 36 vùng công thức dev gốc; không sửa kết quả bằng tay hoặc gộp các bộ.

| Model / đường chạy | Vùng | Khớp thô / chuẩn hóa | Nạp | p50 | p95 | max | RAM đỉnh |
|---|---:|---:|---:|---:|---:|---:|---:|
| S FP32 Windows native, chỉ tensor | 36 | 14/36 / 14/36 (token giống Linux) | 942,86 | 174,63 | 418,87 | 443,66 | 663.519.232 B (632,781 MiB) |
| +M FP32 Windows native, thử ngân sách | 3 | không chấm | 2094,07 | — | — | 972,46 | 1.373.339.648 B (1309,719 MiB) |
| +M FP32 Linux CPU | 36 | 18/36 / 22/36 | 6744,17 | 1040,26 | 1436,12 | 1552,84 | 1.786.368 KiB |
| S INT8 Linux CPU, chuyển hằng số | 36 | 13/36 / 13/36 | 565,03 | 205,31 | 270,88 | 312,99 | 882.012 KiB |
| +M INT8 Linux CPU, chuyển hằng số | 36 | 18/36 / 22/36 | 2180,79 | 918,32 | 1267,98 | 1310,42 | 1.444.252 KiB |
| +M INT8 trực tiếp Linux CPU (no-op) | 36 | 18/36 / 22/36 | xem JSON | 893,93 | 1501,36 | 1534,74 | 1.789.960 KiB |
| S/+M FP16 Linux CPU; S cũng thử Windows CPU | 0 | — | — | — | — | — | không nạp được (kiểu Cast.5) |

S và +M FP32 cho cùng văn bản thô như Paddle đã lưu trên 36/36 vùng gốc. Token int64 của S Windows cũng giống S Linux 36/36. Đó là phép so sánh đầu ra, không phải độ chính xác. S FP32: rõ 6/18 và scan 8/18; S INT8 thực: 6/18 và 7/18, văn bản thô giống S FP32 32/36. +M INT8 thực giữ nguyên cả 36 đầu ra thô so với FP32. Tiến trình S FP32 Linux chạy thêm 32 vùng STIX dev riêng của vòng 2, vì vậy RAM đỉnh 987.788 KiB bao trùm hai lượt, không phải RAM riêng một bộ. Windows chỉ dùng bộ gốc; phép thử RAM +M gồm 3 vùng đầu của bộ gốc.

+M FP32 vượt RAM trên Windows nên dừng sau ba vùng. +M INT8 thực cũng vượt RAM trên Linux; **chưa đo Windows INT8**. S chỉ đạt ngân sách tài nguyên ở đường tensor, chưa đạt 90% độ chính xác; giữ thử nghiệm sau cờ. Không đo tìm kiếm beam hoặc tiền xử lý khác.

INT8 trực tiếp không lượng tử hóa được trọng số: exporter dùng node Constant thay initializer (S có 1.253 Constant và không có initializer); không sinh MatMulInteger. Sau khi chuyển hằng số sang initializer trong đúng phạm vi đồ thị, S sinh 22 và +M sinh 62 MatMulInteger. Lượt INT8 trực tiếp của S bị ngắt, không báo thời gian. FP16 tạo được tệp nhưng ORT CPU từ chối khi nạp.

Máy Windows: Ryzen 7 8845HS, Windows 11 build 26100, ORT CPU x64 intra-op 2/inter-op 1, Rust 1.100.1 x86_64-pc-windows-gnu release. Số Linux là số đo riêng, không phải ước tính RAM Windows. Dự đoán, thời gian, token và lỗi thực tế nằm trong evidence/. Chấm lại bộ gốc bằng lệnh dưới đây; dùng predictions-original36.json cho S FP32.

    python benchmarks/ocr/score.py PATH_TO_PREDICTIONS.json --kind formula --out NEW_SCORE.json

## Chạy lại ngoại tuyến

Xác minh nguồn và SHA-256 trong THIRD-PARTY.txt trước. Khóa bộ ảnh và cấu hình trước khi đo. Môi trường export: Paddle 3.2.2 / PaddleX 3.3.13 / Paddle2ONNX 2.1.0 / ONNX 1.17.0 / Polygraphy 0.49.26. Môi trường lượng tử hóa: ONNX Runtime 1.32.0 / ONNX 1.20.1 / onnxconverter-common 1.16.0. Python 3.12.16, NumPy 1.26.4, Pillow 11.3.0, OpenCV 4.10.0.84, Tokenizers 0.22.2. Xác minh wheel Linux tải sẵn theo wheel-provenance.json. Không cấp mạng lúc nhận dạng.
    paddle2onnx --model_dir VERIFIED_DIR --model_filename inference.json --params_filename inference.pdiparams --save_file NEW.onnx --opset_version 19 --enable_onnx_checker True --optimize_tool None
    python variant.py fp16 FP32.onnx NEW_FP16.onnx
    python variant.py int8 FP32.onnx NEW_INT8_NOOP.onnx
    python hoist.py FP32.onnx NEW_INT8.onnx

Windows PowerShell (run in the crate directory, supply a directory containing exactly the development formula PNGs (pattern *-formula-*.png) and an existing verified vendor artifact directory):

    $env:PADDLE_PDX_DISABLE_MODEL_SOURCE_CHECK = 'True'
    $env:HF_HUB_OFFLINE = '1'
    $env:ORT_DISABLE_TELEMETRY = '1'
    cargo build --locked --offline --release --features formula-ort
    python prepare_tensors.py NEW_TENSORS CROPS_DIR --count 36
    target/release/gon-pdf-ort-probe.exe --bench-dev-ort s-fp32 NEW_TENSORS NEW_TOKENS.json
    python decode_tokens.py s VERIFIED_DIR/inference.yml NEW_TOKENS.json NEW_PREDICTIONS.json


Đặt DLL CPU của SDK Windows và model đã xác minh trong thư mục formula-runtime cạnh EXE (xem tên tệp trong mã). Thư mục CROPS_DIR chỉ chứa đúng ảnh công thức của lượt đo, tên theo mẫu *-formula-*.png. Chương trình chỉ chạy khi có cờ rõ ràng, mã model trong danh sách, tối đa 128 tensor hữu hạn và đường dẫn đầu ra mới; không tự tải hoặc sửa tệp gốc. Mỗi cấu hình chạy tiến trình mới. Build mặc định không bật ORT.

Nguồn: [Paddle exporter PIR](https://github.com/PaddlePaddle/Paddle2ONNX/pull/1523), [lượng tử hóa ORT](https://onnxruntime.ai/docs/performance/model-optimizations/quantization.html), [tắt telemetry ORT](https://github.com/microsoft/onnxruntime/blob/v1.32.0/docs/Privacy.md), [bộ đếm RAM Windows](https://learn.microsoft.com/en-us/windows/win32/api/psapi/ns-psapi-process_memory_counters).
