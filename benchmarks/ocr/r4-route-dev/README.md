# Bước 4 · Dev định tuyến PDF và ảnh công thức

Các mẫu hoàn toàn tự soạn, độc lập với holdout, không chạy holdout. [Nhãn](expected.json), [dự đoán và số đo](../evidence/r4-route-dev). Bộ mới 4 trang: chữ nguyên bản, hai biểu thức, scan mô phỏng và trang có một dòng mất ToUnicode xen giữa hai dòng chữ tốt. Công thức phông Symbol dùng byte PDF 0x61/0x62/0x67; đã xem ảnh thật. Hai bộ PDF 01/02 cũ không có nhãn theo vùng của vòng 4, nên chỉ báo đường đi và tài nguyên, không lấy nhãn crop cũ chấm CER trang hoặc IoU.

## Kết quả

- Nguồn trang **4/4**, chữ khớp **10/11 (90,9091%)**, CER **1/419 (0,2387%)**, sai một dấu tiếng Việt. Thứ tự 11/11 vùng chữ. Khoảng Wilson 95% của 4/4: 51,0109%–100%; của 10/11: 62,2642%–98,3768%.
- Phát hiện công thức ngưỡng IoU ≥ 0,5: **precision 2/2 và recall 2/2**, Wilson 34,2380%–100% cho từng chỉ số. Không nhận dạng LaTeX trong bước này. Không suy rộng từ hai công thức.
- Chạy file EXE không có thư mục sidecar: tài liệu chữ + công thức vẫn được xử lý, **0 OCR**. Bộ mixed chỉ có **2 lượt OCR** (trang ảnh và dòng lỗi riêng); hai dòng tốt bao quanh giữ nguyên. So với ocr-vie --scan trên đúng hai ảnh đầu vào, predictions.json OCR thô khớp từng byte, không sinh dữ liệu gợi ý.
- PDF kiểm xoay 90° và CropBox lệch gốc: kích thước đầu ra 545×360 pt, 1 ứng viên, 0 OCR. Mẫu trắng là kiểm âm: OCR không trả dòng; không gán chữ hoặc vị trí mặc dù có ảnh trang.
- Pad raster 4 pt bị loại vì ảnh Symbol bình thường và xoay cùng có 15 pixel mực chạm mép. Pad **8 pt** kiểm lại trên 3 ảnh có nét mực, 0 pixel mực ở bốn mép; không sửa khung detector bbox_pt dùng để chấm. Không tuyên bố mọi ảnh khác đều không cắt nét.
- Nhận hình qua Do/Image XObject trực tiếp; chưa phân đoạn hình vector, Form lồng nhau, ảnh inline hoặc bảng. Không dò công thức trên trang scan thuần ảnh. Nhận diện bằng font/ký hiệu có thể bỏ sót hoặc đoán nhầm; ảnh công thức chỉ là ứng viên, chưa đo nghĩa.

| Lượt dev (không gộp) | Trang | Yêu cầu OCR | Ứng viên công thức | Đầu-cuối ms | Raster ms | Nạp Tesseract ms | OCR p50 ms | OCR P95 ms | RSS đỉnh tiến trình cha MiB | RSS đỉnh Node MiB |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| mixed | 4 | 2 | 2 | 1173.26 | 426.80 | 210.59 | 157.01 | 272.80 | 146.45 | 135.98 |
| native-formula-only | 2 | 0 | 2 | 293.71 | 249.42 | — | — | — | 121.14 | — |
| rotated-crop | 1 | 0 | 1 | 226.17 | 186.94 | — | — | — | 105.18 | — |
| blank | 1 | 1 | 0 | 672.38 | 168.71 | 152.97 | 146.76 | 146.76 | 109.41 | 122.71 |
| historical-text | 3 | 0 | 8 | 835.58 | 771.33 | — | — | — | 202.30 | — |
| historical-scan | 3 | 3 | 0 | 4933.77 | 795.38 | 173.61 | 1121.03 | 1137.08 | 222.55 | 189.46 |

Windows amd64, AMD Ryzen 7 8845HS w/ Radeon 780M Graphics, 14.83 GiB RAM. Windows-11-10.0.26100-SP0. Windows.Data.Pdf 144 dpi; Node 24.13.1, Tesseract.js/core 7.0.0, vie 4.0.0 và bicubic 1,5×. Cột cha là PeakWorkingSetSize từ Windows; cột Node là RSS lấy mẫu 25 ms, không cộng thành đỉnh chung. P95 nearest-rank, chỉ 1–3 yêu cầu/lượt. Wall đo cả tài liệu (route-timing.json), không chia đều để nhận là thời gian đo của mỗi trang. page_raster và ocr-timing lưu thời gian từng trang/vùng.

## Tái lập riêng trên dev

Từ gốc repo, sau khi đã build EXE và chuẩn bị bản cùng sidecar offline. Giữ bản gon-pdf-ocr.exe thứ hai ở thư mục mới không chứa ocr/ để kiểm ca không OCR. Fixture sinh bằng Python 3.12.10, PyMuPDF 2.1/MuPDF 1.28.6 cục bộ và Arial 7.07 của Windows (không đưa PDF hoặc font nhúng vào Git; chỉ sinh đích mới). Không thêm PyMuPDF vào runtime hay package.

    python benchmarks/ocr/r4-route-dev/generate.py --font "$env:WINDIR/Fonts/arial.ttf" --out experiments/formula-review/target/replay-r4-dev-input
    python benchmarks/ocr/r4-route-dev/check.py --exe <offline-exe> --no-sidecar-exe <exe-khong-ocr> --dev-input experiments/formula-review/target/replay-r4-dev-input --out experiments/formula-review/target/replay-r4-dev-output
    python benchmarks/ocr/score_r4.py --expected benchmarks/ocr/r4-route-dev/expected.json --group r4-route-dev --actual benchmarks/ocr/evidence/r4-route-dev/mixed/layout.json
