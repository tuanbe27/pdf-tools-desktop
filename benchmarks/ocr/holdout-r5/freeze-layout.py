"""Label known source regions from rendering only (no extraction or OCR)."""
import copy,hashlib,json,sys
from pathlib import Path
import numpy as np
import pymupdf as pdf

source,out=map(Path,sys.argv[1:])
reference=json.loads((source/'expected-author.json').read_text('utf8'))
forms={}
# Manually set per document body font from the rendered visual bands, in points.
GUIDES={
'free':[
[(65,65,540,90),(65,91,540,115),(65,116,540,140),
 (69,145,295,161),(310,145,538,161),(69,162,295,176),(310,162,538,176),
 (64,177,540,195),(64,690,540,714)],
[(65,66,289,90),(65,91,289,115),(314,90,540,114),(314,116,540,139)],
[(65,65,540,90),(65,91,540,115),(65,116,540,141),(65,142,540,161),
 (65,165,540,185),(65,190,540,210),(65,215,540,239)],
[(65,65,540,90),(65,91,540,115),(65,116,540,141),(75,150,330,166),(65,177,540,202)],
[(65,65,540,90),(65,91,540,115),(65,116,540,141),(65,143,540,162)],
[(65,65,289,90),(65,91,289,115),(314,90,540,114),(314,116,540,139)],
[(65,65,540,90),(65,91,540,115),(65,116,540,140)],
[(65,65,540,90),(65,91,540,115),(65,116,540,140),(65,142,540,168)]],
'windows':[
[(65,65,540,89),(65,90,540,113),(65,114,540,133),
 (69,139,295,153),(310,139,538,153),(69,154,295,166),(310,154,538,166),
 (64,167,540,184),(64,690,540,714)],
[(65,65,289,89),(65,91,289,113),(314,90,540,112),(314,115,540,137)],
[(65,65,540,89),(65,91,540,113),(65,115,540,138),(65,140,540,160),
 (65,162,540,181),(65,185,540,206),(65,209,540,232)],
[(65,65,540,89),(65,91,540,113),(65,115,540,136),(75,145,330,160),(65,172,540,197)],
[(65,65,540,89),(65,90,540,113),(65,114,540,134),(65,136,540,157)],
[(65,65,289,90),(65,91,289,113),(314,90,540,114),(314,115,540,137)],
[(65,65,540,89),(65,91,540,113),(65,115,540,136)],
[(65,65,540,89),(65,91,540,113),(65,115,540,136),(65,139,540,164)]]}

def bounds(matrix,box):
 l,t,r,b=(int(v*2) for v in box)
 ys,xs=np.where(matrix[t:b,l:r])
 if not len(xs):raise ValueError(f"Empty authored visual region: {box}")
 return [float((xs.min()+l)/2),float((ys.min()+t)/2),float((xs.max()+l+1)/2),float((ys.max()+t+1)/2)]

records={}
for item in sorted(source.glob('*.pdf')):
 group,mode=item.stem.split('-')
 pages=copy.deepcopy(reference[group])
 with pdf.open(item) as doc:
  assert len(doc)==len(pages)==8
  provenance=[]
  for page,exp,guide in zip(doc,pages,GUIDES[group]):
   assert page.rect.width==612 and page.rect.height==792
   pix=page.get_pixmap(matrix=pdf.Matrix(2,2),colorspace=pdf.csGRAY)
   mask=np.frombuffer(pix.samples,np.uint8).reshape(pix.height,pix.width)<110
   # Fraction is drawn with one distinct short horizontal bar near known content.
   bars=[v['rect'] for v in page.get_drawings() if 6<=v['rect'].width<=42 and v['rect'].height<1]
   assert len(bars)==1
   a=bars[0]
   frame=(a.x0-.75,a.y0-12,a.x1+.75,a.y1+12)
   ink=bounds(mask,frame)
   # Prevent a nearby label from claiming the fraction pixels.
   l,t,r,b=(int(v*2) for v in frame); mask[t:b,l:r]=False
   # Ignore the grid stroke; narrowing to authored table cell placement preserves labels.
   mask[mask.sum(axis=1)>410,:]=False
   mask[:,mask.sum(axis=0)>75]=False
   slots=iter([(60,30,550,59)]+guide+[(60,727,550,770)])
   for lab in exp['regions']:
    lab['bbox_pt']=ink if lab['kind']=='formula' else bounds(mask,next(slots))
    if lab['kind']=='formula':
     lab['expected_source']='formula-review' if mode=='print' else 'formula-region'
   assert next(slots,None) is None
   provenance.append(sorted({font[3] for font in page.get_fonts(full=True)}))
  records[item.name]=dict(sha256=hashlib.sha256(item.read_bytes()).hexdigest(),bytes=item.stat().st_size,
   producer=doc.metadata.get('producer'),body_font_group=group,export_mode=mode,
   local_only=True,actual_font_resources=provenance,pages=pages)
assert len(records)==4
payload=dict(schema='gonpdf-r5-frozen-v1',coordinates='top-left PDF points; ink bounding box',
 windows='Windows 11 24H2 26100.10251',word='16.0.17932.20670',engine_runs=0,files=records)
with out.open('x',encoding='utf8',newline='\n') as f:
 json.dump(payload,f,indent=2,ensure_ascii=False); f.write('\n')
print(hashlib.sha256(out.read_bytes()).hexdigest(),sum(len(q['pages']) for q in records.values()),'pages')
