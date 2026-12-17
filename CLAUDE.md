@AGENTS.md

## Riêng cho Claude Code

- Skill dự án trong `.claude/skills/`: `ocr-benchmark` (chạy và báo số OCR đúng quy tắc), `release-package` (đóng gói ZIP Windows và kiểm giấy phép).
- Subagent trong `.claude/agents/`: `benchmark-auditor` (soát kết luận benchmark trước khi commit), `license-auditor` (soát phụ thuộc, font, model trước khi phát hành).
- Thiết lập cá nhân để trong `.claude/settings.local.json` hoặc `CLAUDE.local.md` (đã ignore), không sửa tệp chung cho mục đích riêng.
