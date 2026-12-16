"""Score a JSON dictionary of region IDs to OCR output. Python 3.10+, no dependencies."""
import argparse
import json
import re
import sys
import unicodedata
from pathlib import Path
from hashlib import sha256

ROOT = Path(__file__).resolve().parent


def unique(items):
    result = {}
    for k, v in items:
        if k in result:
            raise ValueError(f"duplicate JSON key: {k}")
        result[k] = v
    return result


def read_json(path):
    return json.loads(path.read_text("utf-8-sig"), object_pairs_hook=unique)


def load_reference():
    spec = read_json(ROOT / "expected.json")
    cases = spec["cases"]
    assert len(cases) == len({c["id"] for c in cases}) == 72
    for q in ("clear", "scan"):
        for p in ("1","2","3"):
            filtered = [c for c in cases if c["quality"]==q and c["page"]==int(p)]
            assert [c["zone"] for c in filtered] == spec["reading_order"][p]
            assert [(c["column"], c["row"], c["type"]) for c in filtered] == [
                (col, row, kind) for col in (1,2) for row in (1,2,3)
                for kind in ("text","formula")]
    for case in cases:
        assert case["expected"].strip()
        assert re.fullmatch(r"[MPA]0[1-6]-(text|formula)-(scan|clear)",case["id"])
        assert case["id"] == case["zone"] + "-" + case["quality"]
        assert case["image"] == "crops/" + case["id"] + ".png"
        assert (ROOT / case["image"]).read_bytes().startswith(b"\x89PNG\r\n\x1a\n")
        x0,y0,x1,y1 = case["bbox_pt"]
        w,h = spec["size_pt"]
        assert 0 < x0 < x1 < w and 0 < y0 < y1 < h
    for name in ("source_pdf","scan_pdf"):
        assert spec[name] in ("01-phieu-luyen-tap.pdf","02-phieu-scan.pdf")
        assert (ROOT / spec[name]).read_bytes().startswith(b"%PDF-")
    ref = {c["id"]:c for c in cases}
    assert all(ref[c["zone"]+"-clear"]["expected"]==c["expected"] for c in cases)
    return ref


def text_norm(s):
    return " ".join(unicodedata.normalize("NFC",s).split())


def math_tokens(s):
    # Keep TeX command boundaries; do not collapse "\sin x" into "\sinx".
    return re.findall(r"\\(?:[a-zA-Z]+|.)|[0-9]+|\S",unicodedata.normalize("NFC",s))


def distance(a,b):
    """Levenshtein on NFC Unicode code points; space linear in the shorter side."""
    if len(a)<len(b):
        a,b=b,a
    prev=list(range(len(b)+1))
    for i,x in enumerate(a,1):
        row=[i]
        for j,y in enumerate(b,1):
            row.append(min(row[-1]+1,prev[j]+1,prev[j-1]+(x!=y)))
        prev=row
    return prev[-1]


def score(reference, predictions, kind):
    if not isinstance(predictions,dict):
        raise ValueError("Expected JSON object id -> string")
    unknown = predictions.keys() - reference.keys()
    if unknown:
        raise ValueError(f"Unknown IDs: {sorted(unknown)}")
    if not all(type(v) is str or v is None for v in predictions.values()):
        raise ValueError("Predictions must be strings or null")
    report={"version":"gon-ocr-1","scope":kind,"groups":{},"cases":[]}
    for key, case in reference.items():
        t,q=case["type"],case["quality"]
        if kind!="all" and t!=kind:
            continue
        group = report["groups"].setdefault(t+"/"+q,
                    {"n":0,"exact":0,"wrong":0,"empty":0,"missing":0})
        truth=case["expected"]
        raw=predictions.get(key) or ""
        fn=text_norm if t=="text" else math_tokens
        expected,actual = fn(truth),fn(raw)
        status = ("missing" if key not in predictions else "empty" if not actual else
                  "exact" if expected==actual else "wrong")
        row={"id":key,"status":status,"expected":truth,"actual":predictions.get(key)}
        group["n"]+=1
        group[status]+=1
        if t=="text":
            row["edits"]=distance(expected,actual)
            row["chars"]=len(expected)
            for field in ("edits","chars"):
                group[field]=group.get(field,0)+row[field]
        report["cases"].append(row)
    for group in report["groups"].values():
        group["exact_pct"]=round(100*group["exact"]/group["n"],4)
        if "chars" in group:
            group["cer_pct"]=round(100*group["edits"]/group["chars"],4)
    return report


def self_test(ref):
    if not __debug__:
        raise ValueError("Do not use Python -O: assertions are required")
    assert distance("kitten","sitting")==3
    assert distance("","khó")==3
    assert text_norm(" ấ  \n  b ")=="ấ b"
    assert math_tokens(r"\sin x")!=math_tokens(r"\sinx")
    assert math_tokens(r"x ^ {2}") == math_tokens("x^{2}")
    assert math_tokens(r"x^2") != math_tokens("x^{2}")
    perfect = {key:c["expected"] for key,c in ref.items()}
    groups=score(ref,perfect,"all")["groups"]
    assert len(groups)==4 and all(g["exact"]==g["n"]==18 for g in groups.values())
    del perfect["A01-formula-clear"]
    perfect["A02-formula-clear"] = None
    perfect["A03-formula-clear"] = "x"
    perfect["M01-text-scan"] += "!"
    groups=score(ref,perfect,"all")["groups"]
    assert groups["text/scan"]["edits"]==1
    assert all(groups["formula/clear"][k]==1 for k in ("wrong","missing","empty"))
    assert groups["formula/clear"]["exact"]==15
    assert score(ref,{},"text")["groups"]["text/clear"]["cer_pct"]==100
    for invalid in ({"other":""},{"M01-text-clear":4}):
        try:
            score(ref,invalid,"text")
        except ValueError:
            pass
        else:
            raise AssertionError("Malformed predictions accepted")
    print("Reference and scorer checks passed (72 inputs; synthetic controls only, not OCR).")


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("predictions",nargs="?",type=Path)
    parser.add_argument("--kind",choices=["text","formula","all"],default="all")
    parser.add_argument("--out",type=Path,help="New JSON report; refuses overwrite")
    parser.add_argument("--self-test",action="store_true")
    args=parser.parse_args()
    ref=load_reference()
    if args.self_test:
        self_test(ref)
    if not args.predictions:
        if not args.self_test:
            parser.error("Supply predictions.json or use --self-test")
        return
    report=score(ref,read_json(args.predictions),args.kind)
    report["expected_sha256"]=sha256((ROOT/"expected.json").read_bytes()).hexdigest()
    report["predictions_sha256"]=sha256(args.predictions.read_bytes()).hexdigest()
    print(json.dumps(report["groups"],indent=2))
    if args.out:
        with args.out.open("x",encoding="utf8") as f:
            json.dump(report,f,indent=2,ensure_ascii=False)
            f.write("\n")


if __name__=="__main__":
    try:
        main()
    except (OSError,ValueError) as error:
        sys.exit(str(error))
