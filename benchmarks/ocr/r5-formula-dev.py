"""Run detector on old R4 DEV only; store raw regions and reproducible score."""
import argparse,collections,json,shutil,subprocess
from pathlib import Path
from score_r4 import evaluate,expected_document,iou,tight_matching
a=argparse.ArgumentParser()
for name in ('runtime','dev_pdf','out'):a.add_argument(name,type=Path)
args=a.parse_args()
expectedpath=Path(__file__).with_name('holdout-r4')/'unicode/expected-unicode.json'
ref=expected_document(json.loads(expectedpath.read_bytes()),'unicode')
assert __import__('hashlib').sha256(args.dev_pdf.read_bytes()).hexdigest()==ref['sha256']
args.out.mkdir()
exe=args.runtime/'formula-review.exe'
def run(*argv):
 r=subprocess.run([str(exe.resolve()),*map(str,argv)],capture_output=True,encoding='utf8')
 if r.returncode:raise RuntimeError(r.stdout+r.stderr)
 print(r.stdout.strip())
prediction=args.out/'route'
run('extract',args.dev_pdf.resolve(),prediction.resolve(),'--route')
d=json.loads((prediction/'layout.json').read_bytes())
def compact(data):
 return {**data,'pages':[{**{k:v for k,v in p.items() if k not in ('lines','regions')},
                          'regions':[r for r in p['regions'] if r['type']!='symbol']} for p in data['pages']]}
base=args.dev_pdf.parents[5]/'benchmarks/ocr/evidence/r4-holdout/final/unicode-scoring-input.json'
old=json.loads(base.read_bytes())
categories=[]
for orig,expected in zip(old['pages'],ref['pages']):
 expected_regions=expected['regions']
 got=orig['regions']
 hits=tight_matching(expected_regions,got,'formula',.5)
 unmatched=[(i,r) for i,r in enumerate(got) if r['type']=='formula' and i not in hits.values()]
 for _,r in unmatched:
  shape=r['bbox_pt']
  h=max(iou(shape,z['bbox_pt']) for z in expected_regions if z['type']=='formula')
  text=max(iou(shape,z['bbox_pt']) for z in expected_regions if z['type']=='text')
  label='fragment/misaligned formula' if h>0 else 'inline variable in prose' if text>0 else 'isolated non-matching candidate'
  categories.append({'page':orig['page'],'id':r['id'],'bbox_pt':shape,'formula_iou':h,'text_iou':text,'category':label})
c=compact(d)
det=evaluate(ref,c)
print('DETECTION',det['formula_detection'],'FP R4 categories',collections.Counter(v['category'] for v in categories))
images=args.out/'formula-inputs';images.mkdir()
for p in c['pages']:
 for row in p['regions']:
  if row['type']=='formula':
   shutil.copyfile(prediction/row['image'],images/(row['id']+'.png'))
if any(images.iterdir()):
 raw=args.out/'int8.json'
 run('formula-plusm','int8',images.resolve(),raw.resolve())
 results=json.loads(raw.read_bytes())
 for p in c['pages']:
  for row in p['regions']:
   if row['type']=='formula' and row['id'] in results['predictions']:
    row['latex']=results['predictions'][row['id']]
else: results={}
ev={'config':{'exe_sha256':__import__('hashlib').sha256(exe.read_bytes()).hexdigest(),'input_sha256':ref['sha256']},
 'r4_fp':categories,'layout':c,'score':evaluate(ref,c),'timing':json.loads((prediction/'route-timing.json').read_bytes()),'formula_raw':results}
with (args.out/'evidence.json').open('x',encoding='utf8') as w:json.dump(ev,w,ensure_ascii=False,indent=2)
