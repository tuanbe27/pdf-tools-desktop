# Gọn PDF OCR Lab · bản thử Windows x64

Đây là công cụ riêng, chưa thay app [Gọn PDF 0.1](../../README.md). Lõi Rust chuẩn bị ảnh và trang soát; OCR chữ in tiếng Việt dùng một worker Tesseract.js. Không chạy AI API, không gửi ảnh lên mạng. Có thể nhập công thức LaTeX từ máy nhận dạng khác, nhưng EXE không nhận dạng công thức.

## Dùng thử

Xem [hướng dẫn trong ZIP](PORTABLE.md). Từ PowerShell ở thư mục đã giải nén:

    .\gon-pdf-ocr.exe ocr-vie "D:\Anh\dong-van-ban.png" ".\lan-1"

Mở `lan-1/review.html`. Ảnh nằm sẵn trong tệp, không cần máy chủ. Chạm ảnh để phóng to; đối chiếu chữ OCR, chỉnh lại rồi chọn **Duyệt và tiếp tục**. **Lưu bản nháp** tải JSON chứa cả bản gốc, bản đã sửa, dấu duyệt. Khi mở lại phải khớp mã câu, SHA-256 ảnh và kết quả gốc. Sau khi tự duyệt hết có thể xuất JSON, TXT UTF-8, Markdown, hoặc đoạn LaTeX (chỉ các vùng công thức). Sửa sau khi duyệt sẽ bỏ dấu duyệt của vùng đó. Không sửa PDF gốc, không tự lưu nháp, không tự biên dịch LaTeX và không có DOCX/Equation.

Với [36 dự đoán công thức đã lưu](../../benchmarks/ocr/formula/README.md), chạy lệnh từ gốc repo với đường dẫn EXE phù hợp:

    .\experiments\formula-review\target\release\formula-review.exe .\benchmarks\ocr\formula\predictions.json .\benchmarks\ocr\crops .\experiments\formula-review\soat-lai.html

Lệnh trên tương thích đầu vào của bản thử cũ: chỉ lấy ảnh công thức, bỏ khóa text nếu có. Dùng lệnh **review** của gói portable để trộn hai loại vùng: tạo thư mục chứa đúng các PNG cần soát; tên có `-text-` hoặc `-formula-`; JSON phẳng tên PNG bỏ đuôi → chuỗi. Không có key ảnh vẫn đưa vào trạng thái chưa có kết quả. Có thể lưu hoặc sửa tay; không tính điểm OCR từ bản đã duyệt.

Trong OCR mới, đầu vào là một PNG đã cắt hoặc thư mục có `*-text-*.png`. Kiểm tra thông tin PNG trước khi chạy; giới hạn 200 vùng, 8 triệu điểm ảnh và 2 MiB mỗi vùng, 32 MiB tổng, một worker. Dừng nếu tiến trình quá 300 giây. Rust dùng đường dẫn cố định tới Node và bộ OCR đi kèm, không dò chương trình trên PATH hay chạy lệnh từ nội dung tệp. Nếu lỗi, tiến trình có thể để lại thư mục kết quả mới, không ghi đè thư mục có sẵn. Mã nhận dạng có thể sai dấu hoặc ký hiệu. Chỉ xử lý ảnh/tài liệu có quyền dùng và không chia sẻ HTML hay nháp nếu chứa thông tin học sinh.

## Thử tùy chọn ảnh scan (Windows)

    .\gon-pdf-ocr.exe ocr-vie "D:\Anh\dong-van-ban.png" ".\lan-2-scan" --scan

Tùy chọn này thêm phóng ảnh 1,5× bằng GDI+ high-quality bicubic; không đổi mặc định. Phóng theo từng ảnh, giải phóng raster trước khi khởi động worker; dùng ảnh gốc trong trang soát và xóa ảnh phóng tạm sau OCR. Không nới giới hạn 8 triệu điểm ảnh sau phóng. Nếu ảnh đã rõ không cần bật. Nếu ảnh có ký hiệu và biểu thức, đối chiếu từng ký hiệu; công cụ không nhận dạng công thức trong đoạn chữ.

| Bộ ảnh cắt | Mặc định | 1,5× (tùy chọn) |
|---|---:|---:|
| Bộ mẫu ban đầu, ảnh rõ | 18/18 | 18/18 |
| Bộ mẫu ban đầu, scan mô phỏng | 16/18 | 18/18 |
| Bộ mẫu độc lập Toán–Lý, rõ | 10/16 | 10/16 |
| Bộ mẫu độc lập Toán–Lý, chữ nhỏ | 7/16 | 10/16 |

1,5× đã được chọn sau khi thử trên bộ ban đầu, nên 36/36 không phải kết quả ngoài mẫu. Bộ độc lập đạt 20/32 sau phóng, không đạt mục tiêu 90% trên văn bản Toán–Lý đa dạng. Mười dòng chữ thường khớp ở cả hai cỡ sau phóng; sáu dòng có nhiều ký hiệu/số thập phân vẫn sai ở cả hai cỡ. Đầu ra gốc và thời gian của lượt chạy 1,5× trên bộ ban đầu ở [windows-scan-1p5](evidence/windows-scan-1p5). Thời gian đo ngoài: phóng 0,282 s trước khi Node chạy; Node child 3,334 s; đỉnh RSS **lấy mẫu** của Node 126.107.648 B (~120,27 MiB). Không cộng con số RSS của Node với đỉnh của xử lý GDI+ chạy trước đó.

## Thử soát gợi ý theo ngữ cảnh

    .\gon-pdf-ocr.exe ocr-vie "D:\Anh\dong.png" ".\lan-3-goi-y" --scan --suggestions

`--suggestions` bật màn soát gợi ý; có thể dùng không có `--scan`. Chữ màu nền vàng là nơi có gợi ý hoặc điểm ký tự thấp, không phải lỗi đã chắc chắn. Chọn **Áp dụng** hoặc **Bỏ qua**, kiểm tra trên ảnh, rồi mới duyệt. Không tự thay kết quả chữ. Bản nháp và định dạng **JSON soát chi tiết** lưu OCR thô, gợi ý và trạng thái duyệt; JSON cũ giữ nguyên. Xem [bảng điểm và giới hạn trên hai bộ dev](../../benchmarks/ocr/r3-text-b/README.md).

Dòng trộn ký hiệu toán hoặc có nhiều ký tự chưa chắc có thể hiện nhắc so ảnh và cắt thủ công để soát công thức. Không tự phân vùng, đổi bộ nhận dạng hoặc sửa văn bản. Xem [bằng chứng replay bước F](../../benchmarks/ocr/r3-text-f/README.md).

## Benchmark OCR chữ mặc định, bản ZIP giải nén

Windows x64, Ryzen 7 8845HS; Node v24.13.1, Tesseract.js + core 7.0.0, gói vi 1.0.0, dữ liệu 4.0.0 (SHA-256 `a2732b8e9f701e727dc7ad131581dad23b99c116465d2b5748416de26bde4c5e`). Một lượt trên [bộ ảnh đề tự soạn](../../benchmarks/ocr/README.md), không đọc đáp án khi nhận dạng.

| Vùng | Khớp nguyên đoạn | CER |
|---|---:|---:|
| 18 ảnh rõ | 18/18 (100%) | 0/1.317 = 0% |
| 18 scan mô phỏng | 16/18 (88,89%) | 2/1.317 = 0,1519% |
| Tổng | 34/36 (94,44%) | 2/2.634 = 0,0759% |

- **Không đạt >90% cho riêng nhóm scan** và không suy ra mức 90% cho công thức hoặc đề thật. Hai lỗi P05 scan (“nhiêu” → “nhiều”) và A02 scan (“đồ thị” → “đồ. thị”).
- Khởi tạo worker 195,42 ms, Node từ trước khởi tạo đến sau dừng worker 2,6499 s, tiến trình con theo đồng hồ của Rust 2,742 s. RSS cao nhất **đã lấy mẫu** 126.771.200 B (~120,90 MiB), tiến trình Node gồm worker, mỗi 25 ms; không phải đỉnh tuyệt đối hay tổng RAM của Rust + trình duyệt. Dữ liệu thô và cách chấm trong [evidence](evidence/windows-preview).
- Chrome headless kiểm thử review ở 1366×768/768×1024/375×812, không kết nối HTTP(S). Kiểm thử gói ZIP đã giải nén với đường dẫn Unicode, một OCR thật và một dự đoán PP-FormulaNet-S lưu từ lượt benchmark; cả 4 tệp tải xuống đúng nội dung kiểm tra. Không mô phỏng đây là kiểm thử Word hay GUI gốc của 0.1.

## Dựng lại

Chạy từ gốc repo. Ví dụ với Rust GNU đã có trong thư mục riêng của dự án (hoặc thay phần PATH/CARGO_HOME bằng toolchain Rust Windows x64 đã cài):

    $p = (Get-Location).Path
    $r = Join-Path $p 'experiments\formula-review'
    $env:Path = "$p\.tooling\rustup\toolchains\stable-x86_64-pc-windows-gnu\bin;$p\.tooling\msys\mingw64\bin;$env:Path"
    $env:CARGO_HOME = "$r\target\cargo-home"
    $env:CARGO_TARGET_DIR = "$r\target"
    Set-Location $r
    cargo build --locked --release --offline -j 2
    cargo test --locked --release --offline -j 2
    python tests\smoke.py
    npm --prefix ocr ci --ignore-scripts --no-audit --no-fund
    .\package-experiment.ps1 -NodeExe 'C:\node-v24.13.1-win-x64\node.exe' -BuildName 'Gon-PDF-OCR-Lab-my-build'

Lần đầu, bỏ `--offline` để tải Rust crates; được cần mạng khi **dựng** gói, không cần khi **dùng**. Node phải là bản Windows x64 có chữ ký OpenJS và tệp LICENSE cạnh bên. Mã nguồn ngoài không bị đưa vào bản phát hành Gọn PDF 0.1. Các lưu ý: tài nguyên npm được khóa; chỉ gói model vi 4.0.0, giữ các biến thể WASM để Tesseract tự chọn theo CPU. Gói cho thử nội bộ; nếu công khai cần rà lại bản vá của phiên bản runtime, chữ ký và các thông báo giấy phép đi kèm.

Script đóng gói tự build offline và lấy giấy phép với cùng target/feature.
Thêm -FormulaOrt để đóng gói bản thử nghiệm có công thức; ZIP tùy chọn
không kèm bất kỳ model nào hay DLL. Đặt gói +M riêng theo
[FORMULA-PACK.md](FORMULA-PACK.md). Nếu cần OCR chữ, dùng đúng tệp vi
4.0.0 sẵn có từ gói mặc định, đặt vào
ocr/node_modules/@tesseract.js-data/vie/4.0.0/vie.traineddata.gz.
Gói mặc định vẫn kèm model vi như trước.

Xem [benchmark vòng 3](../../benchmarks/ocr/ROUND-3.md) cho các cờ thử nghiệm. Model fine-tune và ONNX công thức không nằm trong ZIP/EXE OCR Lab đã đóng gói.

## Kiểm chéo công thức PDF (thử nghiệm R6, Windows)

Tùy chọn này cần bản OCR Lab build với feature formula-ort và gói
+M INT8 đặt cạnh EXE như [FORMULA-PACK.md](FORMULA-PACK.md).
Không cần model cho bước lấy lớp chữ; không tải gì từ mạng.

1. Chạy `formula-review.exe extract INPUT.pdf NEW_ROUTE --route --formula-check`.
2. Từ `NEW_ROUTE/layout.json`, lấy đường dẫn `image` của các vùng
   `type == "formula"`. Sao chép đúng các PNG đó, không đổi tên hay nội
   dung, vào một thư mục mới dành riêng cho +M. Không thêm PNG ký hiệu.
3. Chạy `formula-review.exe formula-plusm int8 FORMULA_PNGS NEW_PLUSM.json`.
4. Chạy `formula-review.exe formula-check NEW_ROUTE NEW_PLUSM.json NEW_REVIEW`
   rồi mở `NEW_REVIEW/review.html`. Không dùng lại kết quả +M của một PDF
   khác: lệnh kiểm SHA-256 từng crop. Thư mục đích phải chưa tồn tại.

Màn soát giữ nguyên LaTeX +M, hiển thị riêng bản dựng từ glyph nếu
nhận được cấu trúc đầy đủ, và cảnh báo khi lệch ký tự hoặc cấu trúc.
Khi thiếu ánh xạ, màn soát ghi “chưa kiểm chéo”; người soát phải đối
chiếu ảnh. Khớp ký tự không chứng minh đúng vị trí tử, mẫu, dấu hay
mũ. App không tự sửa hoặc nhập đè văn bản gốc. Cờ thử nghiệm không
đổi hành vi của lệnh cũ hay Gọn PDF 0.1.
