"""Giải mã ID token thô của probe Rust bằng tokenizer chính thức, không đọc đáp án."""
import argparse
import hashlib
import json
from pathlib import Path

MODEL_YAML = {
    "s": "08b21c2d255041008266b8fb947758e9731eafff191568af21da5a4b9c9dd5a0",
    "plusm": "87b5f3d7f2b2fe553627d77b37f496608ca150ebd0ef62d362591edca47b5538",
}

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("model", choices=MODEL_YAML)
    parser.add_argument("official_yaml", type=Path)
    parser.add_argument("tokens", type=Path)
    parser.add_argument("out", type=Path)
    args = parser.parse_args()
    yaml_bytes = args.official_yaml.read_bytes()
    if hashlib.sha256(yaml_bytes).hexdigest() != MODEL_YAML[args.model]:
        raise ValueError("SHA-256 của inference.yml không khớp model.")
    if args.out.exists():
        raise FileExistsError(args.out)
    import numpy as np
    import yaml
    from paddlex.inference.models.formula_recognition.processors import UniMERNetDecode

    config = yaml.safe_load(yaml_bytes)["PostProcess"]
    vendor = UniMERNetDecode(character_list=config["character_dict"])
    raw = json.loads(args.tokens.read_text(encoding="utf-8"))
    rows = raw["tokens"] if "tokens" in raw else raw
    predictions = {}
    for key, values in rows.items():
        if not 1 <= len(values) <= 4096 or not all(type(x) is int and x >= 0 for x in values):
            raise ValueError(f"Mã token của vùng {key} không hợp lệ.")
        (result,) = vendor([np.asarray(values, dtype=np.int64)])
        predictions[key] = result
    with args.out.open("x", encoding="utf-8", newline="\n") as dest:
        json.dump(predictions, dest, ensure_ascii=False, indent=2)
        dest.write("\n")

if __name__ == "__main__":
    main()
