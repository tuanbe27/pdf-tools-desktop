# Gói công thức +M (Windows x64, tùy chọn)

Gói này **không đi kèm ZIP mặc định**. OCR Lab không tải hoặc cập nhật gói qua mạng. Người dùng phải tự cung cấp đúng các tệp đã được kiểm chứng, đặt vào thư mục `formula-plusm-pack` ngay cạnh bản EXE có feature `formula-ort`.

| Tệp cố định | Byte | SHA-256 |
|---|---:|---|
| `onnxruntime.dll` | 20.602.168 | `348c3d29d6995eee37e3451825eaddb7ea7400be3afda6ca2286b12bc775f042` |
| `LICENSE` | 1.094 | `c250d6278f0b47a6439fb7592b08b58a55eb9f535aa49a1db63211c3f982b674` |
| `ThirdPartyNotices.txt` | 341.120 | `bf8073fd6a112ac2a656bb60799652127e881689e51d37ad20df446cd5188b2d` |
| `plusm-fp32.onnx` | 720.108.668 | `1cad8bae0dc02c17bfb9a56221dba5f26c205180f8b798f0c22fba05e623e94b` |
| `plusm-int8.onnx` | 540.052.676 | `e7b3430185f01b293b3aca3ef7bfcbf38a325406ed5493f35aa4f0141a061464` |
| `vocab.json` | 523.939 | `2c5eefd1921bcf78e8947a2d37ba689dfd98c78d2c10795014abf5b54dfd3dd0` |

Nguồn runtime: [gói Microsoft ONNX Runtime 1.32.0 Windows x64](https://github.com/microsoft/onnxruntime/releases/download/v1.32.0/onnxruntime-win-x64-1.32.0.zip), 96.945.131 byte, SHA-256 gói `aaa1d04fcf86bd31e84b90bc0cbde80e632bd0720dcc5d8ba05c4fe45c09d127`, GIT_COMMIT_ID `fab30a46491a40f5e4c968b80e8a59acbbb91b53`. Từ thư mục gốc trong ZIP, đặt nguyên byte `LICENSE` (MIT), `ThirdPartyNotices.txt` và `lib/onnxruntime.dll` vào thư mục gói. Ngoại lệ 20 MB chỉ dành cho đúng DLL trên. Runtime sử dụng thư viện phụ thuộc có sẵn trong Windows System32, không dò PATH hoặc nạp DLL phụ cạnh tệp EXE.

Model là [PP-FormulaNet_plus-M chính thức, revision 712e6e2e4c313b1ea163be5c350127b82662c58d](https://huggingface.co/PaddlePaddle/PP-FormulaNet_plus-M/tree/712e6e2e4c313b1ea163be5c350127b82662c58d), Apache-2.0; không chấp nhận bản S hoặc tài sản khác chỉ đổi tên. [Nguồn PaddleOCR](https://github.com/PaddlePaddle/PaddleOCR) và bản chuyển ONNX/INT8 dùng trong [thử nghiệm vòng 3](ort-probe/README.md). SHA-256 `inference.yml` nguồn để dựng từ điển: `87b5f3d7f2b2fe553627d77b37f496608ca150ebd0ef62d362591edca47b5538`. Lưu đúng tệp thông báo bản quyền theo nguồn model khi phân phối; kho mã này không phân phối model, DLL hoặc từ điển. Chỉ cần tệp ONNX của biến thể sẽ chạy.

Đối chiếu gói bằng `Get-FileHash -Algorithm SHA256 -LiteralPath <tệp>`. Bản EXE kiểm kích thước và SHA-256 trước khi nạp model/DLL, giữ các tệp ở chế độ chỉ đọc trong lúc chạy, từ chối liên kết/reparse point, và từ chối chạy khi còn dưới 2 GiB RAM vật lý.
