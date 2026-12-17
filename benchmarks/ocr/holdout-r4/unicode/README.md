# PDF Unicode từ Microsoft Word

Tám trang tự soạn, mỗi trang một công thức Equation thật (OMML), không phải ảnh công thức, và bốn vùng chữ. Công thức có căn, phân số, dấu âm, mũ, chỉ số, Hy Lạp và dấu phẩy thập phân. Kiểm Word thấy 8 đối tượng OMath. Các phép thử không đọc nội dung do OCR sinh.

- Tạo DOCX bằng Python 3.12 và python-docx 1.2.0 (MIT, công cụ dựng mẫu sẵn trên máy). Xuất bằng Microsoft Word 2024 x64 16.0.17932.20670, trên Windows 11. Font được Word dùng: Cambria, Cambria Bold, Cambria Math.
- DOCX, PDF có font do Word nhúng và ảnh rà bố cục chỉ giữ **cục bộ** trong thư mục bị git bỏ qua. Không phân phối font Windows. Hash của bản PDF gốc nằm trong `expected-unicode.json`; Word gắn thời điểm xuất nên không coi lần xuất lại là cùng byte.
- Chữ và LaTeX chuẩn lấy từ nội dung tự soạn trong `generate.py`. Khung trang dùng điểm PDF (1/72 inch), gốc trái trên. Dùng trình đọc PDF cục bộ PyMuPDF 2.1 / MuPDF 1.28.6 đã cài để xác minh chữ nguồn và xác định biên hình học, không làm phụ thuộc cho EXE. Nhãn không được tạo bởi bộ lấy chữ Rust, OCR hay model sẽ đem chấm.

```powershell
$dir = 'experiments/formula-review/target/r4-sealed/unicode'
python benchmarks/ocr/holdout-r4/unicode/generate.py create $dir
& benchmarks/ocr/holdout-r4/unicode/export-word.ps1 $dir
python benchmarks/ocr/holdout-r4/unicode/generate.py seal $dir
Get-FileHash "$dir/word-omml.pdf" -Algorithm SHA256
```

Ba bước ghi tệp mới, không ghi đè. Để dựng lại kiểu mẫu, dùng thư mục trống khác. Không dùng bản xuất mới thay cho PDF có hash đã khóa trong phép đo chính thức.
