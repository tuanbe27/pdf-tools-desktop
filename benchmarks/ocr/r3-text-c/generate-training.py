"""Generate an independent, deterministic OCR R3-C training corpus (not an evaluation suite)."""
from __future__ import annotations

import argparse
import hashlib
import random
import unicodedata
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

TEMPLATES = (
    "Điện kế báo {a} Ω khi kim quay về phía trái.",
    "Đọc sóng phản hồi tại thời điểm {a},{b} µs.",
    "Giá đỡ nhỏ dịch {a} µm sau khi chỉnh vít.",
    "Cáp dẫn có điện trở {a},{b} kΩ ở nhiệt độ phòng.",
    "Khi chạy thử, gia tốc đo được {a},{b} m/s².",
    "Thể tích hộp kín ban đầu bằng {a},{b} cm³.",
    "Nhiệt độ của buồng đo hạ đến {a},{b} °C.",
    "Biến thiên ΔT = {a},{b} °C ở vỏ thép.",
    "Áp kế số ghi {a}·{b} Pa lúc cân bằng.",
    "Lấy π ≈ {a},{b} để tìm độ dài cung đã tô.",
    "Đo bước sóng λ bằng thước vi chỉnh tại khe {a}.",
    "Ký hiệu ω chỉ vận tốc góc, không chỉ quãng đường.",
    "Đặt ρ = {a},{b} để mô tả mật độ của chất thử.",
    "Ghi ba giá trị x₁, x₂ và x₃ từ cột bên phải.",
    "Rút gọn √{a} bằng cách tách thừa số thích hợp.",
    "Đánh dấu mũi tên chỉ chiều của lực kế.",
    "Nối hai dấu mực bằng đường thẳng mảnh.",
    "Cộng hai số ghi trên cánh tay của cân.",
    "Đặt mẫu vật khô lên một mảnh giấy sạch.",
    "Giữ mắt ngang với mặt thoáng khi đọc.",
    "Lập bảng giá trị theo từng phép đo kế tiếp.",
    "Ghi nhận sai số của phép đo thứ {a}.",
    "Khoanh vòng nghiệm nằm phía bên trái.",
    "Vết phấn mờ nằm gần mép dưới của hình.",
)

def main() -> None:
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("output", type=Path)
    cli.add_argument("--font", type=Path, action="append", required=True)
    cli.add_argument("--repeats", type=int, default=24)
    a = cli.parse_args()
    if not 12 <= a.repeats <= 100 or len(a.font) < 3:
        cli.error("Cần ít nhất ba phông tự do và số lượt trong [12, 100].")
    a.output.mkdir()
    r = random.Random(72041)
    for n, pattern in enumerate(TEMPLATES):
        for copy in range(a.repeats):
            row = unicodedata.normalize("NFC", pattern.format(a=r.randrange(2, 129), b=r.randrange(11, 100)))
            font = ImageFont.truetype(str(a.font[(n + copy) % len(a.font)]), r.randrange(18, 38))
            bbox = font.getbbox(row)
            img = Image.new("L", (bbox[2] - bbox[0] + 30, bbox[3] - bbox[1] + 22), r.randrange(238, 256))
            ImageDraw.Draw(img).text((15 - bbox[0], 11 - bbox[1]), row, font=font, fill=r.randrange(0, 46))
            if copy % 4 == 1:
                img = img.filter(ImageFilter.GaussianBlur(.32))
            if copy % 4 == 2:
                img = img.rotate(r.uniform(-.7, .7), Image.Resampling.BICUBIC, expand=True, fillcolor=247)
            stem = a.output / f"train-{n:02}-{copy:02}"
            img.save(stem.with_suffix(".png"), dpi=(300, 300))
            with stem.with_suffix(".gt.txt").open("x", encoding="utf-8", newline="\n") as target:
                target.write(row + "\n")
    digest = hashlib.sha256(b"".join(hashlib.sha256(f.read_bytes()).digest() for f in sorted(a.output.iterdir())))
    print(f"{len(TEMPLATES) * a.repeats} samples, corpus SHA-256={digest.hexdigest()}")


if __name__ == "__main__":
    main()
