# C · Huấn luyện thử Tesseract cho Toán–Lý

**Loại ứng viên, không gắn vào EXE.** Bản tinh chỉnh integer chỉ đúng **30/36** (17 rõ + 13 scan) ở bộ tiếng Việt vốn đạt 36/36; STEM **18/32** so với 20/32 bản hiện tại. Không chạy ứng viên trên holdout. Cả bản float trước huấn luyện và bản tinh chỉnh đều không đạt 90% trên STEM.

## Cách đo dev

Windows 11 x64 build 26100, Ryzen 7 8845HS, RAM 15.927.148.544 B; Node 24.13.1, Tesseract.js / core 7.0.0, một worker. Mọi mô hình dùng cùng tiền xử lý A `scan15`: GDI+ bicubic 1,5×, nền trắng, không viền bổ sung, PSM 6, không lexicon, không luật hậu xử lý. Giữ nguyên kết quả OCR thô. So sánh toàn bộ ba mô hình còn dùng cùng WASM **non-relaxed SIMD LSTM** trong bản sao riêng; mã chọn WASM tự động của EXE vẫn giữ nguyên. Trên lõi cố định, SHA-256 của từng raster đã tiền xử lý trùng nhau ở cả ba lượt trong từng bộ (36/36 và 32/32); không gộp bộ.

| Lõi | Mô hình | Bộ dev | Khớp rõ + scan | CER (lỗi/ký tự) | Nạp ms | Trung vị/P95 ms | RSS đỉnh B |
|---|---|---|---:|---:|---:|---:|---:|
| Tự động | current-int | regression36 | 18/18 + 18/18 | 0/2634 | 212.698 | 75.124 / 108.171 | 128516096 |
| Tự động | current-int | stem32 | 10/16 + 10/16 | 15/1240 | 150.541 | 30.949 / 46.145 | 128880640 |
| Tự động | finetuned-int | regression36 | 17/18 + 13/18 | 7/2634 | 150.258 | 74.118 / 107.913 | 118386688 |
| Tự động | finetuned-int | stem32 | 9/16 + 9/16 | 20/1240 | 173.444 | 30.303 / 43.432 | 115032064 |
| SIMD cố định | current-int | regression36 | 18/18 + 18/18 | 0/2634 | 174.759 | 72.855 / 110.303 | 129277952 |
| SIMD cố định | current-int | stem32 | 10/16 + 10/16 | 15/1240 | 88.658 | 30.063 / 43.954 | 126369792 |
| SIMD cố định | finetuned-int | regression36 | 17/18 + 13/18 | 7/2634 | 86.655 | 72.548 / 111.38 | 114216960 |
| SIMD cố định | finetuned-int | stem32 | 9/16 + 9/16 | 20/1240 | 84.754 | 30.48 / 45.916 | 107061248 |
| SIMD cố định | initial-float | regression36 | 18/18 + 18/18 | 0/2634 | 94.103 | 140.689 / 195.774 | 152621056 |
| SIMD cố định | initial-float | stem32 | 10/16 + 11/16 | 14/1240 | 89.657 | 58.948 / 80.385 | 149065728 |
| Tự động (relaxed SIMD) | initial-float | regression36, stem32 | Không có | Không có | Không ghi được | Không ghi được | Không ghi được |

RSS là giá trị lớn nhất **lấy mẫu mỗi 25 ms** của Node và worker chung tiến trình, không phải RAM đỉnh tuyệt đối hoặc RSS của PowerShell/GDI+. Trung vị/P95 tính trên tất cả thời điểm `recognize` sau khởi tạo model, tách nạp; P95 theo nearest rank. Thời gian này không gồm chuẩn bị ảnh, việc đó nằm riêng trong `timing.json`.

Ở cả hai bộ, bản float trên lõi tự động bị thoát mã 1 vì thiếu `_ZN9tesseract13DotProductSSEEPKfS1_i` trước khi lưu đầu ra. Thử 1 vùng dev để khoanh lỗi: `tesseract-core-lstm`, `tesseract-core-simd-lstm`, `tesseract-core`, `tesseract-core-simd` nhận dạng được; `tesseract-core-relaxedsimd` cũng thoát mã 1. Không suy điểm của một vùng thành kết quả bộ. Runner kiểm tồn tại/hash file model cố định trước khi tạo worker; đã kiểm thiếu model thì lỗi, không tạo đầu ra. Cấu hình mới chỉ dành cho phép đo, không phải cờ EXE.

## Nguồn và SHA-256 trọng số

| Mô hình | .traineddata (B) | SHA-256 |
|---|---:|---|
| current-int, đóng gói hiện tại | 7763728 | `164d9bed7e5a6444586d39434cc1adf4df976cfe23cffd6468e444c94703640a` |
| initial-float, base được duyệt | 12435550 | `b6b49293d95d0b6dbd8780174627e82c75be957b6f4ed9862155540d6b00bb45` |
| finetuned-int, bị loại | 1600514 | `78b9fb6f24a4a1ec778879274bc0c5a959dab2c6efaebc8ce37575e5f521402f` |

Bản gốc là [tessdata tag 4.0.0](https://github.com/tesseract-ocr/tessdata/tree/590567f20dc044f6948a8e2c61afc714c360ad0e), `int_mode=1`; bản giải nén trùng từng byte với gói npm hiện dùng (SHA-256 của gzip `a2732b8e9f701e727dc7ad131581dad23b99c116465d2b5748416de26bde4c5e`). Bản float là [tessdata_best](https://github.com/tesseract-ocr/tessdata_best/tree/e12c65a915945e4c28e237a9b52bc4a8f39a0cec), `int_mode=0`, cùng kiến trúc và iteration 2.163.300, được dùng thay thế riêng khi huấn luyện do model integer không thể tiếp tục train. Ứng viên đã xác minh `int_mode=1` sau `--convert_to_int`. Không commit hoặc phát hành các file trọng số này.

## Tái lập bước huấn luyện

Debian 13, Tesseract 5.5.0, Leptonica 1.84.1, GNU Make 4.4.1, Pillow 13.0.0, FreeType 2.14.3. Dùng [tesstrain](https://github.com/tesseract-ocr/tesstrain/tree/405346a3a67d8e4e049341d1da6a4b752e0b8351), tar SHA `8729180a0a774dee7f020717f8966efde30fe67b75dbfc0b35884a526d694e39`; [langdata_lstm](https://github.com/tesseract-ocr/langdata_lstm/tree/07930fd9f246622c26eb5de794d9212ceac432d3), chỉ lấy `Greek.unicharset`, `Latin.unicharset`, `radical-stroke.txt`. Tạo 576 ảnh/dòng hoàn toàn riêng bằng `generate-training.py`; không đọc dev hoặc holdout trong generator, không dùng từ các đề có sẵn. SHA-256 corpus (nối digest nhị phân theo tên tệp, đúng như generator): `fe7306458c64cea35f38213a99f552680dd4583e7fea665f4ada2f46b7fff181`.

```sh
python3 /path/generate-training.py "$work/synthetic" \
  --font /usr/share/fonts/truetype/dejavu/DejaVuSans.ttf \
  --font /usr/share/fonts/truetype/noto/NotoSans-Regular.ttf \
  --font /usr/share/fonts/truetype/liberation/LiberationSerif-Regular.ttf
cd "$tesstrain"
export OMP_THREAD_LIMIT=2 OPENBLAS_NUM_THREADS=1
make -j2 training MODEL_NAME=gon_vie_r3 START_MODEL=vie TESSDATA="$work/base" \
  DATA_DIR="$work/results" GROUND_TRUTH_DIR="$work/synthetic" \
  LANGDATA_DIR="$work/langdata-latin-greek" 'TESSERACT_SCRIPTS=Latin Greek' \
  MAX_ITERATIONS=1200 RANDOM_SEED=17
lstmtraining --stop_training --convert_to_int \
  --continue_from "$work/results/gon_vie_r3/checkpoints/gon_vie_r3_checkpoint" \
  --traineddata "$work/results/gon_vie_r3/gon_vie_r3.traineddata" \
  --model_output "$work/results/gon_vie_r3-int.traineddata"
combine_tessdata -l "$work/results/gon_vie_r3-int.traineddata"
```

Đã chạy 1.200 dòng/iteration với 747 lần cập nhật trọng số sau 2m13.161s cả dựng dữ liệu tesstrain; BCER huấn luyện 3,638%, **không phải điểm dev/holdout**. `merge_unicharsets` của tesstrain giữ bảng ký tự cũ và ký tự mới (NULL recoder 268 → 283). Font Windows không dùng.

- DejaVu Sans: SHA-256 `57f73e11f51999432bf7ab22ce55b6f945d5eca1bf824404cfa9ec2e3718c84e`.
- Noto Sans: SHA-256 `89c3c497f618fdaa0b2d1e98fef93582f28c71debd2c4a8cdf41f190ced2909d`.
- Liberation Serif: SHA-256 `9caef765d2e891c10dd73658894f01e660fe0c1c83e0bda7d6edf561d8f623d4`.
- Metadata Greek, Latin, radical-stroke: SHA-256 lần lượt `c491485b52424626035c76ca27e5fd4824367f03577c386020618ee8ad8aa842`, `2c5344876ec1edfc3187530949c76b93aab97c6031fa94a48bf85f40a3c7e128`, `9b441331169924e640233ae3abff9b4ac7019e33978a074c9d322f89afab1b89`.

## Tái đo/chấm

Tạo gốc model ngoài Git với ba thư mục `current-int/`, `initial-float/`, `finetuned-int/`, mỗi thư mục chứa duy nhất file cần đo với tên cố định `vie.traineddata`. Cài Tesseract.js từ package-lock hiện tại. Dùng PowerShell từ gốc repo:

```powershell
.\benchmarks\ocr\r3-text-c\measure-fixed-core.ps1 -NodeExe $node -Runtime $runtime -Models $models -NewOutput $new -TrainedSha '78b9fb6f24a4a1ec778879274bc0c5a959dab2c6efaebc8ce37575e5f521402f'
python benchmarks/ocr/score.py benchmarks/ocr/r3-text-c/evidence/fixed-simd/finetuned-int/regression36/predictions.json --kind text
python benchmarks/ocr/score.py benchmarks/ocr/r3-text-c/evidence/fixed-simd/finetuned-int/stem32/predictions.json --expected benchmarks/ocr/vie-stem-holdout/expected.json --kind text
```

Để đo tự động, gọi driver bước A với `-ModelVariant current-int`, `initial-float`, hoặc `finetuned-int -TrainedSha <sha>` và mỗi lần một thư mục kết quả mới. Trong evidence, `auto` là lõi tự động; `fixed-simd` là vòng so sánh đủ ba; các thư mục probe là thử một vùng. Xem thông báo giấy phép ở [THIRD-PARTY.txt](THIRD-PARTY.txt).
