"""Compare unchanged stage-1 DEV sources, never the sealed R5 inputs."""
import argparse,collections,hashlib,json,re,subprocess
from pathlib import Path
P=argparse.ArgumentParser()
for f in ('work','baseline','candidate','out'): P.add_argument(f,type=Path)
args=P.parse_args()
root=Path(__file__).resolve().parents[3]
root4=args.work
files={
  'R4-layout':root4/'benchmarks/ocr/holdout-r4/layout-scan/target/sealed/two-columns.pdf',
  'R4-unicode':root4/'experiments/formula-review/target/r4-sealed/unicode/word-omml.pdf',
  'R5-regression':root/'experiments/formula-review/tests/fixtures/r5-six-malformed-ranges.pdf',
}
devroot=root/'target/r5-word-dev-67d97753b43b49aaa95edbfb72347c52'
measure=json.loads((Path(__file__).with_name('measurement-word-dev.json')).read_bytes())
for name,row in measure.items():
 src=devroot/name
 if hashlib.sha256(src.read_bytes()).hexdigest()!=row['sha256']: raise ValueError('DEV PDF mismatch')
 files[name]=src
args.out.mkdir()
result={}
for name,src in files.items():
 result[name]={'sha256':hashlib.sha256(src.read_bytes()).hexdigest(),'runs':{}}
 for symbol,exe in [('r4',args.baseline),('candidate',args.candidate)]:
  out=args.out/(name+'-'+symbol)
  subprocess.run([str(exe.resolve()),'extract',str(src.resolve()),str(out.resolve())],check=True,capture_output=True)
  layout=json.loads((out/'layout.json').read_bytes())
  assert result[name]['sha256']==layout['source_sha256']
  rows=[]
  for p in layout['pages']:
   lines=[{'text':l['text'],'source':l['source'],'bbox_pt':l['bbox_pt']} for l in p['lines']]
   counts=collections.Counter(g['source'] for l in p['lines'] for w in l['words'] for g in w['glyphs'])
   rows.append({'page':p['page'],'source':p['source'],'glyph_sources':counts,'lines':lines,
                'warnings':p.get('cmap_warnings',[])})
  result[name]['runs'][symbol]=rows
  print(name,symbol,collections.Counter(row['source'] for row in rows),
        sum(p['glyph_sources']['ocr-text'] for p in rows),
        sum(sum(w['entries'] for w in p['warnings']) for p in rows))
out=args.out/'evidence.json'
out.write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf8',newline='\n')
