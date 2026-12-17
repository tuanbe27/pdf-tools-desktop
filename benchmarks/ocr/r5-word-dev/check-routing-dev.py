"""Stage 4 DEV-only checks on the four Word exports from step 1a."""
from pathlib import Path
import subprocess as sub
import sys,json,hashlib,uuid
root,exe=map(Path,sys.argv[1:3])
dest=root/('route4-'+uuid.uuid4().hex)
dest.mkdir()
fixtures=json.loads((Path(__file__).with_name("measurement-word-dev.json")).read_bytes())
evidence={}
for name,h in fixtures.items():
 p=root/name
 assert hashlib.sha256(p.read_bytes()).hexdigest()==h['sha256']
 out=dest/p.stem
 r=sub.run([str(exe.resolve()),'extract',str(p.resolve()),str(out.resolve()),'--route'],capture_output=True,encoding='utf8')
 if r.returncode:raise SystemExit(r.stdout+r.stderr)
 data=json.loads((out/'layout.json').read_bytes())
 timing=json.loads((out/'route-timing.json').read_bytes())
 pages=data['pages']
 print(name,timing['ocr_requests'],timing['formula_candidates'])
 for p0 in pages:print(p0['page'],p0['source'],[(a['type'],a['missing_glyphs']) for a in p0['regions'] if a['type']!='text'])
 assert len(pages)==2 and all(p0['source']=='text-layer' for p0 in pages)
 assert timing['ocr_requests']==0
 if 'print' in name:
  assert all(p0['print_to_pdf'] for p0 in pages)
  f=[q for p0 in pages for q in p0['regions'] if q['type']=='formula' and q['missing_glyphs']]
  assert len(f)==1 and sum(q['missing_glyphs'] for q in f)==2 and all('text' not in q for q in f)
  assert sum(q['missing_glyphs'] for q in pages[0]['regions'] if q['type']=='symbol')==2
  assert all(any(x in q.get('text','') for q in pages[0]['regions']) for x in ('D03 Bình hứng nước.','D04 Thước có vạch chia.'))
  assert 'Nên dùng' in (out/'review.html').read_text('utf8')
 else:
  assert not any(p0['print_to_pdf'] for p0 in pages)
 for p0 in pages: p0.pop('lines',None)
 evidence[name]={'sha256':h['sha256'],'pages':pages,'timing':timing}
with Path(sys.argv[3]).open('x',encoding='utf8') as f:json.dump(evidence,f,indent=2,ensure_ascii=False)
