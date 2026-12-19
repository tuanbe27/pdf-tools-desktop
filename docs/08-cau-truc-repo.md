# Cấu trúc repo và checklist trước khi công khai

## Sơ đồ thư mục

```text
pdf-tools-desktop/
├── src/                      Gọn PDF 0.1 (crate chính)
│   ├── main.rs               cửa sổ egui
│   ├── lib.rs                xử lý PDF/ảnh, kiểm tra đầu vào, giới hạn
│   └── bin/pdf-tools-cli.rs  CLI, tiến trình con của cửa sổ
├── experiments/
│   └── formula-review/       Gọn PDF OCR Lab (crate riêng, chưa vào workspace)
│       ├── src/              Rust: OCR chữ (gọi Node), phóng ảnh GDI+, trang soát
│       ├── ocr/              Node + Tesseract.js (package-lock khóa phiên bản)
│       ├── tests/            smoke test Python
│       └── evidence/         dự đoán thô, điểm, timing của bản Windows
├── benchmarks/ocr/           bộ ảnh tự soạn, expected.json, score.py
│   ├── crops/                36 vùng × 2 chất lượng (chữ + công thức)
│   ├── formula/              dự đoán PP-FormulaNet S, +M, ROUND-2.md
│   └── vie-stem-holdout/     32 dòng Toán–Lý (nay là bộ dev)
├── docs/                     tài liệu tiếng Việt, đánh số 01–08 + phiếu việc
├── license-sources/          văn bản giấy phép upstream bị thiếu trong crate
├── .claude/                  skill + subagent dự án (commit); settings.local.json (ignore)
├── .github/                  CI, mẫu PR
├── package-portable.ps1      đóng gói ZIP app chính
├── AGENTS.md / CLAUDE.md     quy tắc cho agent
└── README, CONTRIBUTING, SECURITY, CHANGELOG (chưa có LICENSE: giữ bản quyền)
```

Không commit (đã có trong `.gitignore`): `target/`, `release/`, `.tooling/` (Rust + MSYS2 cục bộ), `node_modules/`, `*.exe`, `*.zip`, model, traineddata, `private-inputs/`, `user-documents/`.

## Khi nào nên sắp xếp lại

Cấu trúc hiện tại đủ rõ cho hai sản phẩm. Khi OCR Lab thành tính năng chính thức, cân nhắc:

- Cargo workspace ở gốc: `crates/gon-pdf-core` (lib), `apps/gon-pdf` (cửa sổ + CLI), `apps/ocr-lab`. Dùng chung `Cargo.lock` và `target/`.
- `scripts/` cho `package-*.ps1`.
- `benchmarks/ocr/<tên-bộ>/` mỗi bộ có `README.md`, `expected.json`, `inputs/`, `evidence/`, và ghi rõ **dev** hay **holdout**.

Dời thư mục phải sửa đường dẫn trong docs, README, script đóng gói và `smoke.py`; làm trong một PR riêng, không trộn với thay đổi chức năng.

## Commit tệp agent/skill không?

| Tệp | Commit | Lý do |
|---|---|---|
| `AGENTS.md` | Có | Quy tắc chung cho Codex/GPT, Cursor, Claude và người mới |
| `CLAUDE.md` | Có | Chỉ `@AGENTS.md` + phần riêng Claude |
| `.claude/skills/*`, `.claude/agents/*` | Có | Quy trình benchmark/đóng gói lặp lại được, không chứa bí mật |
| `.claude/settings.json` | Có nếu cần quyền chung | Hiện chưa có |
| `.claude/settings.local.json`, `CLAUDE.local.md` | Không | Thiết lập cá nhân, có thể chứa đường dẫn máy |
| Bộ nhớ agent, transcript, phiếu chứa dữ liệu thật | Không | Có thể lộ thông tin riêng |

## Checklist trước khi đổi repo sang public

Quyết định hiện tại (19/12/2026): **repo public, giấy phép MIT** cho mã và bộ benchmark tự soạn (thay quyết định 17/12 giữ private, dự kiến GPL-3.0). Font và thư viện bên thứ ba giữ giấy phép riêng.


- [x] Chọn giấy phép và thêm `LICENSE` (mã) + ghi giấy phép riêng cho dữ liệu benchmark nếu khác; cập nhật trường `license` trong hai `Cargo.toml`.
- [ ] Chạy subagent `license-auditor` (hoặc tự làm theo nội dung của nó): phụ thuộc Rust/npm, font DejaVu, `tessdata-LICENSE.txt`, không có font Windows.
- [ ] Rà lịch sử: `git log --all --stat` không có ZIP, EXE, `.env`, ảnh thật từng bị commit; email tác giả là địa chỉ noreply (đã đúng tại commit `705dea1`).
- [ ] Tìm đường dẫn máy cá nhân trong tệp được theo dõi: `git grep -n "C:\\\\Users\|D:\\\\projects"`.
- [ ] Bật GitHub **private vulnerability reporting**, Dependabot alerts; đặt mô tả, topic (`pdf`, `ocr`, `vietnamese`, `rust`, `windows`).
- [ ] Đính ZIP vào **GitHub Releases** (không commit), ghi SHA-256 trong release notes và `CHANGELOG.md`.
- [ ] Ghi rõ trong README: bản thử chưa ký số, giới hạn, chưa đạt 90% OCR Toán–Lý.
- [ ] Đổi visibility do chủ repo tự thực hiện trên GitHub (Settings → General → Danger Zone). Công khai là khó thu hồi: bản fork/clone có thể còn sau khi đổi lại private.
