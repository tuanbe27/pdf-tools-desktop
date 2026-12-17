# Đối chiếu codec công thức +M trên tập dev

Chỉ đo codec Rust ở đây, **không gọi ONNX Runtime** và không dùng holdout vòng 4. Tập dev là 36 PNG công thức gốc, mỗi PNG đối chiếu một tensor `f32` thu ở vòng 3. Tensor tham chiếu dùng PaddleX 3.3.13, Pillow 11.3.0, OpenCV 4.10.0.84 và NumPy 1.26.4 theo pipeline +M; lệnh đối chiếu là test trong `formula_codec.rs`. Máy đo: Windows x64 build 26100, Ryzen 7 8845HS, Rust 1.100.1 release. Ước lượng RAM/thời gian suy luận thuộc phép đo chế độ công thức riêng, không suy từ test codec.

## Tensor đầu vào

| Phiên bản codec dev | Kích thước / mẫu | Sai lệch tuyệt đối lớn nhất | Giá trị sai lệch > 10⁻⁵ | Kết luận |
|---|---|---:|---:|---|
| Thử ban đầu, làm tròn trung bình hữu tỉ | 36 × 147.456 | 0,022564173 | 8.880 | Không chọn |
| Rust cuối, hệ số nghịch đảo 24 bit khi thu nhỏ theo diện tích | 36 × 147.456 | 0,022563681 | 7 trên 5.308.416 | Chọn; chưa khớp từng giá trị |

| Ảnh dev có chênh > 10⁻⁵ ở phiên bản cuối | Số giá trị | Sai lệch tuyệt đối lớn nhất |
|---|---:|---:|
| M05-formula-clear | 1 | 0,013244867 |
| P01-formula-clear | 3 | 0,013244880 |
| P06-formula-scan | 3 | 0,022563681 |

33/36 mẫu còn lại có sai lệch tuyệt đối tối đa 0,000000477. Một kiểm tra Python/Pillow 13.0.0 độc lập trên ba ảnh dev trên đã cô lập nguyên nhân: ở bước bicubic sau khi giảm kích cỡ nguyên, dùng đầu mút phân số f64 khác Pillow lần lượt 1, 3 và 9 giá trị kênh RGB; làm tròn đầu mút về f32 cho 0 sai lệch kênh RGB với Pillow trong đối chứng đó. Phiên bản Rust đã đo giữ nguyên f64; không lấy đối chứng Python này làm kết quả Rust hay khẳng định số token sinh ra không đổi.

## Giải mã token

| Bộ token thô đã lưu từ vòng 3 | LaTeX Rust khớp từng byte với PaddleX | Phạm vi |
|---|---:|---|
| +M FP32, 36 vùng dev | 36/36 | Cùng một chuỗi ID đầu vào |
| +M INT8, 36 vùng dev | 36/36 | Cùng một chuỗi ID đầu vào |

Rust ghép byte ByteLevel trước khi giải UTF-8, bỏ token đặc biệt và dừng ở EOS. Hậu xử lý có đối chiếu khoảng trắng và nhóm CJK của vendor, không dùng `ftfy` để đoán chữ Unicode bị hỏng. Hai kết quả 36/36 chỉ chứng minh giải mã **cùng token** trên bộ dev; không phải tỷ lệ nhận đúng công thức, độ khớp model đầu-cuối hay dữ liệu holdout.

## Chạy lại

Từ thư mục `experiments/formula-review`, đặt:

- `GON_CODEC_DEV_PNG`: thư mục `benchmarks/ocr/crops`.
- `GON_CODEC_DEV_TENSORS`: thư mục 36 tensor tham chiếu, tạo bằng `ort-probe/prepare_tensors.py` với PaddleX ngoại tuyến, `--count 36`.
- `GON_CODEC_DEV_VOCAB`: đường dẫn tới `formula-plusm-pack/vocab.json` đã kiểm mã băm.
- `GON_CODEC_DEV_REFERENCE`: thư mục chứa các cặp `ort-plusm-{fp32,int8-hoist}-original36-{tokens,predictions}.json` đã lưu.

```powershell
cargo test --release --locked --offline -j 1 --features formula-ort formula_codec -- --nocapture
```

Nếu không đặt biến cho một đối chứng dev, test tương ứng bỏ qua phép đo và vẫn chạy các unit test tổng hợp. Không commit model, DLL, tensor hoặc vocab. Không điều chỉnh dự đoán hay dùng bộ holdout để chọn cấu hình.
