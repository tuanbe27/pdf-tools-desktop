"""Check frozen labels + SHA-256 bytes without running a candidate engine."""
import argparse
from collections import Counter
import hashlib
import json
import math
from pathlib import Path
import re
import unicodedata

HERE = Path(__file__).resolve().parent
WORKTREE = HERE.parents[2]
GROUPS = {"unicode", "tcvn3", "vni", "layout", "scan"}
TYPES = {"image", "table", "text", "formula"}
SOURCES = {"text-layer", "text-layer-converted", "ocr-text", "formula-candidate", "image"}

def read(path):
    return json.loads(path.read_text(encoding="utf-8"))

def digest(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()

def under(base, relative):
    part = Path(relative)
    if part.is_absolute() or ".." in part.parts:
        raise ValueError(f"Unsafe relative path {relative}")
    path = (base / part).resolve()
    if not path.is_relative_to(base):
        raise ValueError(f"Path left intended directory {relative}")
    return path

def verify(allow_missing):
    seen = set()
    page_count = Counter()
    count = Counter()
    missing = []
    index = read(HERE / "manifest.json")
    for entry in index["inputs"]:
        labels = under(HERE, entry["labels"])
        if digest(labels) != entry["labels_sha256"]:
            raise ValueError(f"Labels changed: {labels.name}")
        labeled = read(labels)
        documents = labeled if isinstance(labeled, list) else labeled.get("documents", [labeled])
        for document in documents:
            group = document["group"]
            if group not in GROUPS or group in seen:
                raise ValueError(f"Unknown or duplicate group: {group}")
            seen.add(group)
            local_pdf = entry.get("local_pdfs", {}).get(group, entry.get("local_pdf"))
            source = under(WORKTREE if local_pdf else HERE, local_pdf or document["file"])
            sha256 = document["sha256"]
            if not re.fullmatch(r"[a-f0-9]{64}", sha256):
                raise ValueError(f"Invalid SHA-256 for {group}")
            if not source.is_file():
                if not local_pdf or not allow_missing:
                    raise FileNotFoundError(f"{group}: {source.name}")
                missing.append(group)
            elif digest(source) != sha256:
                raise ValueError(f"PDF SHA-256 does not match: {group}")
            for expected_number, page in enumerate(document["pages"], 1):
                if page["page"] != expected_number or not page["regions"]:
                    raise ValueError(f"{group}: page order or empty regions")
                w, h = page["width_pt"], page["height_pt"]
                if not (math.isfinite(w) and math.isfinite(h) and w > 0 and h > 0):
                    raise ValueError(f"{group}: invalid page size")
                if page.get("source") and page["source"] not in SOURCES:
                    raise ValueError(f"{group}: unknown source")
                page_count[group] += 1
                for region in page["regions"]:
                    kind = region["type"]
                    if kind not in TYPES:
                        raise ValueError(f"{group}: unknown region type {kind}")
                    l, t, r, b = region["bbox_pt"]
                    if not (0 <= l < r <= w and 0 <= t < b <= h):
                        raise ValueError(f"{group}: box outside page")
                    if region.get("source") and region["source"] not in SOURCES:
                        raise ValueError(f"{group}: unknown region source")
                    if kind in {"text", "formula"}:
                        value = region["text" if kind == "text" else "latex"]
                        if not value.strip() or unicodedata.normalize("NFC", value) != value:
                            raise ValueError(f"{group}: missing or non-NFC label")
                    count[group, kind] += 1
    if seen != GROUPS or min(page_count.values()) < 8:
        raise ValueError("Expected at least 8 pages in each of 5 groups")
    for group in sorted(page_count):
        print(group, page_count[group], "pages;",
              " ".join(f"{k}={count[group,k]}" for k in sorted(TYPES)),
              "PDF local absent" if group in missing else "PDF SHA-256 verified")
    print("Manifest SHA-256:", digest(HERE / "manifest.json"))

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--allow-missing-local", action="store_true",
                        help="Validate manifests on a clean checkout without local-only PDFs")
    verify(parser.parse_args().allow_missing_local)
