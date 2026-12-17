"""Tạo vocab gói +M từ YAML đã có sẵn; không tải, không dùng lúc chạy EXE."""
import argparse
from hashlib import sha256
import json
from pathlib import Path

SOURCE = "87b5f3d7f2b2fe553627d77b37f496608ca150ebd0ef62d362591edca47b5538"
OUTPUT = "2c5eefd1921bcf78e8947a2d37ba689dfd98c78d2c10795014abf5b54dfd3dd0"


def build(raw):
    if sha256(raw).hexdigest() != SOURCE:
        raise ValueError("Sai SHA-256 của YAML gốc PaddlePaddle.")
    import yaml  # Developer-only, not part of the EXE or formula pack.
    d = yaml.safe_load(raw)["PostProcess"]["character_dict"]["fast_tokenizer_file"]
    indexed = [None] * 50_000
    for word, i in d["model"]["vocab"].items():
        if type(i) is not int or not 0 <= i < len(indexed) or indexed[i] is not None:
            raise ValueError("Mã token ngoài miền hoặc trùng.")
        indexed[i] = word
    if any(x is None for x in indexed):
        raise ValueError("Model thiếu token.")
    specials = {item["id"]: item["content"] for item in d["added_tokens"] if item.get("special")}
    if sorted(specials) != list(range(23)) or specials[2] != "</s>":
        raise ValueError("Bộ token điều khiển không khớp +M.")
    for i, word in specials.items():
        if indexed[i] != word:
            raise ValueError("ID/chuỗi token điều khiển không khớp.")
        indexed[i] = None
    c = {"schema": 1, "eos_id": 2, "tokens": indexed}
    result = (json.dumps(c, ensure_ascii=False, separators=(",", ":"), sort_keys=True) + "\n").encode()
    if sha256(result).hexdigest() != OUTPUT:
        raise ValueError("Vocab dựng ra không khớp SHA-256 gói.")
    return result


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("yaml", type=Path)
    p.add_argument("new_vocab_json", type=Path)
    args = p.parse_args()
    result = build(args.yaml.read_bytes())
    with args.new_vocab_json.open("xb") as f:
        f.write(result)
    print(f"{len(result)} B SHA-256 {OUTPUT}")


if __name__ == "__main__":
    main()
