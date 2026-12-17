"""One sealed R4 run on Windows; no tuning, downloads, or automatic retries."""
import argparse
import ctypes
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
import time

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
SEALED = HERE / "holdout-r4"
STAGING = ROOT / "experiments/formula-review/target/r4-formula-runtime"
REPORT = HERE / "evidence/r4-holdout"
LOCK = HERE / "r4-final-config.json"
BASE_DIGEST = "4db33d26ab2d42ddd092c8df489efaf77f0fbb8915815a8bf3e2b06183c64edd"
MIN_RAM = 2**31
ASSETS = ("formula-review.exe", "formula-plusm-pack/onnxruntime.dll",
          "formula-plusm-pack/plusm-int8.onnx", "formula-plusm-pack/vocab.json")
ROUTE_FLAG = "--route"


def read(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def digest(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def write(path, data):
    with path.open("x", encoding="utf-8", newline="\n") as f:
        json.dump(data, f, indent=2, ensure_ascii=False, sort_keys=True)
        f.write("\n")


def git(*args):
    return subprocess.check_output(["git", *args], cwd=ROOT)


def assets():
    files = [STAGING / name for name in ASSETS]
    sidecar = STAGING / "ocr"
    if not (sidecar / "node.exe").is_file() or not (sidecar / "run.cjs").is_file():
        raise ValueError("Offline OCR sidecar is missing")
    files.extend(p for p in sidecar.rglob("*") if p.is_file())
    return {p.relative_to(STAGING).as_posix(): digest(p) for p in sorted(files)}


def ram():
    class M(ctypes.Structure):
        _fields_ = [("size", ctypes.c_ulong), ("load", ctypes.c_ulong)] + [
            (x, ctypes.c_uint64) for x in ("total", "available", "total_page", "avail_page",
                                             "total_virtual", "avail_virtual", "extended")]
    m = M()
    m.size = ctypes.sizeof(m)
    if not ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m)):
        raise ctypes.WinError()
    return m.available


def invoke(cmd, log):
    start = time.perf_counter()
    with log.open("xb") as f:
        result = subprocess.run(cmd, cwd=ROOT, stdout=f, stderr=subprocess.STDOUT)
    return {"exit_code": result.returncode, "elapsed_ms": (time.perf_counter()-start)*1000}


def documents():
    for entry in read(SEALED / "manifest.json")["inputs"]:
        labels = SEALED / entry["labels"]
        expected = read(labels)
        for d in expected.get("documents", [expected]):
            group = d["group"]
            local = entry.get("local_pdfs", {}).get(group, entry.get("local_pdf"))
            yield group, (ROOT / local if local else SEALED / d["file"]), labels


def run():
    if sys.platform != "win32":
        raise RuntimeError("Windows required")
    if REPORT.exists():
        raise RuntimeError("R4 holdout already started; do not run again")
    if git("show", "HEAD:"+LOCK.relative_to(ROOT).as_posix()) != LOCK.read_bytes().replace(b"\r\n", b"\n"):
        raise ValueError("Final lock differs from committed lock")
    if git("diff", "--name-only", "HEAD", "--", str(Path(__file__).relative_to(ROOT))):
        raise ValueError("Runner differs from committed runner")
    check = read(LOCK)
    manifest = SEALED / "manifest.json"
    if digest(manifest) != BASE_DIGEST or check["assets"] != assets():
        raise ValueError("Frozen inputs or runtime hashes do not match")
    subprocess.run([sys.executable, "-B", str(SEALED / "verify.py")], check=True)
    avail = ram()
    if avail < MIN_RAM:
        raise RuntimeError(f"Preflight available memory {avail} B; no holdout has started")
    REPORT.mkdir()  # Once-only marker; never delete to retry.
    exe = STAGING / ASSETS[0]
    write(REPORT / "started.json", {"commit": git("rev-parse", "HEAD").decode().strip(),
                                   "config_sha256": digest(LOCK), "available_ram_bytes": avail})
    layout = {}
    timings = {}
    out_crops = REPORT / "formula-inputs"
    out_crops.mkdir()
    for group, source, labels in documents():
        dest = REPORT / group
        timings[group] = invoke([str(exe), "extract", str(source), str(dest), ROUTE_FLAG],
                                REPORT / f"{group}-command.log")
        print(group, timings[group], flush=True)
        path = dest / "layout.json"
        layout[group] = (read(path) if path.is_file() else {"pages": [], "units": "pt-top-left"}, labels)
        for page in layout[group][0]["pages"]:
            for region in page.get("regions", []):
                if region.get("type") == "formula" and region.get("image"):
                    shutil.copyfile(dest / region["image"], out_crops / f"{group}-{region['id']}.png")
    formula = REPORT / "plusm-int8.json"
    if any(out_crops.iterdir()):
        # Allow the finished OCR subprocess to release its pages; never lower the gate.
        deadline = time.monotonic() + 60
        while ram() < MIN_RAM and time.monotonic() < deadline:
            time.sleep(2)
        avail = ram()
        if avail >= MIN_RAM:
            timings["formula"] = invoke([str(exe), "formula-plusm", "int8", str(out_crops), str(formula)],
                                        REPORT / "formula-command.log")
        else:
            timings["formula"] = {"skipped": "RAM below 2 GiB before the single formula launch",
                                  "available_ram_bytes": avail}
    else:
        timings["formula"] = {"skipped": "No candidate crops produced"}
    write(REPORT / "end-to-end.json", timings)
    predicted = read(formula)["predictions"] if formula.is_file() else {}
    failed = []
    for group, (raw, labels) in layout.items():
        for page in raw["pages"]:
            for region in page.get("regions", []):
                key = f"{group}-{region.get('id', '')}"
                if region.get("type") == "formula" and key in predicted:
                    region["latex"] = predicted[key]
        actual = REPORT / f"{group}-scoring-input.json"
        write(actual, raw)
        result = invoke([sys.executable, "-B", str(HERE / "score_r4.py"), "--expected", str(labels),
                         "--group", group, "--actual", str(actual), "--out",
                         str(REPORT / f"{group}-score.json")], REPORT / f"{group}-score.log")
        if result["exit_code"]:
            failed.append(group)
    if failed:
        raise RuntimeError(f"Score failures: {failed}; preserve evidence, do not rerun engines")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("mode", choices=("freeze", "run"))
    args = p.parse_args()
    if args.mode == "freeze":
        write(LOCK, {"assets": assets(), "pdf_manifest_sha256": BASE_DIGEST,
                     "settings": {"extract": ["--route"], "formula": "plus-M INT8",
                                  "raster_dpi": 144, "crop_padding_pt": 8,
                                  "min_start_available_bytes": MIN_RAM,
                                  "ocr": "Tesseract.js 7 pinned Vietnamese baseline; no suggestions",
                                  "formula_parallelism": "one worker"}})
    else:
        run()
