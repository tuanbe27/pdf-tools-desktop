# Kiến trúc và API cục bộ

## Thành phần

| Điểm vào | Trách nhiệm |
|---|---|
| [src/main.rs](../src/main.rs) | Cửa sổ eframe/egui, chọn tệp, thứ tự trang và góc xoay trong bộ nhớ, chạy tác vụ nền, hiển thị kết quả. |
| [src/bin/pdf-tools-cli.rs](../src/bin/pdf-tools-cli.rs) | Tiến trình phụ trên Windows, nhận từng đối số riêng và chuyển cho `jobs`. |
| [src/lib.rs](../src/lib.rs) | Kiểm tra đầu vào; `lopdf` đếm và dựng cây trang; Windows.Data.Pdf vẽ trang; `image` xử lý PNG/JPEG; `save_new` tạo tệp mới. |

### Mở đề và xem trang

```mermaid
sequenceDiagram
    actor GV as Giáo viên
    participant UI as Cửa sổ
    participant BG as Luồng nền
    participant CLI as pdf-tools-cli
    participant OS as Windows.Data.Pdf
    GV->>UI: Mở tệp
    UI->>BG: Nhận tác vụ
    BG->>CLI: count
    CLI-->>BG: Số trang hoặc lỗi
    alt Đếm thành công
        BG->>CLI: render trang đầu
        CLI->>OS: Vẽ trang
        OS-->>CLI: Dữ liệu PNG
        CLI-->>BG: Ghi ảnh xem trước vào thư mục tạm
        BG-->>UI: Ảnh và danh sách trang
        UI-->>GV: Hiển thị đề
    else Tệp không hợp lệ
        BG-->>UI: Báo lỗi
    end
```

Chọn trang khác chỉ yêu cầu ảnh của trang đó. (Mỗi số trang trong giao diện bắt đầu từ 1.) Cửa sổ nhận kết quả qua kênh `mpsc`, chỉ nhận một tác vụ tại một thời điểm. Mỗi lần gọi chương trình phụ có giới hạn 80 giây, không phải 80 giây cho cả phiên mở đề.

### Lưu và chuyển đổi

```mermaid
flowchart TD
    A["Chọn thao tác"] --> B{"Đầu ra?"}
    B -->|PDF đã chỉnh hoặc gộp| C["Kiểm tra nguồn, chọn trang gốc và góc xoay"]
    C --> D["Dựng cây trang mới, không chụp lại toàn bộ PDF"]
    B -->|PDF từ ảnh| E["Giải mã JPG/PNG, nền trắng, nén JPEG, căn giữa A4"]
    B -->|Ảnh một trang| F["Vẽ trang, chuẩn hóa cạnh dài, xoay và mã hóa"]
    D --> G{"Đủ điều kiện và tên tệp còn trống?"}
    E --> G
    F --> G
    G -->|Có| H["Ghi tệp mới, báo vị trí"]
    G -->|Không| I["Báo lỗi, giữ nguyên nguồn"]
    H --> J["Mở lại, đối chiếu với bản gốc"]
```

**Hai loại dữ liệu:** sửa trang không biến nét chữ thành ảnh; PDF từ ảnh chứa ảnh JPEG chất lượng 94, không có lớp chữ OCR. Ảnh xem trước có cạnh dài mục tiêu 1.750 px, ảnh xuất bằng giao diện là 2.300 px. Thanh thu phóng chỉ thay cách xem.

## Tích hợp trên Windows

Có thể gọi crate `pdf_tools_desktop` từ Rust qua `count_pdf`, `render_page`, `photos_to_pdf`, `edit_pdf` hoặc `jobs`. Với chương trình khác, ưu tiên gọi CLI riêng để giới hạn thời gian và tách lỗi xử lý khỏi ứng dụng chính.

| Lệnh sau `pdf-tools-cli.exe` | Ý nghĩa |
|---|---|
| `count "Đề.pdf"` | Đọc số trang từ đầu ra chuẩn. |
| `render "Đề.pdf" hinh.png 2 1800 png` | Xuất trang 2, cạnh dài 1.800 px. Cạnh dài hợp lệ: 128–3.500 px; đuôi phải khớp định dạng. |
| `photos anh.pdf a.png b.jpg` | Tạo PDF từ hai ảnh theo thứ tự đối số. |
| `merge tong.pdf de.pdf loi-giai.pdf` | Nối PDF theo thứ tự đối số. |
| `edit "Đề.pdf" moi.pdf "3:1,1"` | Trang gốc 3 xoay phải 90°, tiếp theo là trang gốc 1. |

Trang tính từ **1**. Sau dấu hai chấm là số lượt xoay phải 90° từ **0 đến 3**, mặc định 0. Mã thoát 0 là thành công. Khi thất bại, đọc `stderr`, không coi việc tệp tồn tại là thành công.

Ví dụ Node.js trên Windows, chạy từ thư mục đã giải nén có tệp mẫu tự tạo `Đề.pdf`. Đây là mẫu tích hợp, chưa phải dịch vụ web.

```js
import { execFile } from 'node:child_process';
import { resolve } from 'node:path';
import { promisify } from 'node:util';

const { stdout } = await promisify(execFile)(
  resolve('pdf-tools-cli.exe'), ['count', resolve('Đề.pdf')],
  { timeout: 80_000, windowsHide: true, shell: false }
);
const pages = Number(stdout.trim());
if (!Number.isInteger(pages) || pages < 1 || pages > 240) {
  throw new Error('Số trang không hợp lệ');
}
console.log({ pages });
```

Trong ứng dụng thật, cố định vị trí chương trình đã kiểm tra và dùng thư mục dữ liệu riêng. Không nhận tên chương trình, đường dẫn tùy ý hoặc chuỗi lệnh từ trình duyệt.

## HTTP riêng, đề xuất sau bản thử

**Chưa có máy chủ hay endpoint đang chạy.** Nếu cần dùng chung cho web khác, đặt bộ xử lý Windows phía sau dịch vụ có xác thực, tách khỏi cửa sổ người dùng.

1. `POST /v1/jobs`: nhận tệp và thao tác theo danh sách cho phép. Kiểm tra hạn mức, loại tệp, số trang và quyền; trả `202` kèm mã tác vụ ngẫu nhiên. Không nhận đường dẫn máy chủ.
2. Tiến trình giới hạn CPU, RAM, thời gian và quyền truy cập chỉ làm trong thư mục riêng của tác vụ. Trạng thái: `queued → running → succeeded | failed`.
3. `GET /v1/jobs/{id}`: kiểm quyền sở hữu cho mỗi lần đọc. `GET /v1/jobs/{id}/result`: chỉ trả kết quả thành công cho đúng chủ, trước thời hạn xóa.
4. `DELETE /v1/jobs/{id}` hoặc hết hạn: dọn cả đầu vào, tệp tạm, đầu ra. Kiểm thử việc dọn sau lỗi và khi khởi động lại.

Mốc này cần chốt thời gian lưu, giới hạn và cách xác thực riêng trước khi mở mạng. Không tự động chuyển tài liệu trên máy sang web.
