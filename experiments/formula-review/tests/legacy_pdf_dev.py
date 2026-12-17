"""Exercise the opt-in extract CLI on synthetic development PDFs, never R4 holdout."""
import argparse
from collections import Counter
import ctypes
from ctypes import wintypes
from hashlib import sha256
import json
from pathlib import Path
import platform
import re
import statistics
import subprocess
from itertools import zip_longest
import time


def write_new(path, data, binary=False):
    if binary:
        with path.open("xb") as f:
            f.write(data)
    else:
        with path.open("x", encoding="utf-8", newline="\n") as f:
            f.write(data)


def obj_stream(data):
    return b"<< /Length %d >>\nstream\n%s\nendstream" % (len(data), data)


def legacy_data():
    path = Path(__file__).parent / "fixtures" / "legacy-byte-reference.tsv"
    rows = [r.split("\t") for r in path.read_text(encoding="utf-8").splitlines() if not r.startswith("#")]
    assert len(rows) == 134
    return {
        "tcvn3": {char: bytes.fromhex(tcvn) for char, tcvn, _ in rows},
        "vni": {char: bytes.fromhex(vni) for char, _, vni in rows},
    }


def hexop(text):
    return "<" + text.hex().upper() + ">"


def make_fixture():
    facts = legacy_data()

    def encode(text, encoding):
        return b"".join((bytes([ord(c)]) if c.isascii() else facts[encoding][c]) for c in text)

    objects = [b"<< /Type /Catalog /Pages 2 0 R >>", None]

    def add(obj):
        objects.append(obj.encode("ascii") if isinstance(obj, str) else obj)
        return len(objects)

    good = add(obj_stream(b"""/CIDInit /ProcSet findresource begin
12 dict begin
begincmap
/CIDSystemInfo << /Registry (Adobe) /Ordering (UCS) /Supplement 0 >> def
/CMapName /DevFixtureUnicode def
/CMapType 2 def
1 begincodespacerange
<00> <FF>
endcodespacerange
3 beginbfchar
<41> <1EAE>
<20> <0020>
<42> <03A9>
endbfchar
endcmap
CMapName currentdict /CMap defineresource pop
end
end
"""))
    broken = add(obj_stream(b"not a CMap"))
    widths = " ".join("500" for _ in range(32, 256))
    tcv = add(f"<< /Type /Font /Subtype /Type1 /BaseFont /.VnDevPhi3 /FirstChar 32 /LastChar 255 /Widths [{widths}] >>")
    tcv_upper = add(f"<< /Type /Font /Subtype /Type1 /BaseFont /PREFIX+.VnDevPhi3H /FirstChar 32 /LastChar 255 /Widths [{widths}] >>")
    win_ansi = add(f"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica /Encoding /WinAnsiEncoding /FirstChar 32 /LastChar 255 /Widths [{widths}] >>")
    # A real overstrike model: a tone has zero advance. VNI bytes can be split
    # across adjacent TJ operands while retaining one underlying character.
    vni_overlays = {value[-1] for value in facts["vni"].values() if len(value) == 2}
    vni_widths = " ".join("0" if b in vni_overlays else "500" for b in range(32, 256))
    vni_font = add(f"<< /Type /Font /Subtype /Type1 /BaseFont /VNI-DevPhi3 /FirstChar 32 /LastChar 255 /Widths [{vni_widths}] >>")
    legacy_with_unicode = add(f"<< /Type /Font /Subtype /Type1 /BaseFont /.VnDeclared /ToUnicode {good} 0 R /FirstChar 32 /LastChar 255 /Widths [{widths}] >>")
    legacy_broken_unicode = add(f"<< /Type /Font /Subtype /Type1 /BaseFont /VNI-BadMap /ToUnicode {broken} 0 R /FirstChar 32 /LastChar 255 /Widths [{widths}] >>")
    cid_desc = add("<< /Type /Font /Subtype /CIDFontType2 /BaseFont /VNIDevCID /CIDSystemInfo << /Registry (Adobe) /Ordering (Identity) /Supplement 0 >> /DW 500 >>")
    cid = add(f"<< /Type /Font /Subtype /Type0 /BaseFont /VNI-UnmappedCID /Encoding /Identity-H /DescendantFonts [{cid_desc} 0 R] >>")
    pages = []
    expected = []

    def page(group, sources, content, expected_text, labels, reason=None):
        contents = add(obj_stream(content.encode("ascii")))
        fonts = " ".join(f"/F{k + 1} {font} 0 R" for k, font in enumerate(sources))
        page_ref = add(f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Contents {contents} 0 R /Resources << /Font << {fonts} >> >> >>")
        pages.append(page_ref)
        expected.append({"page": len(pages), "group": group, "source": labels, "text": expected_text, "reason_token": reason})

    def line(text, enc, face, y):
        return f"BT /F{face} 15 Tf 1 0 0 1 45 {y} Tm {hexop(encode(text, enc))} Tj ET"

    tcv_h, tcv_plain = "ÁP SUẤT CỦA Ê TÔ", "Phẫu diện đổi độ dốc."
    mixed = "Ứng xử ở điểm gió."
    mixed_pdf = (f"BT /F2 15 Tf 1 0 0 1 45 638 Tm {hexop(encode(mixed[0], 'tcvn3'))} Tj "
                 f"/F1 15 Tf {hexop(encode(mixed[1:], 'tcvn3'))} Tj ET")
    page("tcvn3", [tcv, tcv_upper],
         "\n".join([line(tcv_h, "tcvn3", 2, 700), line(tcv_plain, "tcvn3", 1, 669), mixed_pdf]),
         [tcv_h, tcv_plain, mixed], "text-layer-converted")

    vni_h, vni_plain = "Ỵ VÀ Ĩ LÀ CHỮ HOA", "Nhịp gõ ở bậc gỗ."
    vni_split_label = "gắng giữ đề cũ."
    span = encode(vni_split_label, "vni")
    # Divide bytes inside the pair a+é while staying in one TJ operator.
    assert span[1:3] == b"a\xe9"
    vni_split = f"BT /F1 15 Tf 1 0 0 1 45 638 Tm [{hexop(span[:2])} 15 {hexop(span[2:])}] TJ ET"
    page("vni", [vni_font],
         "\n".join([line(vni_h, "vni", 1, 700), line(vni_plain, "vni", 1, 669), vni_split]),
         [vni_h, vni_plain, vni_split_label], "text-layer-converted")

    page("explicit-unicode", [legacy_with_unicode], "BT /F1 15 Tf 1 0 0 1 45 700 Tm <412042> Tj ET",
         ["Ắ Ω"], "text-layer", "ToUnicode hợp lệ")
    page("cmap-damaged", [legacy_broken_unicode], "BT /F1 15 Tf 1 0 0 1 45 700 Tm <41D9> Tj ET",
         None, "ocr-text", "ToUnicode hỏng")
    page("cid-unmapped", [cid], "BT /F1 15 Tf 1 0 0 1 45 700 Tm <004100D9> Tj ET",
         None, "ocr-text", "Không có ánh xạ")
    page("mojibake", [win_ansi], "BT /F1 15 Tf 1 0 0 1 45 700 Tm <4769E1BB9B69> Tj ET",
         None, "ocr-text", "sai bảng mã")
    page("vni-stray-tail", [vni_font], "BT /F1 15 Tf 1 0 0 1 45 700 Tm <41F9> Tj ET",
         None, "ocr-text", "byte không hợp lệ")
    page("blank", [win_ansi], "", None, "ocr-text", "Không tìm thấy lớp chữ")
    page("vni-separated-tail", [vni_font], "BT /F1 15 Tf 1 0 0 1 45 700 Tm [<61> -250 <F9>] TJ ET",
         None, "ocr-text", "byte không hợp lệ")
    page("unambiguous-ascii", [win_ansi], "BT /F1 15 Tf 1 0 0 1 45 700 Tm (AC circuit.) Tj ET",
         ["AC circuit."], "text-layer")
    objects[1] = f"<< /Type /Pages /Count {len(pages)} /Kids [{' '.join(f'{obj} 0 R' for obj in pages)}] >>".encode("ascii")
    data = bytearray(b"%PDF-1.4\n%\xb5\xb6\xb7\xb8\n")
    starts = []
    for index, obj in enumerate(objects, 1):
        starts.append(len(data))
        data.extend(f"{index} 0 obj\n".encode("ascii") + obj + b"\nendobj\n")
    xref = len(data)
    data.extend(f"xref\n0 {len(objects) + 1}\n0000000000 65535 f \n".encode("ascii"))
    for offset in starts:
        data.extend(f"{offset:010d} 00000 n \n".encode("ascii"))
    data.extend(f"trailer\n<< /Size {len(objects) + 1} /Root 1 0 R >>\nstartxref\n{xref}\n%%EOF\n".encode("ascii"))
    return bytes(data), expected


def distance(a, b):
    prev = list(range(len(b) + 1))
    for i, x in enumerate(a, 1):
        row = [i]
        for j, y in enumerate(b, 1):
            row.append(min(row[j - 1] + 1, prev[j] + 1, prev[j - 1] + (x != y)))
        prev = row
    return prev[-1]


class MemoryCounters(ctypes.Structure):
    _fields_ = [("size", wintypes.DWORD), ("faults", wintypes.DWORD)] + [
        (key, ctypes.c_size_t) for key in (
            "peak", "working", "paged_peak", "paged", "nonpaged_peak",
            "nonpaged", "pagefile", "pagefile_peak")]


def run_cli(exe, pdf, out):
    start = time.perf_counter_ns()
    with subprocess.Popen([str(exe.resolve(strict=True)), "extract", str(pdf), str(out)]) as child:
        if child.wait(timeout=120):
            raise RuntimeError("Lệnh extract thất bại")
        wall_ms = (time.perf_counter_ns() - start) / 1e6
        mem = MemoryCounters()
        mem.size = ctypes.sizeof(mem)
        peak = None
        if platform.system() == "Windows":
            fn = ctypes.windll.kernel32.K32GetProcessMemoryInfo
            fn.argtypes = (wintypes.HANDLE, ctypes.POINTER(MemoryCounters), wintypes.DWORD)
            fn.restype = wintypes.BOOL
            if fn(child._handle, ctypes.byref(mem), mem.size):
                peak = mem.peak
    return {"wall_ms_process": wall_ms, "absolute_peak_working_set_bytes": peak}


def line_scores(got, wanted):
    pairs = list(zip_longest(got, wanted, fillvalue=""))
    return {
        "line_exact": f"{sum(x == y for x,y in pairs)}/{len(pairs)}",
        "char_errors": sum(distance(x, y) for x,y in pairs),
        "char_total": sum(map(len,wanted)),
    }


def score(layout, expected):
    tallies = Counter()
    result = []
    for a, ref in zip(layout["pages"], expected, strict=True):
        assert a["page"] == ref["page"]
        assert a["source"] == ref["source"], (a["page"], a["source"], a["routing_reason"])
        if ref["source"] == "ocr-text":
            assert all(line["status"] == "pending-ocr" for line in a["lines"])
        if ref["reason_token"] is not None:
            assert ref["reason_token"] in a["routing_reason"], (a["page"], a["routing_reason"])
        got = [line["text"] for line in a["lines"]]
        res = {"page": a["page"], "group": ref["group"], "expected": ref["text"], "predicted": got,
               "source": a["source"], "routing_reason": a["routing_reason"]}
        if ref["text"] is not None:
            assert len(got) == len(ref["text"])
            assert all(l["source"] == ref["source"] for l in a["lines"])
            res.update(line_scores(got, ref["text"]))
            assert res["char_errors"] == 0, res
        tallies[a["source"]] += 1
        result.append(res)
    glyphs = [g for line in layout["pages"][1]["lines"] for w in line["words"] for g in w["glyphs"]]
    assert any(g["code_hex"] == "61e9" and g["text"] == "ắ" for g in glyphs)
    assert any(g["code_hex"] == "f2" and g["text"] == "ị" for g in glyphs)
    return {"page_source_tallies": dict(tallies), "results": result}


def score_baseline(layout, expected):
    baseline = []
    for previous, label in zip(layout["pages"], expected, strict=True):
        assert previous["page"] == label["page"]
        prediction = [line["text"] for line in previous["lines"]]
        row = {"page": previous["page"], "group": label["group"], "predicted": prediction}
        if label["text"] is not None:
            row.update(line_scores(prediction,label["text"]))
        baseline.append(row)
    return baseline


def review_summary(html, pages):
    m = re.search(r"<script id=\"source\"[^>]*>(.*?)</script>", html, re.DOTALL)
    if not m:
        raise ValueError("Không tìm thấy dữ liệu trang soát")
    data = json.loads(m.group(1))
    for row in data["rows"]:
        assert row["source"] in ("text-layer", "text-layer-converted", "ocr-text")
        assert row["routing_reason"] in row["sourceLabel"]
        if row["source"] == "ocr-text":
            assert row["raw"] is None and row["informational"], row
        else:
            assert row["raw"] and not row["informational"], row
    for page in pages:
        assert any(f"Trang {page['page']} · {page['routing_reason']}" in r["sourceLabel"]
                   for r in data["rows"])
    return {"review_rows":len(data["rows"]), "informational_rows":sum(r["informational"] for r in data["rows"])}


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--exe", type=Path)
    p.add_argument("--out", required=True, type=Path)
    p.add_argument("--baseline-exe", type=Path)
    p.add_argument("--score-only", action="store_true", help="Chấm lại layout đã lưu, không chạy EXE")
    args = p.parse_args()
    pdf, expected = make_fixture()
    if args.score_only:
        saved = args.out / "candidate" / "layout.json"
        if not saved.is_file():
            saved = args.out / "layout.json"
        layout = json.loads(saved.read_text(encoding="utf-8"))
        assert layout["source_sha256"] == sha256(pdf).hexdigest()
        outcome = score(layout, expected)
        control = args.out / "baseline" / "layout.json"
        if control.is_file():
            baseline_layout = json.loads(control.read_text(encoding="utf-8"))
            assert baseline_layout["source_sha256"] == layout["source_sha256"]
            outcome["baseline_without_legacy_conversion"] = score_baseline(baseline_layout, expected)
        print(json.dumps(outcome, ensure_ascii=False, indent=2))
        return
    if args.exe is None:
        p.error("--exe bắt buộc khi chạy đo")
    args.out.mkdir()
    path = args.out / "legacy-dev.pdf"
    write_new(path, pdf, binary=True)
    write_new(args.out / "labels.json", json.dumps(expected, ensure_ascii=False, indent=2) + "\n")
    result = args.out / "result"
    runs = [run_cli(args.exe, path, result)]
    layout = json.loads((result / "layout.json").read_text(encoding="utf-8"))
    assert layout["source_sha256"] == sha256(pdf).hexdigest()
    outcome = score(layout, expected)
    outcome.update(review_summary((result / "review.html").read_text(encoding="utf-8"), layout["pages"]))
    for i in (2, 3):
        replica = args.out / f"result-{i}"
        runs.append(run_cli(args.exe, path, replica))
        for name in ("layout.json", "predictions.json"):
            assert (replica / name).read_bytes() == (result / name).read_bytes()
    if args.baseline_exe is not None:
        baseline_runs = [run_cli(args.baseline_exe, path, args.out / f"baseline-{i}") for i in (1, 2, 3)]
        b_layout = args.out / "baseline-1" / "layout.json"
        assert all(b_layout.read_bytes() == (args.out / f"baseline-{i}" / "layout.json").read_bytes() for i in (2, 3))
        baseline_layout = json.loads(b_layout.read_text(encoding="utf-8"))
        assert baseline_layout["source_sha256"] == layout["source_sha256"]
        outcome["baseline_without_legacy_conversion"] = score_baseline(baseline_layout, expected)
    write_new(args.out / "score.json", json.dumps(outcome, ensure_ascii=False, indent=2) + "\n")
    def describe(exe, measurements):
        durations = sorted(item["wall_ms_process"] for item in measurements)
        return {"executable_sha256": sha256(exe.read_bytes()).hexdigest(),
                "runs": measurements, "p50_ms": statistics.median(durations),
                "p95_ms_nearest_rank": durations[-1]}
    timing = {
        "source_sha256": layout["source_sha256"],
        "os": platform.platform(), "cpu": platform.processor(), "python": platform.python_version(),
        "scope": "Windows child process for whole 10-page CLI extract including reading and output",
        "candidate": describe(args.exe, runs),
    }
    if args.baseline_exe is not None:
        timing["baseline"] = describe(args.baseline_exe, baseline_runs)
    write_new(args.out / "timing.json", json.dumps(timing, ensure_ascii=False, indent=2) + "\n")
    print("Legacy extract dev smoke passed")


if __name__ == "__main__":
    main()
