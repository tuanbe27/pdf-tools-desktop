"""Frozen R5 one-shot inference and offline re-scoring. Never tune from this output."""
import argparse,collections,ctypes,hashlib,json,os,re,shutil,statistics,subprocess,time
from pathlib import Path
from score_r4 import count,evaluate

HERE=Path(__file__).resolve().parent
LOCK=HERE/'r5-final-config.json'
MANIFEST=HERE/'holdout-r5/expected.json'
MANIFEST_SHA='b3e173d416be273e22b27fe6a18fc196826517ef0324abf9714c84743f59fa0a'
MEM=2<<30
ASSETS=('formula-review.exe','formula-plusm-pack/onnxruntime.dll','formula-plusm-pack/plusm-int8.onnx','formula-plusm-pack/vocab.json')
def sha(path):
 with path.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def read(path):return json.loads(path.read_bytes())
def write(path,data):
 with path.open('x',encoding='utf8',newline='\n') as f:json.dump(data,f,ensure_ascii=False,indent=2);f.write('\n')
def git(*args):
 return subprocess.check_output(['git',*args],cwd=HERE.parents[1])
def available():
 class Status(ctypes.Structure):
  _fields_=[('size',ctypes.c_uint32),('load',ctypes.c_uint32)]+[(n,ctypes.c_uint64) for n in
   ('physical','available','page','page_available','virtual','virtual_available','ext')]
 s=Status();s.size=ctypes.sizeof(s)
 if not ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(s)):raise OSError('Cannot measure RAM')
 return s.available
def assets(runtime):
 paths=[runtime/x for x in ASSETS]
 paths.extend(sorted(p for p in (runtime/'ocr').rglob('*') if p.is_file()))
 assert len(paths)>len(ASSETS)
 return {p.relative_to(runtime).as_posix():sha(p) for p in paths}
def check_inputs(source):
 if sha(MANIFEST)!=MANIFEST_SHA:raise RuntimeError('Frozen R5 label hash mismatch')
 files=read(MANIFEST)['files']
 for n,d in files.items():
  if sha(source/n)!=d['sha256']:raise RuntimeError(f'Frozen PDF SHA mismatch: {n}')
 return files
def invoke(argv,log,timeout):
 start=time.perf_counter()
 with log.open('xb') as out:
  try:
   p=subprocess.run(list(map(str,argv)),stdout=out,stderr=subprocess.STDOUT,timeout=timeout)
   status=p.returncode
  except subprocess.TimeoutExpired:status='timeout'
 return {'exit_code':status,'wall_ms':(time.perf_counter()-start)*1000}
def refpage(p):
 return dict(page=p['page'],width_pt=612,height_pt=792,source=p['expected_text_source'],
   regions=[{**r,'type':r['kind'],'text':r.get('text','').strip()} for r in p['regions'] if r['kind']!='symbol'])
def target_text(expr):
 if not expr:return None
 # Exact alternate presentation with braces is safe only for this synthetic integer-fraction set.
 v=re.sub(r'\s+','',expr)
 match=re.fullmatch(r'\{?\\(?:dfrac|tfrac|frac)\{([0-9]+)\}\{([0-9]+)\}\}?',v)
 return tuple(map(int,match.groups())) if match else None
def score_doc(meta,raw,form,name):
 predictions=form.get('predictions',{})
 actual=raw['pages'];raw=raw.copy()
 raw['pages']=[{**p,'regions':[{**q,**({'latex':predictions[name[:-4]+'-'+q['id']]}
    if q['type']=='formula' and name[:-4]+'-'+q['id'] in predictions else {})}
    for q in p['regions'] if q['type']!='symbol' and (q['type']!='text' or 'text' in q)]} for p in actual]
 ref={'group':name,'pages':[refpage(p) for p in meta['pages']]}
 summary=evaluate(ref,raw)
 by_font={}
 for font in sorted({p['body_font'] for p in meta['pages']}):
  ids={p['page'] for p in meta['pages'] if p['body_font']==font}
  ff=evaluate({'group':font,'pages':[p for p in ref['pages'] if p['page'] in ids]},
   {**raw,'pages':[p for p in raw['pages'] if p['page'] in ids]})
  by_font[font]={k:ff[k] for k in ('text_exact','text_cer','page_source','formula_detection',
   'formula_token_exact','formula_safe_normalized_exact')}
 mode={}
 for place in ('inline','display'):
  pages={p['page'] for p in meta['pages'] if any(r.get('placement')==place for r in p['regions'])}
  ff=evaluate({'group':place,'pages':[p for p in ref['pages'] if p['page'] in pages]},
   {**raw,'pages':[p for p in raw['pages'] if p['page'] in pages]})
  mode[place]=ff['formula_detection']
 meaning=[]
 for case in summary['cases']:
  if case['type']!='formula':continue
  x,y=target_text(case['expected']),target_text(case['actual'])
  verdict=('missing_or_not_run' if not case['actual'] else
           'undetermined' if x is None or y is None else 'unchanged' if x==y else 'changed')
  meaning.append({'id':case['id'],'verdict':verdict,'expected':case['expected'],'actual':case['actual']})
 symbols=[q for p in actual for q in p['regions'] if q['type']=='symbol']
 return {**summary,'by_body_font':by_font,'by_formula_placement':mode,
   'symbol_expected':sum(q['kind']=='symbol' for p in meta['pages'] for q in p['regions']),
   'symbol_review_region_count':len(symbols),'fraction_meaning':meaning,
   'fraction_meaning_counts':dict(collections.Counter(m['verdict'] for m in meaning))}
def apply_meaning_review(summary, review):
 # Join only exact matched raw predictions; stale or duplicated review is an error.
 cases={m['id']:m for m in summary['fraction_meaning']}
 if review['compared_outputs']!=sum(bool(m['actual']) for m in cases.values()):
  raise ValueError('Meaning review output count mismatch')
 seen=set()
 for row in review['reviewed']:
  key=row['id']; case=cases.get(key)
  if (key in seen or case is None or not case['actual'] or
      row['expected']!=case['expected'] or row['actual']!=case['actual'] or
      row['verdict']!='confirmed_meaning_change' or not row.get('reason')):
   raise ValueError(f'Meaning review does not match raw case {key}')
  seen.add(key)
  case.update(verdict='confirmed_meaning_change',reason=row['reason'])
 counts=dict(collections.Counter(m['verdict'] for m in cases.values()))
 if len(seen)!=review['confirmed_meaning_changes'] or counts.get('unchanged',0)!=review['unchanged_value']:
  raise ValueError('Meaning review verdict count mismatch')
 summary['fraction_meaning_counts']=counts
 summary['confirmed_meaning_changes']=len(seen)
def score_once(evidence,output):
 files=read(MANIFEST)['files']; logs=read(evidence/'raw-regions.json'); form=read(evidence/'plusm-int8.json') if (evidence/'plusm-int8.json').exists() else {}
 review_path=evidence/'meaning-review.json'
 review=read(review_path) if review_path.is_file() else None
 if review is not None and review.keys()!=files.keys():raise ValueError('Meaning review PDF set mismatch')
 result={}
 for n,meta in files.items():
  raw=logs[n];result[n]=score_doc(meta,raw,form,n)
  x=result[n]
  if review is not None:apply_meaning_review(x,review[n])
  print(n,x['text_exact'],x['page_source'],x['formula_detection'],x['formula_safe_normalized_exact'],x['fraction_meaning_counts'],flush=True)
 write(output,result)
def run(runtime,source,evidence):
 files=check_inputs(source)
 cfg=read(LOCK)
 if git('show','HEAD:benchmarks/ocr/r5-final-config.json')!=LOCK.read_bytes():raise RuntimeError('Commit the exact config first')
 if cfg['runtime']!=assets(runtime):raise RuntimeError('Frozen runtime hash mismatch')
 if cfg['manifest_sha256']!=sha(MANIFEST):raise RuntimeError('Config label hash mismatch')
 if available()<MEM:raise RuntimeError('RAM below 2 GiB; no inference started')
 # The directory is a once-only marker. Never delete it to rerun the holdout.
 evidence.mkdir()
 write(evidence/'started.json',{'commit':git('rev-parse','HEAD').decode().strip(),
    'lock_sha256':sha(LOCK),'available_bytes':available()})
 target=evidence/'formula-crops';target.mkdir()
 exe=(runtime/'formula-review.exe').resolve()
 logs={}; timings={}; crops={}
 for name,meta in files.items():
  ph=evidence/name[:-4]
  entry=invoke([exe,'extract',(source/name).resolve(),ph.resolve(),'--route'],evidence/f'{name}.log',180)
  timings[name]=entry
  raw=read(ph/'layout.json') if (ph/'layout.json').is_file() else {'units':'pt-top-left','pages':[]}
  if raw['pages'] and raw.get('source_sha256')!=meta['sha256']:raise RuntimeError('Source hash differs in prediction output')
  for row in raw['pages']:
   row.pop('lines',None)
   for q in row['regions']:
    if q['type']=='formula' and q.get('image'):
     key=f"{name[:-4]}-{q['id']}.png"
     dest=target/key;shutil.copyfile(ph/q['image'],dest);crops[key]=sha(dest)
  logs[name]=raw
  if (ph/'route-timing.json').exists():entry.update(read(ph/'route-timing.json'))
  print(name,entry['exit_code'],entry.get('ocr_requests'),entry.get('formula_candidates'),flush=True)
 write(evidence/'raw-regions.json',logs);write(evidence/'crop-hashes.json',crops)
 if crops:
  limit=time.monotonic()+50
  while available()<MEM and time.monotonic()<limit:time.sleep(2)
  if available()>=MEM:
   timings['formula']=invoke([exe,'formula-plusm','int8',target.resolve(),(evidence/'plusm-int8.json').resolve()],evidence/'formula.log',240)
  else:timings['formula']={'skipped':'RAM below 2 GiB; inference not started','available_bytes':available()}
 else:timings['formula']={'skipped':'No detected formula crops'}
 write(evidence/'timing.json',timings)
 score_once(evidence,evidence/'score.json')

if __name__=='__main__':
 p=argparse.ArgumentParser()
 p.add_argument('mode',choices=['freeze','run','score'])
 p.add_argument('paths',nargs='+',type=Path)
 a=p.parse_args()
 if a.mode=='score' and len(a.paths)==2:score_once(*a.paths)
 elif a.mode=='freeze' and len(a.paths)==2:
  rt,src=a.paths; check_inputs(src)
  write(LOCK,{'manifest_sha256':sha(MANIFEST),'runtime':assets(rt),'settings':
   {'route':['extract','--route'],'formula':['formula-plusm','int8'],'min_ram_bytes':MEM,
    'dpi':144,'formula_crop_padding_pt':8,'word_uncertain_threshold':'strictly more than 1/2',
    'fraction_bar_width_pt':[5,90],'fraction_bar_height_pt':[.05,1.6],
    'formula_detection_iou':.5,'formula_workers':1,'scan_gutter':'35–65% body search, min 3% of page width',
    'score_protocol':'R4 matching, labels and export paths logged separately'}})
 elif a.mode=='run' and len(a.paths)==3:run(*a.paths)
 else:p.error('freeze RUNTIME PDFS | run RUNTIME PDFS NEW_EVIDENCE | score EVIDENCE NEW_SCORE')
