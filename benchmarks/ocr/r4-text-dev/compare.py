"""Windows no-network DEV-only PDF comparison; never run against holdout."""
import argparse
import ctypes
from ctypes import wintypes
import hashlib
import json
import os
from pathlib import Path
import platform
import statistics
import subprocess
import sys
import time

DEV=Path(__file__).resolve().parent
COL=["Worksheet heading crosses both columns to anchor this page",
     "Left column, first line.", "Left column, second line.", "Left column, third line.",
     "Right column, first line.", "Right column, second line.", "Right column, third line."]

def fixture():
    pos=[(180,740,0),(45,670,1),(330,670,4),(45,650,2),(330,650,5),(45,630,3),(330,630,6)]
    ops="".join(f"BT /F1 12 Tf 1 0 0 1 {x} {y} Tm ({COL[i]}) Tj ET\n" for x,y,i in pos).encode("ascii")
    objs=[b"<< /Type /Catalog /Pages 2 0 R >>",
          b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
          b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 620 800] /Resources << /Font << /F1 4 0 R >> >> /Contents 5 0 R >>",
          b"<< /Type /Font /Subtype /Type1 /BaseFont /Courier /Encoding /WinAnsiEncoding >>",
          f"<< /Length {len(ops)} >>\nstream\n".encode()+ops+b"endstream"]
    doc=bytearray(b"%PDF-1.4\n")
    starts=[]
    for i,obj in enumerate(objs,1):
        starts.append(len(doc))
        doc.extend(f"{i} 0 obj\n".encode()+obj+b"\nendobj\n")
    offset=len(doc)
    doc.extend(b"xref\n0 6\n0000000000 65535 f \n")
    for start in starts:
        doc.extend(f"{start:010} 00000 n \n".encode())
    doc.extend(f"trailer\n<< /Size 6 /Root 1 0 R >>\nstartxref\n{offset}\n%%EOF\n".encode())
    return bytes(doc)

def save(path,data):
    with path.open("x",encoding="utf-8",newline="\n") as f:
        json.dump(data,f,ensure_ascii=False,indent=2)
        f.write("\n")

class Counters(ctypes.Structure):
    _fields_=[("size",wintypes.DWORD),("faults",wintypes.DWORD)]+[
        (key,ctypes.c_size_t) for key in ("peak","ws","paged_peak","paged","nonpaged_peak",
                                          "nonpaged","pagefile","pagefile_peak")]

def run(cmd,layout):
    start=time.perf_counter()
    with subprocess.Popen(cmd,stdout=subprocess.PIPE,stderr=subprocess.PIPE,encoding="utf-8",
                          env={**os.environ,"PYTHONUTF8":"1"}) as p:
        stdout,stderr=p.communicate(timeout=120)
        ms=(time.perf_counter()-start)*1000
        counters=Counters()
        counters.size=ctypes.sizeof(counters)
        func=ctypes.windll.kernel32.K32GetProcessMemoryInfo
        func.argtypes=(wintypes.HANDLE,ctypes.POINTER(Counters),wintypes.DWORD)
        func.restype=wintypes.BOOL
        peak=counters.peak if func(p._handle,ctypes.byref(counters),counters.size) else None
        if p.returncode: raise RuntimeError(stderr)
    return json.loads(layout.read_text(encoding="utf-8") if layout else stdout),ms,peak

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--exe",type=Path)
    parser.add_argument("--out",type=Path)
    parser.add_argument("--pdfium-child",nargs=2,metavar=("OUTPUT","DEV_NAME"))
    args=parser.parse_args()
    names=("01-phieu-luyen-tap.pdf","02-phieu-scan.pdf","two-columns.pdf")
    if args.pdfium_child:
        import pypdfium2
        directory,name=args.pdfium_child
        if name not in names: parser.error("not a DEV PDF")
        path=(Path(directory) if name==names[2] else DEV.parent)/name
        if name==names[2] and path.read_bytes()!=fixture(): parser.error("not the exact DEV fixture")
        pages=[]
        with pypdfium2.PdfDocument(path) as doc:
            for i,page in enumerate(doc,1):
                text=page.get_textpage()
                try: pages.append({"page":i,"text":text.get_text_range(),"chars":text.count_chars()})
                finally: text.close();page.close()
        print(json.dumps({"pages":pages},ensure_ascii=False))
        return
    import pypdfium2_raw
    if not args.exe or not args.out: parser.error("expected --exe and --out")
    root=args.out.resolve()
    root.mkdir()
    cols=root/names[2]
    with cols.open("xb") as f: f.write(fixture())
    dll=Path(pypdfium2_raw.__file__).with_name("pdfium.dll")
    sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
    config={"windows":platform.platform(),"cpu":os.environ.get("PROCESSOR_IDENTIFIER"),
            "exe_sha256":sha(args.exe),"exe_bytes":args.exe.stat().st_size,
            "pdfium_version":"153.0.7999.0","pdfium_dll_sha256":sha(dll),"pdfium_dll_bytes":dll.stat().st_size,
            "lopdf":"0.38.0","pypdfium2":"5.13.0","repeats":3}
    snapshots={}
    timing={}
    for file in (DEV.parent/names[0],DEV.parent/names[1],cols):
        config[file.name]=sha(file)
        snapshots[file.name]={}
        timing[file.name]={}
        for key in ("lopdf-layout","lopdf-plain","pdfium"):
            durations=[];peaks=[]
            for repeat in range(config["repeats"]):
                exe=args.exe.resolve()
                out=root/f"{file.stem}-layout-{repeat}"
                argv={"lopdf-layout":[exe,"extract",file,out],
                      "lopdf-plain":[exe,"--dev-lopdf-plain",file],
                      "pdfium":[sys.executable,Path(__file__).resolve(),"--pdfium-child",root,file.name]}[key]
                data,ms,peak=run(argv,out/"layout.json" if key=="lopdf-layout" else None)
                durations.append(ms);peaks.append(peak)
                if repeat==0: snapshots[file.name][key]=data
            timing[file.name][key]={"duration_ms":durations,"median_ms":statistics.median(durations),
                                    "p95_ms":max(durations),"peak_working_set_bytes":peaks}
    save(root/"config.json",config)
    save(root/"predictions.json",snapshots)
    save(root/"timing.json",timing)
    actual=[l["text"] for l in snapshots[names[2]]["lopdf-layout"]["pages"][0]["lines"]]
    save(root/"column-order.json",{"expected":COL,"extracted":actual})
    if actual!=COL: raise SystemExit("Two-column dev order is not exact")

if __name__=="__main__":
    main()
