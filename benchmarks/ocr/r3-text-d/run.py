"""Offline, dev-only diagnostic for the pinned Paddle Latin ONNX checkpoint."""
import argparse
import hashlib
import json
import math
import os
from pathlib import Path
import platform
import statistics
import threading
import time

import numpy as np
import onnxruntime as ort
from PIL import Image
import PIL
import psutil
import yaml

ROOT = Path(__file__).resolve().parents[1]
FILES = {
    "inference.onnx": "7888113072263cb471b93f66dd5e2ad70548dc526fa1ace760d0d973dd121498",
    "inference.yml": "0bbe984570f597af3638e50bdf2e8276f3ab26a61966096538b3b0d1849f5c84",
}


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write_json(path, data):
    with path.open("x", encoding="utf-8", newline="\n") as output:
        json.dump(data, output, ensure_ascii=False, indent=2)
        output.write("\n")


def render(image):
    width = math.ceil(48 * image.width / image.height)
    if not 1 <= width <= 3200:
        raise ValueError(f"unsupported crop geometry: {path.name}")
    rgb = np.asarray(image.resize((width, 48), Image.Resampling.BILINEAR))
    normalized = (rgb[:, :, ::-1].astype(np.float32) / 255 - 0.5) / 0.5
    padded = np.zeros((1, 3, 48, max(320, width)), dtype=np.float32)
    padded[0, :, :, :width] = normalized.transpose(2, 0, 1)
    return padded


def line_images(image):
    """Fixed grayscale projection for core text ink; no reference-text access."""
    mask = np.asarray(image.convert("L")) < 128
    active = np.flatnonzero(mask.sum(axis=1) >= 2)
    if not active.size:
        return [image]
    gap = max(3, round(image.height * 0.06))
    groups = np.split(active, np.flatnonzero(np.diff(active) > gap) + 1)
    lines = []
    for group in groups:
        if group.size < 2:
            continue
        y0, y1 = int(group[0]), int(group[-1]) + 1
        cols = np.flatnonzero(mask[y0:y1].any(axis=0))
        pad = max(2, round((y1 - y0) * 0.12))
        lines.append(image.crop((max(0, int(cols[0]) - pad), max(0, y0 - pad),
                                min(image.width, int(cols[-1]) + 1 + pad), min(image.height, y1 + pad))))
    return lines or [image]

def decode(logits, alphabet):
    if logits.ndim != 3 or logits.shape[0] != 1 or logits.shape[2] != len(alphabet):
        raise ValueError(f"model/dictionary mismatch: {logits.shape}")
    tokens = np.argmax(logits[0], axis=1)
    previous = -1
    chars = []
    for token in tokens:
        if token != 0 and token != previous:
            chars.append(alphabet[token])
        previous = token
    return "".join(chars)


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("model_dir", type=Path)
    cli.add_argument("suite", choices=("regression36", "stem32"))
    cli.add_argument("output", type=Path, help="New output directory (must not exist)")
    cli.add_argument("--projection", action="store_true")
    args = cli.parse_args()
    for name, expected_hash in FILES.items():
        if digest(args.model_dir / name) != expected_hash:
            cli.error(f"SHA-256 mismatch for {name}")
    if args.suite == "regression36":
        manifest = ROOT / "expected.json"
        spec = json.loads(manifest.read_text(encoding="utf-8"))
        images = {case["id"]: ROOT / case["image"]
                  for case in spec["cases"] if case["type"] == "text"}
        required_count = 36
    else:
        manifest = ROOT / "vie-stem-holdout" / "expected.json"
        spec = json.loads(manifest.read_text(encoding="utf-8"))
        images = {key: manifest.parent / "inputs" / f"{key}.png" for key in spec}
        required_count = 32
    if len(images) != required_count:
        cli.error("unexpected dev suite size")
    args.output.mkdir()
    config = yaml.safe_load((args.model_dir / "inference.yml").read_text(encoding="utf-8"))
    alphabet = [""] + config["PostProcess"]["character_dict"] + [" "]
    if any(not isinstance(ch, str) for ch in alphabet):
        raise ValueError("unexpected non-text dictionary entry")
    p = psutil.Process(os.getpid())
    stop = threading.Event()
    samples = [p.memory_info().rss]

    def sample():
        while not stop.wait(0.010):
            samples.append(p.memory_info().rss)

    sampler = threading.Thread(target=sample, daemon=True)
    sampler.start()
    try:
        ort.disable_telemetry_events()
        opts = ort.SessionOptions()
        opts.intra_op_num_threads = 1
        opts.inter_op_num_threads = 1
        opts.log_severity_level = 3
        opts.execution_mode = ort.ExecutionMode.ORT_SEQUENTIAL
        start = time.perf_counter()
        session = ort.InferenceSession(str(args.model_dir / "inference.onnx"),
                                       sess_options=opts, providers=["CPUExecutionProvider"])
        model_load_ms = 1e3 * (time.perf_counter() - start)
        input_name = session.get_inputs()[0].name
        predictions, cases = {}, []
        for key, path in images.items():
            start = time.perf_counter()
            with Image.open(path) as src:
                image = src.convert("RGB")
            tensors = [render(line) for line in (line_images(image) if args.projection else [image])]
            prepared = time.perf_counter()
            decoded = []
            for tensor in tensors:
                logits, = session.run(None, {input_name: tensor})
                decoded.append(decode(logits, alphabet))
            predictions[key] = "\n".join(decoded)
            cases.append({"id": key, "width": max(int(tensor.shape[-1]) for tensor in tensors),
                          "lines": len(tensors),
                          "prepare_ms": 1e3 * (prepared - start),
                          "total_ms": 1e3 * (time.perf_counter() - start)})
    finally:
        stop.set()
        sampler.join()
        samples.append(p.memory_info().rss)
    warm = sorted(case["total_ms"] for case in cases[1:])
    write_json(args.output / "predictions.json", predictions)
    write_json(args.output / "timing.json", {
        "model_sha256": FILES,
        "manifest_sha256": digest(manifest),
        "suite": args.suite,
        "projection": args.projection,
        "cpu": os.environ.get("GONPDF_CPU", "unrecorded"),
        "os": platform.platform(),
        "versions": {"python": platform.python_version(), "onnxruntime": ort.__version__,
                     "numpy": np.__version__, "pillow": PIL.__version__,
                     "pyyaml": yaml.__version__, "psutil": psutil.__version__},
        "provider": session.get_providers(),
        "model_load_ms": model_load_ms,
        "first_region_ms": cases[0]["total_ms"],
        "warm_median_ms": statistics.median(warm),
        "warm_p95_ms_nearest_rank": warm[math.ceil(0.95 * len(warm)) - 1],
        "process_rss_sample_interval_ms": 10,
        "process_rss_peak_sampled_bytes": max(samples),
        "process_rss_samples": len(samples),
        "cases": cases,
    })
    write_json(args.output / "alphabet.json", {
        "emittable_count": len(alphabet) - 1,
        "present": [ch for ch in "\u03a9\u2126\u00b5\u03bc\u0394\u2206\u00b9\u00b2\u00b3\u221a\u00b0\u00b7" if ch in alphabet],
        "absent": [ch for ch in "\u2080\u2081\u2099\u1ea5\u1ed9\u1ec5\u1ef3" if ch not in alphabet],
        "combining_0300_to_036f": [ch for ch in alphabet[1:] if 0x300 <= ord(ch) <= 0x36F],
        "vietnamese_extension_1ea0_to_1ef9": [ch for ch in alphabet[1:] if 0x1EA0 <= ord(ch) <= 0x1EF9],
    })


if __name__ == "__main__":
    main()
