"""Re-score stored R4 evidence without rerunning either OCR engine."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
EVIDENCE = HERE / "evidence/r4-holdout"
GROUPS = {"unicode": "unicode/expected-unicode.json", "tcvn3": "legacy/expected.json",
          "vni": "legacy/expected.json", "layout": "layout-scan/expected.json",
          "scan": "layout-scan/expected.json"}

def load(p):
    return json.loads(p.read_bytes())

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("new_output", type=Path)
    args = p.parse_args()
    args.new_output.mkdir()
    formula = load(EVIDENCE / "plusm-int8.json")["predictions"]
    for group, name in GROUPS.items():
        raw = load(EVIDENCE / group / "layout.json")
        for page in raw["pages"]:
            for region in page.get("regions", []):
                key = f"{group}-{region.get('id', '')}"
                if region.get("type") == "formula" and key in formula:
                    region["latex"] = formula[key]
        inp = args.new_output / f"{group}-scoring-input.json"
        inp.write_text(json.dumps(raw, indent=2, sort_keys=True, ensure_ascii=False)+"\n",
                       encoding="utf-8", newline="\n")
        cmd = [sys.executable, "-B", str(HERE / "score_r4.py"), "--expected",
               str(HERE/"holdout-r4"/name), "--group", group, "--actual", str(inp),
               "--out", str(args.new_output/f"{group}-score.json")]
        if group == "unicode":
            cmd += ["--meaning-review", str(EVIDENCE/"meaning-review.json")]
        with (args.new_output/f"{group}-score.log").open("wb") as f:
            subprocess.run(cmd, stdout=f, stderr=subprocess.STDOUT, check=True)

if __name__ == "__main__":
    main()
