"""Run only the published R5 DEV set, with optional fresh +M on new crops."""
import argparse, hashlib, json, re, shutil, subprocess, sys
from pathlib import Path

BASE=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(BASE))
from score_r4 import tight_matching
from score import normalized_math
def read(p):return json.loads(p.read_bytes())
def put(p,data):
    with p.open('x',encoding='utf8',newline='\n') as f:
        json.dump(data,f,ensure_ascii=False,indent=2);f.write('\n')
def sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def execute(exe,*argv):
    p=subprocess.run([exe,*map(str,argv)],capture_output=True,encoding='utf8')
    if p.returncode: raise RuntimeError(p.stdout+p.stderr)

def measure(exe,source,output,previous):
    meta=read(BASE/'holdout-r5/expected.json')['files']
    published=BASE/'evidence/r5-holdout'
    original=read(published/'raw-regions.json')
    for filename,m in meta.items():
        if sha(source/filename)!=m['sha256']:raise ValueError('Expected exact R5 DEV file '+filename)
    output.mkdir()
    results={}
    for filename in meta:
        stem=Path(filename).stem
        route=output/stem
        execute(exe,'extract',source/filename,route,'--route','--formula-check')
        layout=read(route/'layout.json')
        if layout['source_sha256']!=meta[filename]['sha256']: raise ValueError('Layout provenance')
        form=[r for p in layout['pages'] for r in p['regions'] if r['type']=='formula']
        old_form=[r for p in original[filename]['pages'] for r in p['regions'] if r['type']=='formula']
        if [r['bbox_pt'] for r in form]!=[r['bbox_pt'] for r in old_form]:
            raise ValueError('Formula detector coordinates changed; do not join by synthetic order')
        predictions=output/(stem+'-plusm.json')
        if previous is None:
            batch=output/(stem+'-crops'); batch.mkdir()
            for r in form: shutil.copyfile(route/r['image'],batch/Path(r['image']).name)
            execute(exe,'formula-plusm','int8',batch,predictions)
        else:
            shutil.copyfile(previous/(stem+'-plusm.json'),predictions)
        reviewed=output/(stem+'-review')
        execute(exe,'formula-check',route,predictions,reviewed)
        checks=read(reviewed/'formula-checks.json')['checks']
        reference={}
        for page,label in zip(layout['pages'],meta[filename]['pages'],strict=True):
            want=[{**r,'type':'formula'} for r in label['regions'] if r['kind']=='formula']
            got=[r for r in page['regions'] if r['type']=='formula']
            for i,j in tight_matching(want,got,'formula',.5).items():reference[got[j]['id']]=want[i]['latex']
        if reference.keys()!=checks.keys():raise ValueError('Expected complete pairing on DEV R5')
        errors=set()
        correct=set()
        for k,w in checks.items():
            raw=w['raw_plusm'] or ''
            want=reference[k]
            w['expected_dev']=want
            if normalized_math(want)==normalized_math(raw):
                correct.add(k)
            else:
                # Explicitly scoped to R5: prefix guarded by identical fraction argument structure.
                frac=re.search(r'\\frac\s*\{\s*~?(\d+)\s*~?\}\s*\{\s*~?(\d+)\s*~?\}',raw)
                prefix=frac and re.sub(r'\\(?:mathrm|mathbf|mathtt|quad)|[{}~\s]','',raw[:frac.start()])
                if frac and prefix in ('1','g') and want==r'\frac{'+frac[1]+'}{'+frac[2]+'}':
                    errors.add(k)
                    w['meaning_dev']='confirmed_prefix_insertion'
        results[filename]={'errors':len(errors),'correct':len(correct),
            'unclassified':len(checks)-len(errors)-len(correct),
            'warnings_errors':sum(checks[k]['warning'] for k in errors),
            'warnings_correct':sum(checks[k]['warning'] for k in correct),
            'unchecked':sum(w['status']=='unchecked' for w in checks.values()),
            'checks':checks,'layout_regions':[{k:p[k] for k in ('page','source','regions')} for p in layout['pages']]}
        print(filename,{k:v for k,v in results[filename].items() if k not in ('checks','layout_regions')},flush=True)
    put(output/'results.json',results)

if __name__=='__main__':
    p=argparse.ArgumentParser()
    for name in ('exe','source','output'):p.add_argument(name,type=Path)
    p.add_argument('--previous-plusm',type=Path)
    a=p.parse_args();measure(a.exe.resolve(),a.source.resolve(),a.output.resolve(),a.previous_plusm)
