"""Two-column positive and the existing single-column R4 scan control."""
import json,sys,subprocess,hashlib
from pathlib import Path
import pymupdf as f
from score_r4 import evaluate,expected_document
from score import text_norm
out,exe=map(Path,sys.argv[1:]);out.mkdir()
dest=out/"two-col.pdf"
d=f.open(); pg=d.new_page(width=595,height=842); font="helv"
left=[f'Left line {i}: sample from the west wing.' for i in range(1,9)]
right=[f'Right line {i}: check the east window.' for i in range(1,9)]
for x,m in ((47,left),(316,right)):
 for k,t in enumerate(m):pg.insert_text((x,180+25*k),t,fontname=font,fontsize=11)
pix=pg.get_pixmap(matrix=f.Matrix(2,2));img=f.open()
img.new_page(width=595,height=842).insert_image(pg.rect,pixmap=pix)
with dest.open('xb') as w:w.write(img.tobytes(deflate=True))
r4=Path(__file__).with_name('holdout-r4')/'layout-scan'
source=r4/'simulated-scan.pdf'
ref=expected_document(json.loads((r4/'expected.json').read_bytes()),'scan')
assert hashlib.sha256(source.read_bytes()).hexdigest()==ref['sha256']
results={}
for name,p in [('scan-r4',source),('scan-two-col',dest)]:
 rd=out/name
 cmd=[str(exe.resolve()),'extract',str(p.resolve()),str(rd.resolve()),'--route']
 run=subprocess.run(cmd,capture_output=True,encoding='utf8',check=True)
 print(name,run.stdout.strip(),flush=True)
 layout=json.loads((rd/'layout.json').read_bytes())
 for page in layout['pages']:page.pop('lines',None)
 timing=json.loads((rd/'route-timing.json').read_bytes())
 result={'source_sha256':layout['source_sha256'],'layout':layout,'timing':timing}
 if name=='scan-r4':
  result['score']=evaluate(ref,layout)
  print(result['score']['text_exact'],result['score']['text_cer'])
 else:
  text=[z['text'] for z in layout['pages'][0]['regions'] if z.get('text')]
  assert timing['ocr_requests']==2,(timing['ocr_requests'],text)
  assert len(text)==16 and all('Left line' in x for x in text[:8]) and all('Right line' in x for x in text[8:]),text
  result['expected_order']=left+right
  print('matched text',sum(text_norm(a)==text_norm(b) for a,b in zip(text,left+right)),'/',len(text))
 results[name]=result
with (out/'evidence.json').open('x',encoding='utf8') as f_out:json.dump(results,f_out,ensure_ascii=False,indent=2)
