"""Score authored STEM text holdout, preserving case, digits and symbols."""
from pathlib import Path
import json
import sys
import unicodedata


def normalize(s):
    return unicodedata.normalize("NFC", " ".join(s.split()))


def distance(a, b):
    row = list(range(len(b) + 1))
    for char in a:
        next_row = [row[0] + 1]
        for j, other in enumerate(b, 1):
            next_row.append(min(next_row[-1] + 1, row[j] + 1, row[j - 1] + (char != other)))
        row = next_row
    return row[-1]


def main():
    sys.stdout.reconfigure(encoding='utf-8')
    here = Path(__file__).resolve().parent
    truth = json.loads((here / "expected.json").read_text(encoding="utf-8"))
    predictions = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
    if truth.keys() != predictions.keys():
        raise SystemExit("Prediction IDs must exactly match the holdout.")
    pairs = {k: (normalize(v), normalize(predictions[k])) for k, v in truth.items()}
    groups = {}
    for quality in ("clear", "scan"):
        for scope, pred in (
            ("all", lambda n: True),
            ("ordinary", lambda n: n <= 9 or n == 15),
            ("symbols-or-decimal", lambda n: 10 <= n <= 14 or n == 16),
        ):
            subset = {k: vals for k, vals in pairs.items() if k.endswith(quality) and pred(int(k[1:3]))}
            groups[f"{quality}/{scope}"] = {
                "exact": sum(a == b for a, b in subset.values()),
                "n": len(subset),
                "edits": sum(distance(a, b) for a, b in subset.values()),
                "chars": sum(len(a) for a, _ in subset.values()),
            }
    mismatches = [{"id": k, "expected": a, "recognized": b} for k, (a, b) in pairs.items() if a != b]
    print(json.dumps({"groups": groups, "mismatches": mismatches}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
