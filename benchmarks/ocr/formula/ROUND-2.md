# OCR công thức · vòng so sánh 2 (17/12/2026, UTC+7)

Mục tiêu trên 90% **chưa đạt một cách nhất quán**. Không đưa điểm nhận dạng của nhà phát hành vào bảng. Mọi số dưới đây từ vùng ảnh tự tạo đã cắt, không dùng đề của người dùng và không chạy API cloud OCR.

| Bộ ảnh công thức | Model | Khớp token | Giữ nội dung khi soát khác biệt trình bày |
|---|---|---:|---:|
| Bộ gốc, 18 rõ + 18 scan mô phỏng | PP-FormulaNet-S | 14/36 (38,89%) | 21/36 (58,33%) |
| Cùng 36 PNG gốc | PP-FormulaNet_plus-M | 18/36 (50%) | 30/36 (83,33%) |
| Bộ riêng STIX serif, 16 biểu thức × 2 chất lượng | PP-FormulaNet_plus-M | 12/32 (37,50%) | 30/32 (93,75%) |

Chấm token bỏ khoảng trắng, không đổi ký hiệu, số, hoa thường hay phép toán. Cột sau là soát tay dự đoán gốc và chỉ bỏ qua khác biệt trình bày đã xem. Không sửa dự đoán, không coi việc đổi dấu phẩy thập phân là hợp lệ. Bộ riêng khác biểu thức, phông và mức giảm nét; không phải đề thật, không chứng minh độ chính xác trên nguyên trang.

- Bộ gốc, +M: rõ 6/18 khớp token và 15/18 giữ nội dung; scan 12/18 và 15/18. P01/P06 đổi dấu thập phân, P04 nhầm `I` thành `1`, bản scan còn thêm gạch trên `U`.
- Bộ riêng, +M: rõ và scan đều 6/16 khớp token và 15/16 giữ nội dung. Cả hai ảnh H09 đổi `1,96` thành `1.96`. Không gộp hai bộ để công bố một con số chung.
- +L chưa có lượt hoàn chỉnh do máy chạy gián đoạn, không có điểm. Chưa đo OCR viết tay, tự tách vùng, bảng, thứ tự đọc nguyên trang, hoặc xuất Word Equation.

## Thời gian, RAM và cấu hình

Linux CPU AMD EPYC, 2 luồng, một ảnh/lần. +M trên bộ gốc: ca đầu gồm nạp model 15,17 s, trung vị các ca tiếp theo 3,56 s, P95 4,70 s, tổng 145,64 s; RSS cao nhất của tiến trình 1.300.720 KiB (1,24 GiB). Bộ riêng: ca đầu 13,68 s, trung vị 3,45 s, P95 4,70 s, RSS đỉnh 1.299.700 KiB. Các số không phải số đo trên Windows. Vì vậy không kèm +M vào ZIP Windows; bản EXE nhập dự đoán LaTeX để soát, không tự gọi +M hay OpenCode.

Phiên bản Python 3.12.16, PaddlePaddle 3.2.2, PaddleOCR 3.3.2, PaddleX 3.3.13. [Model card +M và revision Apache-2.0](https://huggingface.co/PaddlePaddle/PP-FormulaNet_plus-M/tree/712e6e2e4c313b1ea163be5c350127b82662c58d), đọc 17/12/2026. Mô hình `inference.pdiparams` 617.064.962 byte, SHA-256 `f16ef9b5c8227da70d3ec969a5195f4d62c1154427b883f4d6cff07633654041`, đối chiếu publisher LFS. Repo không chứa model hoặc runtime Python.

## Tái chấm và soát trên máy

Dự đoán thô +M cho bộ gốc là [predictions.plus-m.json](predictions.plus-m.json), 2.170 byte, SHA-256 `6ab412a83e49f9d4a11debd52af021f85fde5818ed45b7382cad4c70d9301706`.

Từ thư mục gốc dự án:

    python benchmarks/ocr/score.py benchmarks/ocr/formula/predictions.plus-m.json --kind formula

Có thể mở màn soát offline cho 36 công thức thông qua [Gọn PDF OCR Lab](../../../experiments/formula-review/PORTABLE.md). Cần dùng đúng ZIP cùng các tệp runtime kèm theo. Thư mục ảnh có cả vùng chữ, chương trình chỉ lấy các vùng công thức khi JSON chỉ có kết quả công thức.

Bản Windows đã kiểm: `Gon-PDF-OCR-Lab-preview4-windows-x64.zip`, SHA-256 `613c0516c39e799df9b9a61b8ce964bbdff68e465639d8da6d963756ae1e7049`. Xem riêng [bộ kiểm chữ tiếng Việt Toán–Lý](../vie-stem-holdout/README.md), không gộp điểm chữ với điểm công thức.
