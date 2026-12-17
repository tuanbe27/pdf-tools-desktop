"""R7 step 7: re-run routing on R6 DEV and infer only byte-new crops offline."""
import argparse
from collections import Counter
from pathlib import Path
import shutil
import sys

OCR = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(OCR))
from run_holdout_r6 import frozen_labels, score_doc
from run_holdout_r5 import available, invoke, read, sha, write
from score_r4 import count

def run(runtime, pdfs, out):
    files=frozen_labels(pdfs)
    before=read(OCR/'evidence/r6-holdout/raw.json')
    if available()<2<<30: raise OSError('Requires 2 GiB of available RAM')
    out.mkdir()
    result={}
    for name,meta in files.items():
        d=out/Path(name).stem
        d.mkdir()
        exe=runtime/'formula-review.exe'
        route=d/'route'
        timing={}
        def task(key,cmd,seconds):
            status=invoke([exe,*cmd],d/(key+'.log'),seconds)
            timing[key]=status
            if status['exit_code']!=0: raise RuntimeError((name,key,status))
        task('route',['extract',pdfs/name,route,'--route','--formula-check'],180)
        layout=read(route/'layout.json')
        if layout['source_sha256']!=meta['sha256']: raise ValueError(name)
        timing['route'].update(read(route/'route-timing.json'))
        old=before[name]['model']
        cached={}
        for key,h in old['crop_sha256'].items():
            if h in cached and cached[h]!=old['predictions'][key]: raise ValueError('Inconsistent raw predictions')
            cached[h]=old['predictions'][key]
        batch=d/'new-crops'
        batch.mkdir()
        raw={'budget_ok':True,'predictions':{},'crop_sha256':{},'reuse':0,'fresh':0}
        for page in layout['pages']:
            page.pop('lines',None)
            for r in page['regions']:
                if r['type']!='formula':continue
                png=route/r['image']
                h=sha(png)
                if h!=r['crop_sha256'] or png.stem in raw['crop_sha256']:raise ValueError('Wrong crop receipt')
                raw['crop_sha256'][png.stem]=h
                if h in cached:
                    raw['predictions'][png.stem]=cached[h]
                    raw['reuse']+=1
                else:shutil.copyfile(png,batch/png.name)
        if any(batch.iterdir()):
            data=d/'new-plusm.json'
            task('formula',['formula-plusm','int8',batch,data],660)
            fresh=read(data)
            if not fresh['budget_ok']:raise ValueError('Model budget failed')
            for key,h in fresh['crop_sha256'].items():
                if raw['crop_sha256'].get(key)!=h or key in raw['predictions']:raise ValueError(key)
            raw['predictions'].update(fresh['predictions'])
            raw['fresh']=len(fresh['predictions'])
            for key in ('verify_ms','init_ms','peak_working_set_bytes','samples'):
                raw[key]=fresh.get(key)
        else:timing['formula']={'skipped':'All crops unchanged'}
        if set(raw['predictions'])!=set(raw['crop_sha256']):raise ValueError('Incomplete inference')
        write(d/'plusm.json',raw)
        check=d/'check'
        task('check',['formula-check',route,d/'plusm.json',check],120)
        result[name]={'layout':layout,'model':raw,'checks':read(check/'formula-checks.json')['checks'],'timing':timing}
        print(name,'cached/fresh',raw['reuse'],raw['fresh'],flush=True)
        write(d/'measurement.json',result[name])
    write(out/'raw.json',result)

def review_report(meta,obs,manual):
    initial=score_doc(meta,obs,{})
    applicable={c['id']:manual[c['id']] for c in initial['cases'] if c['id'] in manual
        and c['judgement']=='unreviewed' and (c['expected'],c['actual'])==
        (manual[c['id']]['expected'],manual[c['id']]['actual'])}
    report=score_doc(meta,obs,applicable)
    states=Counter()
    wrong=Counter()
    unknown=Counter()
    false_diff=0
    good=0
    for c in report['cases']:
        d=obs['checks'].get(c['raw_region_id'],{})
        state=d.get('review_state','missing_region')
        c['review_state']=state
        c['review_reason']=d.get('reason')
        states[state]+=1
        if c['judgement']=='changed':wrong[state]+=1
        if c['judgement']=='unreviewed':unknown[state]+=1
        if c['judgement'] in ('exact','equivalent'):
            good+=1
            false_diff+=state=='different'
    for x in report['unmatched_candidates']:
        x['review_state']=x['prediction']['review_state']
    n=len(report['cases'])
    report.update(states=dict(states),wrong_by_state=dict(wrong),unreviewed_by_state=dict(unknown),
        review_burden=count(n-states['confirmed'],n),
        confirmed_wrong=count(wrong['confirmed'],states['confirmed']),false_different=count(false_diff,good))
    return report

def score(candidate,output,manual_file=None):
    meta=frozen_labels()
    prior=read(OCR/'evidence/r6-holdout/meaning-review.json')
    additional=read(manual_file) if manual_file else {}
    observations=read(candidate)
    if meta.keys()!=observations.keys():raise ValueError('Missing DEV document')
    result={}
    for n,m in meta.items():
        report=review_report(m,observations[n],{**prior.get(n,{}),**additional.get(n,{})})
        result[n]=report
        print(n,report['states'],report['wrong_by_state'],report['unreviewed_by_state'],
              report['text_exact'],report['text_cer'],flush=True)
    write(output,result)

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('mode',choices=['run','score'])
    p.add_argument('paths',nargs='+',type=Path)
    a=p.parse_args()
    (run if a.mode=='run' else score)(*(q.resolve() for q in a.paths))
