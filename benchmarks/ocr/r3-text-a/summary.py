"""Print the dev benchmark table without re-running OCR."""
import json
import math
import statistics
import sys
from pathlib import Path

BASE = Path(__file__).resolve().parent
CONFIGS = ("base1", "scan15", "psm7", "spaces", "eng", "grc", "words", "scan2", "border15", "sauvola")

def read(path):
    return json.loads(path.read_text(encoding="utf-8"))

def main():
    sys.stdout.reconfigure(encoding="utf-8")
    root = Path(sys.argv[1]) if len(sys.argv)>1 else BASE/"evidence"
    for name in ("regression36", "stem32"):
        print(f"### {name}\n")
        print("| Cấu hình | Rõ | Scan/chữ nhỏ | Tổng | Lỗi ký tự | Tiền xử lý cả lô (ms) | Nạp (ms) | p50 (ms) | P95 (ms) | Đỉnh Node (MiB) |")
        print("|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|")
        for config in CONFIGS:
            folder = root/name/config
            score_path = folder/"score.json"
            if not score_path.exists():
                print(f"| {config} | Chưa đo | | | | | | | | |")
                continue
            g = read(score_path)["groups"]
            clear, scan = (g[f"text/{key}"] for key in ("clear","scan"))
            t = read(folder/"timing.json")
            values = sorted(row["ms"] for row in t["timings"])
            summary = (clear["exact"]+scan["exact"], clear["n"]+scan["n"])
            edits, chars = clear["edits"]+scan["edits"], clear["chars"]+scan["chars"]
            p50, p95 = statistics.median(values), values[math.ceil(len(values)*.95)-1]
            print(f'| {config} | {clear["exact"]}/{clear["n"]} | {scan["exact"]}/{scan["n"]} | {summary[0]}/{summary[1]} | {edits}/{chars} | {t["preprocess_ms"]:.1f} | {t["ready_ms"]:.1f} | {p50:.1f} | {p95:.1f} | {t["sampled_node_peak_rss_bytes"]/2**20:.1f} |')
        print()

if __name__ == "__main__":
    main()
