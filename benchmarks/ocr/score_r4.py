#!/usr/bin/env python3
"""Chấm vùng PDF đã dự đoán; không mở PDF hoặc gọi engine."""
import argparse
from collections import Counter
from hashlib import sha256
import json
import math
from pathlib import Path

from score import distance, error_groups, math_tokens, normalized_math, text_norm, unique, wilson95

KINDS = {"text", "formula", "table", "image"}


def intersect(a, b):
    return (max(0, min(a[2], b[2]) - max(a[0], b[0]))
            * max(0, min(a[3], b[3]) - max(a[1], b[1])))


def area(r):
    return (r[2] - r[0]) * (r[3] - r[1])


def iou(a, b):
    overlap = intersect(a, b)
    return overlap / (area(a) + area(b) - overlap)


def count(good, total):
    return {"correct": good, "total": total,
            "pct": round(100 * good / total, 4) if total else None,
            "wilson95_pct": wilson95(good, total) if total else None}


def load_hashed(path):
    raw = path.read_bytes()
    return json.loads(raw.decode("utf-8-sig"), object_pairs_hook=unique), sha256(raw).hexdigest()


def expected_document(value, name):
    docs = value if isinstance(value, list) else value.get("documents", [value])
    matching = [item for item in docs if item["group"] == name]
    if len(matching) != 1:
        raise ValueError("Không tìm thấy đúng một tài liệu trong nhóm yêu cầu.")
    return matching[0]


def numbered(pages, name):
    out = {}
    for p in pages:
        n = p["page"]
        if type(n) is not int or n < 1 or n in out:
            raise ValueError(f"{name}: số trang sai hoặc trùng")
        for size in (p["width_pt"], p["height_pt"]):
            if not math.isfinite(size) or size <= 0:
                raise ValueError(f"{name} {n}: cỡ trang sai")
        out[n] = p
    return out


def get_regions(page):
    regions = page.get("regions")
    if regions is None:
        regions = [{**line, "type": "text"} for line in page.get("lines", [])]
    for row in regions:
        b = row["bbox_pt"]
        w, h = page["width_pt"], page["height_pt"]
        if not (len(b) == 4 and all(map(math.isfinite, b))
                and -1 <= b[0] < b[2] <= w + 1 and -1 <= b[1] < b[3] <= h + 1):
            raise ValueError(f"Khung không hợp lệ, trang {page['page']}: {b}")
        if row["type"] not in KINDS:
            raise ValueError(f"Loại vùng không hợp lệ: {row['type']}")
    return regions


def tight_matching(ref, got, kind, minimum):
    # Maximum-cardinality one-to-one matching, descending IoU as stable preference.
    candidates = {}
    for e, item in enumerate(ref):
        if item["type"] != kind:
            continue
        scores = [(iou(item["bbox_pt"], row["bbox_pt"]), p)
                  for p, row in enumerate(got) if row["type"] == kind]
        candidates[e] = [p for val, p in sorted(scores, key=lambda x: (-x[0], x[1]))
                         if val >= minimum]
    owner = {}

    def link(e, seen):
        for p in candidates[e]:
            if p in seen:
                continue
            seen.add(p)
            if p not in owner or link(owner[p], seen):
                owner[p] = e
                return True
        return False

    for e in candidates:
        link(e, set())
    return {e: p for p, e in owner.items()}


def evaluate(refdoc, actual, judgements=None):
    if actual.get("units") != "pt-top-left":
        raise ValueError("Dự đoán phải ghi units=pt-top-left.")
    known = numbered(refdoc["pages"], "Nhãn")
    measured = numbered(actual["pages"], "Dự đoán")
    if measured.keys() - known.keys():
        raise ValueError("Dự đoán có trang không nằm trong nhãn.")
    judgements = {} if judgements is None else judgements
    reviewed = set()
    unreviewed = []
    cases, pages = [], []
    counts = Counter()
    category_counts = {"text": Counter(), "formula": Counter()}
    meaning_tags = Counter()
    for n, expected in sorted(known.items()):
        predicted = measured.get(n)
        ref = get_regions(expected)
        got = [] if predicted is None else get_regions(predicted)
        # Flagged source bytes are diagnostics, not an OCR prediction.
        got = [row for row in got if row.get("status") != "pending-ocr"]
        if predicted and any(abs(expected[k] - predicted[k]) > 1 for k in ("width_pt", "height_pt")):
            raise ValueError(f"Trang {n}: hệ tọa độ hoặc kích thước khác PDF chuẩn.")
        want_source = expected.get("source")
        have_source = (predicted or {}).get("source")
        if want_source is not None:
            counts["source_n"] += 1
            counts["source_ok"] += want_source == have_source
        pages.append({"page": n, "expected_source": want_source, "actual_source": have_source})
        assigned = {}
        all_positions = {}
        pairs = {kind: tight_matching(ref, got, kind, .5)
                 for kind in ("formula", "image", "table")}
        counts["formula_ref"] += sum(x["type"] == "formula" for x in ref)
        counts["formula_candidates"] += sum(x["type"] == "formula" for x in got)
        counts["formula_detected"] += len(pairs["formula"])
        for values in pairs.values():
            all_positions.update(values)
        # One predicted line belongs to at most one reference text block.
        # Multiple lines can belong to one paragraph; keep emitted reading order.
        # Table lines are not prose, but may establish the table's position.
        for p, prediction in enumerate(got):
            if prediction["type"] != "text":
                continue
            box = prediction["bbox_pt"]
            overlap = [(intersect(item["bbox_pt"], box) / area(box), i)
                       for i, item in enumerate(ref) if item["type"] in {"text", "table"}]
            fraction, owner = max(overlap, default=(0, -1), key=lambda x: (x[0], -x[1]))
            if fraction >= .5:
                all_positions.setdefault(owner, p)
                if ref[owner]["type"] == "text":
                    assigned.setdefault(owner, []).append(prediction)
            else:
                # Entire unanchored prose is an insertion, not a free miss.
                # Exclude formula/image boxes since the text comparator is prose-only.
                protected = any(intersect(item["bbox_pt"], box) / area(box) >= .5
                                for item in ref if item["type"] in {"formula", "image"})
                if not protected:
                    counts["extra_text_outputs"] += 1
                    counts["text_edits"] += len(text_norm(prediction.get("text", "")))
        relevant = [i for i, item in enumerate(ref) if item["type"] == "text"]
        # Order is meaningful for prose. Pair counts are descriptive only:
        # pairs within a document are not independent Bernoulli observations.
        counts["order_regions"] += len(relevant)
        found = [(r, all_positions[r]) for r in relevant if r in all_positions]
        emitted = sorted(found, key=lambda x: x[1])
        counts["order_positions"] += sum(relevant[i] == row[0] for i, row in enumerate(emitted))
        counts["order_pairs"] += len(relevant) * (len(relevant) - 1) // 2
        counts["order_pairs_ok"] += sum(a[1] < b[1] for j, a in enumerate(found) for b in found[j+1:])
        region_order = sorted(all_positions, key=all_positions.get)
        counts["overall_regions"] += len(ref)
        counts["overall_positions"] += sum(i == r for i, r in enumerate(region_order))
        for i, region in enumerate(ref):
            kind = region["type"]
            if kind not in {"text", "formula"}:
                continue
            key = f"{n}:{i + 1}"
            if kind == "text":
                truth = region["text"]
                got_raw = "\n".join(row["text"] for row in assigned.get(i, ()))
                exp, g = text_norm(truth), text_norm(got_raw)
                counts["text_n"] += 1
                counts["text_exact"] += exp == g
                counts["text_chars"] += len(exp)
                edits = distance(exp, g)
                counts["text_edits"] += edits
                tags = error_groups(exp, g, "text") if exp != g else []
                cases.append({"id":key, "type":kind, "expected":truth, "actual":got_raw,
                              "exact":exp == g, "edits":edits, "error_groups":tags})
            else:
                truth = region["latex"]
                p = pairs["formula"].get(i)
                got_raw = got[p].get("latex") if p is not None else None
                row = {"id":key, "type":kind, "expected":truth, "actual":got_raw,
                       "detected":p is not None, "exact":False, "safe_normalized_exact":False,
                       "meaning_review":None}
                tokens = math_tokens(got_raw or "")
                exp = math_tokens(truth)
                tags = error_groups(exp, tokens, "formula") if exp != tokens else []
                if tokens:
                    counts["formula_emitted"] += 1
                    row["exact"] = exp == tokens
                    row["safe_normalized_exact"] = normalized_math(truth) == normalized_math(got_raw)
                    counts["formula_exact"] += row["exact"]
                    counts["formula_safe_exact"] += row["safe_normalized_exact"]
                    if not row["safe_normalized_exact"]:
                        verdict = judgements.get(key)
                        if verdict is None:
                            unreviewed.append(key)
                        else:
                            if (type(verdict.get("changes_meaning")) is not bool
                                    or not verdict.get("reason", "").strip()
                                    or not isinstance(verdict.get("categories", []), list)
                                    or not all(isinstance(t, str) for t in verdict.get("categories", []))):
                                raise ValueError(f"Thiếu quyết định hoặc lý do đọc tay công thức {key}")
                            reviewed.add(key)
                            counts["formula_meaning_errors"] += verdict["changes_meaning"]
                            if verdict["changes_meaning"]:
                                meaning_tags.update(verdict.get("categories", []))
                            row["meaning_review"] = verdict
                row["error_groups"] = tags
                cases.append(row)
            category_counts[kind].update(tags)
    if set(judgements) - reviewed:
        raise ValueError("Quyết định đọc tay chỉ được nêu cho công thức có đầu ra sai chuẩn hóa.")
    chars = counts["text_chars"]
    return {
        "schema":1, "group":refdoc["group"], "pages":pages, "cases":cases,
        "page_source":count(counts["source_ok"], counts["source_n"]),
        "text_exact":count(counts["text_exact"], counts["text_n"]),
        "text_cer":{"edits":counts["text_edits"], "chars":chars,
                    "pct":round(100 * counts["text_edits"] / chars, 4) if chars else None},
        "unmatched_text_outputs":counts["extra_text_outputs"],
        "text_error_groups":dict(category_counts["text"]),
        "reading_order":{
            "text_positions_correct":counts["order_positions"], "text_positions_total":counts["order_regions"],
            "all_positions_correct":counts["overall_positions"], "all_positions_total":counts["overall_regions"],
            "pairs_correct":counts["order_pairs_ok"], "pairs_total":counts["order_pairs"],
        },
        "formula_detection":{
            "min_iou":.5,
            "precision":count(counts["formula_detected"], counts["formula_candidates"]),
            "recall":count(counts["formula_detected"], counts["formula_ref"]),
        },
        "formula_token_exact":count(counts["formula_exact"], counts["formula_ref"]),
        "formula_safe_normalized_exact":count(counts["formula_safe_exact"], counts["formula_ref"]),
        "formula_raw_outputs":counts["formula_emitted"],
        "formula_error_groups":dict(category_counts["formula"]),
        "formula_meaning_review":{
            "confirmed_changes":counts["formula_meaning_errors"], "reviewed_nonmatches":len(reviewed),
            "nonmatches_unreviewed":unreviewed, "categories":dict(meaning_tags),
        },
    }


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--expected", type=Path, required=True)
    p.add_argument("--group", required=True)
    p.add_argument("--actual", type=Path, required=True)
    p.add_argument("--meaning-review", type=Path)
    p.add_argument("--out", type=Path)
    args = p.parse_args()
    expected, ref_sha = load_hashed(args.expected)
    actual, actual_sha = load_hashed(args.actual)
    review, review_sha = load_hashed(args.meaning_review) if args.meaning_review else (None, None)
    ref = expected_document(expected, args.group)
    report = evaluate(ref, actual, review)
    report["input_sha256"] = {"expected":ref_sha, "actual":actual_sha, "meaning_review":review_sha}
    formatted = json.dumps(report, ensure_ascii=False, indent=2)
    if args.out:
        with args.out.open("x", encoding="utf-8", newline="\n") as f:
            f.write(formatted + "\n")
    else:
        print(formatted)


if __name__ == "__main__":
    main()
