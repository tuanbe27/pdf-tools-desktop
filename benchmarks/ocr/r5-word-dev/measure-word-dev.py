import sys,json,collections,subprocess,hashlib,re,unicodedata
from pathlib import Path
import pymupdf as f
p,exe=Path(sys.argv[1]),sys.argv[2]
labels=json.loads((p/"expected.json").read_text("utf8"))
expected=lambda s:unicodedata.normalize("NFC",s)
def detect(s,w):
 return bool(re.search(r'(?<!\w)'+re.escape(w)+r'(?!\w)',s))
def score(labs,lines):
 s=expected(" ".join(" ".join(lines).split()))
 return [w[:3] for w in labs if detect(s,expected(w))]
report={}
for pdf in sorted(p.glob("*.pdf")):
 out=p/(pdf.stem+"-baseline")
 if not out.exists(): subprocess.run([exe,"extract",str(pdf),str(out)],capture_output=True,encoding="utf8",check=True)
 layout=json.loads((out/"layout.json").read_text("utf8"))
 pdfium=None
 try:
  import pypdfium2 as pf; import pypdfium2_raw as raw_pf
  pdfium=pf.PdfDocument(pdf)
 except ImportError: pass
 env=f.open(pdf)
 pages=[]
 for pi,pg in enumerate(env):
  lp=layout["pages"][pi]; labs=labels[pi] if pi<len(labels) else []
  gs=[g for l in lp["lines"] for w in l["words"] for g in w["glyphs"]]
  rtl=[l["text"] for l in lp["lines"] if l["source"]!="ocr-text"]
  raw=pg.get_text()
  ip=pdfium[pi].get_textpage() if pdfium else None
  if ip:
   it=ip.get_text_range()
   pc=[{"codepoint":raw_pf.FPDFText_GetUnicode(ip.raw,i),"bbox_pt_bottom_left":ip.get_charbox(i)} for i in range(ip.count_chars()) if not raw_pf.FPDFText_IsGenerated(ip.raw,i)]
  else: it=None;pc=None
  fs=[]
  for font in pg.get_fonts(full=True):
   x=font[0]; get=lambda k:env.xref_get_key(x,k)
   k,v=get("ToUnicode")
   cm=env.xref_stream(int(v.split()[0])).decode("latin-1") if k=="xref" else None
   malformed=[]
   for token in re.findall(r"beginbf(?:char|range)\b(.*?)endbf(?:char|range)",cm or "",re.S):
    for line in token.splitlines():
     h=re.findall(r"<([0-9a-fA-F]+)>",line)
     if len(h)>=2 and len(h[-1])%4: malformed.append(line.strip())
   fs.append(dict(name=font[3],encoding=font[5],subtype=font[2],cmap=bool(cm),malformed=malformed))
  pages.append(dict(page=pi+1,source=lp["source"],reason=lp.get("routing_reason"), expected=len(labs),match=score(labs,rtl),mupdf_match=score(labs,raw.splitlines()),pdfium_match=score(labs,it.splitlines()) if it is not None else None,pdfium_chars=pc,pdfium_raw=it,counts=dict(collections.Counter((g["source"]+" | "+g["font"]) for g in gs)),fonts=fs,rust_lines=rtl,mupdf=raw))
 report[pdf.name]=dict(sha256=hashlib.sha256(pdf.read_bytes()).hexdigest(),producer=env.metadata.get("producer"),pages=pages)
with (p/("measurement-pdfium.json" if pdfium is not None else "measurement.json")).open("x",encoding="utf8") as w: json.dump(report,w,indent=2,ensure_ascii=False)
for name,item in report.items():
 print(name,item["producer"],item["sha256"])
 for g in item["pages"]:
  print(g["page"],g["source"],g["reason"],len(g["match"]),"/",g["expected"],"mupdf",len(g["mupdf_match"]),"missing",list(sorted(set(g["mupdf_match"])-set(g["match"]))),g["counts"])
  print("fonts",g["fonts"])
