"""Smoke-test the real opt-in R4 route command, strictly on DEV (no holdout access)."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from score_r4 import evaluate, expected_document, load_hashed  # noqa: E402


def file_hash(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def run(exe, *args):
    result=subprocess.run([str(exe),*(str(a) for a in args)],text=True,encoding="utf8",
                          errors="replace",capture_output=True,timeout=300)
    if result.returncode:
        raise AssertionError(result.stderr+result.stdout)
    return result.stdout.strip()


def data(path):
    return json.loads(path.read_text(encoding="utf8"))


def inputs(path):
    assert path.is_dir() and "holdout" not in str(path).lower()
    assert all("holdout" not in str(p.resolve()).lower() for p in path.iterdir())
    return path


def extract(exe,pdf,out):
    assert "holdout" not in str(pdf.resolve()).lower()
    raw=file_hash(pdf)
    tail=run(exe,"extract",pdf,out,"--route")
    assert file_hash(pdf)==raw
    route=data(out/"layout.json")
    assert route["schema"]==2 and route["source_sha256"]==raw and route["render_dpi"]==144
    return route,data(out/"route-timing.json"),tail


def main():
    p=argparse.ArgumentParser()
    p.add_argument("--exe",type=Path,required=True)
    p.add_argument("--no-sidecar-exe",type=Path,required=True)
    p.add_argument("--dev-input",type=Path,required=True)
    p.add_argument("--out",type=Path,required=True)
    a=p.parse_args()
    root=inputs(a.dev_input)
    a.out.mkdir()
    assert not (a.no_sidecar_exe.parent/"ocr").exists()
    nojob,nt,ns=extract(a.no_sidecar_exe,root/"route-no-ocr.pdf",a.out/"no-ocr")
    assert nt["ocr_requests"]==0 and not (a.out/"no-ocr"/"ocr-raw").exists()
    assert nt["formula_candidates"]>=1 and nt["page_raster"][0]["page"]==2
    out=a.out/"route"
    result,timing,msg=extract(a.exe,root/"route-dev.pdf",out)
    assert [pg["source"] for pg in result["pages"]]==["text-layer","text-layer","ocr-text","text-layer"]
    assert timing["ocr_requests"]==2 and len(timing["page_raster"])==3
    assert (out/"ocr-raw"/"line-boxes.json").is_file()
    assert not (out/"ocr-raw"/"review-meta.json").exists()
    p3,p4=result["pages"][2:]
    scan=[r for r in p3["regions"] if r["source"]=="ocr-text" and r.get("text")]
    mixed=[r for r in p4["regions"] if r["source"]=="ocr-text" and r.get("text")]
    assert len(scan)>=2 and len(mixed)>=1
    assert all(0<=r["bbox_pt"][1]<r["bbox_pt"][3]<=p3["height_pt"] for r in scan)
    assert all((r["bbox_pt"][3]-r["bbox_pt"][1])<50 for r in scan)
    assert all((r["bbox_pt"][3]-r["bbox_pt"][1])<40 for r in mixed)
    assert [r["text"] for r in p4["regions"] if r["source"]=="text-layer"]==[
      "This native instruction must not be OCRed.", "This final line still uses its native text layer."]
    assert sum(r["type"]=="image" for r in p3["regions"])==1
    for page in result["pages"]:
        for r in page["regions"]:
            assert r["routing_reason"] and r["source"]
            if "image" in r:
                assert (out/r["image"]).read_bytes().startswith(b"\x89PNG\r\n\x1a\n")
                assert set(r["crop_bbox_pt"]) and all(v>=0 for v in r["crop_bbox_pt"])
    # Same two precisely generated crop inputs, with and without layout-boxes.
    old_out=a.out/"vanilla-ocr"
    run(a.exe,"ocr-vie",out/"ocr-inputs",old_out,"--scan")
    assert (out/"ocr-raw"/"predictions.json").read_bytes()==(old_out/"predictions.json").read_bytes()
    root_expected,_=load_hashed(root/"expected.json")
    expected=expected_document(root_expected,"r4-route-dev")
    scored=evaluate(expected,result)
    (a.out/"score.json").write_text(json.dumps(scored,ensure_ascii=False,indent=2)+"\n",encoding="utf8")
    print(f"{ns}\n{msg}")
    print("Smoke passed: no Node without sidecar on native+formula-only; 2 OCR jobs; same raw bytes with/without layout.")
    print(json.dumps({key:value for key,value in scored.items() if key not in ("cases","pages")},ensure_ascii=False))
    print(json.dumps(timing,ensure_ascii=False))


if __name__=="__main__":
    main()
