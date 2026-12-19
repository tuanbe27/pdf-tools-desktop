"""Verify the ZIP's Rust notices against the same locked target/feature graph."""
import argparse
import hashlib
from pathlib import Path, PurePosixPath
import re
import subprocess
import zipfile

ROOT = Path(__file__).resolve().parents[1]
ROW = re.compile(r"^([-A-Za-z_0-9]+) v([0-9][^ |]+)(?: \(proc-macro\))?\|(.+?)(?: \(\*\))?$")
VI_MODEL = "ocr/node_modules/@tesseract.js-data/vie/4.0.0/vie.traineddata.gz"

def expected(target, formula):
    cmd = ["cargo", "tree", "--offline", "--locked", "--manifest-path",
           ROOT / "Cargo.toml", "--target", target, "--no-default-features",
           "--prefix", "none", "--edges", "normal,build", "--format", "{p}|{l}"]
    if formula:
        cmd.extend(["--features", "formula-ort"])
    lines = subprocess.check_output(cmd, encoding="utf-8").splitlines()
    result = {}
    for line in lines:
        if line.startswith("formula-review v"):
            continue
        match = ROW.fullmatch(line)
        if match is None:
            raise ValueError(f"Unknown cargo tree row: {line}")
        name, version, license_kind = match.groups()
        result[f"{name}-{version}"] = license_kind
    if not result:
        raise ValueError("No Rust dependencies to check")
    return result

def verify(archive, executable, target, formula):
    wanted = expected(target, formula)
    with zipfile.ZipFile(archive) as z:
        entries = {}
        for info in z.infolist():
            if info.is_dir():
                continue
            # Compress-Archive includes the single named package directory.
            _, name = info.filename.replace("\\", "/").split("/", 1)
            if name in entries:
                raise ValueError(f"Duplicate ZIP member: {name}")
            entries[name] = info
        actual = {}
        for line in z.read(entries["licenses/THIRD-PARTY.txt"]).decode("utf-8").splitlines():
            if " | https://crates.io/crates/" in line:
                key, license_kind, _ = line.split(" | ", 2)
                if key in actual:
                    raise ValueError(f"Duplicate crate notice: {key}")
                actual[key] = license_kind
        if actual != wanted:
            raise ValueError(f"Crate list mismatch: missing={wanted.keys()-actual.keys()}, extra={actual.keys()-wanted.keys()}")
        notice_dirs = {PurePosixPath(n).parts[1] for n in entries if n.startswith("licenses/") and n.count("/")>=2}
        if notice_dirs != wanted.keys():
            raise ValueError(f"Wrong license directory set: {notice_dirs ^ wanted.keys()}")
        artifacts = {n for n in entries if n.lower().endswith(
            (".dll", ".onnx", ".ort", ".pdiparams", ".traineddata", ".traineddata.gz"))}
        if artifacts != (set() if formula else {VI_MODEL}):
            raise ValueError(f"Unexpected DLL or model list: {artifacts}")
        with executable.open("rb") as exe, z.open(entries["gon-pdf-ocr.exe"]) as packed:
            if hashlib.file_digest(exe, "sha256").digest() != hashlib.file_digest(packed, "sha256").digest():
                raise ValueError("Packaged EXE differs from the verified build")
    print(f"PASS: {len(wanted)} crate notices, {len(artifacts)} expected model/DLL files, exact EXE.")
    return wanted

if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("zip", type=Path)
    p.add_argument("exe", type=Path)
    p.add_argument("--target", default="x86_64-pc-windows-gnu")
    p.add_argument("--formula-ort", action="store_true")
    a = p.parse_args()
    records = verify(a.zip, a.exe, a.target, a.formula_ort)
    if a.formula_ort:
        print("Added over default:", ", ".join(sorted(records.keys() - expected(a.target, False).keys())))
