"""R6 one-shot run, and later re-score the immutable raw evidence offline."""
import argparse
from collections import Counter
from pathlib import Path
import shutil
import statistics
import subprocess

from run_holdout_r5 import assets, available, invoke, sha, read, write
from score import math_tokens, normalized_math
from score_r4 import count, evaluate, tight_matching, iou

HERE=Path(__file__).resolve().parent
LABEL=HERE/'holdout-r6/expected.json'
LABEL_SHA='25d0e0a333a628343660b3481c70fae8e49e2304294513f49bd9d719c0d8bcb2'
LOCK=HERE/'r6-final-config.json'
REQUIRED_RAM=2<<30

def git(*args):
    return subprocess.check_output(['git',*args],cwd=HERE.parents[1])

def frozen_labels(source=None):
    if sha(LABEL)!=LABEL_SHA:raise ValueError('Frozen R6 manifest mismatch')
    files=read(LABEL)['files']
    if source:
        for name,meta in files.items():
            if sha(source/name)!=meta['sha256']:raise ValueError('Frozen input mismatch: '+name)
    return files

def fingerprint(runtime):
    hashes=assets(runtime)
    for name in ('LICENSE','ThirdPartyNotices.txt'):
        p=runtime/'formula-plusm-pack'/name
        hashes['formula-plusm-pack/'+name]=sha(p)
    return hashes

def freeze(runtime,source):
    frozen_labels(source)
    write(LOCK,{'manifest_sha256':LABEL_SHA,'runtime':fingerprint(runtime),
        'settings':{'route':['extract','--route','--formula-check'],'dpi':144,'formula_model_variant':'int8',
         'doc_batches':6,'min_ram_bytes':REQUIRED_RAM,'max_peak_child_bytes':1717986918,'max_warm_ms':3000,
         'base_padding_pt':8,'prose_adjacent_padding_pt':2,'prose_clearance_pt':.5,
         'match_iou':.5,'warning':'literal character multiset or reconstructed structure conflict',
         'sources':'raw +M retained if present; rebuilt alternate; no automatic content correction',
         'layout_and_formula_code_commit':git('rev-parse','HEAD').decode().strip()}})

def run(runtime,source,evidence):
    files=frozen_labels(source)
    lock=read(LOCK)
    if (git('show','HEAD:benchmarks/ocr/r6-final-config.json')!=LOCK.read_bytes()
        or git('rev-parse','HEAD^').decode().strip()!=lock['settings']['layout_and_formula_code_commit']
        or git('status','--porcelain','--untracked-files=no').strip()):
        raise ValueError('Freeze commit and clean tracked contents required before inference')
    if fingerprint(runtime)!=lock['runtime'] or lock['manifest_sha256']!=LABEL_SHA:
        raise ValueError('Runtime or labels differ from freeze')
    if available()<REQUIRED_RAM:raise OSError('RAM below 2 GiB: no inference started')
    if evidence.exists():raise FileExistsError(evidence)
    stamp={'head':git('rev-parse','HEAD').decode().strip(),'lock_sha256':sha(LOCK),
           'manifest_sha256':LABEL_SHA,'available_bytes':available()}
    # Fixed local marker independent of the chosen output directory: one attempt.
    write(HERE.parents[1]/'target/r6-holdout-once-marker.json',stamp)
    evidence.mkdir()
    write(evidence/'started.json',stamp)
    exe=runtime/'formula-review.exe'
    result={}
    for name,meta in files.items():
        stem=Path(name).stem
        doc=evidence/stem;doc.mkdir()
        route=doc/'route'
        timing={}
        plus=doc/'plusm.json'
        try:
            timing['route']=invoke([exe,'extract',source/name,route,'--route','--formula-check'],doc/'route.log',180)
            if timing['route']['exit_code']!=0:raise RuntimeError('Route did not complete')
            layout=read(route/'layout.json')
            if layout['source_sha256']!=meta['sha256']:raise ValueError('Route source SHA mismatch')
            timing['route'].update(read(route/'route-timing.json'))
            batch=doc/'formula-crops';batch.mkdir()
            for p in layout['pages']:
                p.pop('lines',None)
                for r in p['regions']:
                    if r['type']=='formula':
                        png=route/r['image']; dst=batch/png.name
                        if sha(png)!=r['crop_sha256'] or dst.exists():raise ValueError('Crop receipt mismatch')
                        shutil.copyfile(png,dst)
            if any(batch.iterdir()):
                timing['formula']=invoke([exe,'formula-plusm','int8',batch,plus],doc/'formula.log',660)
                if timing['formula']['exit_code']!=0:raise RuntimeError('+M did not complete')
            else:
                timing['formula']={'skipped':'No detector candidates'}
                write(plus,{'budget_ok':True,'predictions':{},'crop_sha256':{}})
            check=doc/'check'
            timing['check']=invoke([exe,'formula-check',route,plus,check],doc/'check.log',120)
            if timing['check']['exit_code']!=0:raise RuntimeError('Formula cross-check did not complete')
            result[name]={'layout':layout,'model':read(plus),'checks':read(check/'formula-checks.json')['checks'],'timing':timing}
            print(name,len(result[name]['checks']),flush=True)
        except (ValueError,KeyError,RuntimeError,OSError) as ex:
            result[name]={'failure':str(ex),'timing':timing}
            if plus.is_file():
                try:result[name]['partial_model']=read(plus)
                except (ValueError,OSError):result[name]['partial_model_unreadable']=True
            print(name,'FAILED',ex,flush=True)
        # Persist each group independently before continuing. Never retry one group.
        write(doc/'measurement.json',result[name])
    write(evidence/'raw.json',result)

def ref_page(p):
    return dict(page=p['page'],width_pt=612,height_pt=792,source=p['expected_text_source'],
                regions=[{**r,'type':r['kind']} for r in p['regions']])
def summary_counter(cases):
    n=len(cases)
    same=[x for x in cases if x['judgement'] in ('exact','equivalent')]
    changes=[x for x in cases if x['judgement']=='changed']
    warnings=sum(x['warning'] for x in changes)
    return {'token':count(sum(x['token'] for x in cases),n),'safe_normalized':count(sum(x['normalized'] for x in cases),n),
        'rebuilt_safe_normalized':count(sum(x['built_normalized'] for x in cases),n),
        'plusm_token':count(sum(x['plusm_token'] for x in cases),n),
        'plusm_safe_normalized':count(sum(x['plusm_normalized'] for x in cases),n),
        'meaning_changes_warning':warnings,'meaning_changes_no_warning':len(changes)-warnings,
        'meaning_warning_rate':count(warnings,len(changes)),
        'false_warning_rate':count(sum(x['warning'] for x in same),len(same)),
        'missing_or_not_run':sum(x['judgement']=='missing' for x in cases),
        'unreviewed':sum(x['judgement']=='unreviewed' for x in cases),
        'unchecked':sum(x['status']=='unchecked' for x in cases),
        'sources':dict(Counter(x['result_source'] for x in cases))}

def score_doc(meta,obs,manual):
    if obs.get('failure'):
        return {'failure':obs['failure'],'timing':obs['timing'],'partial_model':obs.get('partial_model')}
    actual=obs['layout']; model=obs['model']; checks=obs['checks']
    if actual.get('source_sha256')!=meta['sha256']:raise ValueError('Source SHA mismatch')
    actual={**actual,'pages':[{**p,'regions':[r for r in p['regions'] if r['type']!='symbol' and
              (r['type']!='text' or isinstance(r.get('text'),str))]} for p in actual['pages']]}
    ref={'group':meta['document']+'/'+meta['export_mode'],'pages':[ref_page(p) for p in meta['pages']]}
    report=evaluate(ref,actual)
    byfont={}
    for font in sorted({p['body_font'] for p in meta['pages']}):
        ids={p['page'] for p in meta['pages'] if p['body_font']==font}
        s=evaluate({**ref,'pages':[p for p in ref['pages'] if p['page'] in ids]},
                   {**actual,'pages':[p for p in actual['pages'] if p['page'] in ids]})
        byfont[font]={k:s[k] for k in ('text_exact','text_cer','page_source')}
    cases=[]
    unmatched=[]
    used_manual=set()
    for label,pred in zip(ref['pages'],actual['pages'],strict=True):
        expected=label['regions']; got=pred['regions']
        aligned=tight_matching(expected,got,'formula',.5)
        for j,r in enumerate(got):
            if j in aligned.values() or r['type']!='formula':continue
            candidates=[(iou(r['bbox_pt'],t['bbox_pt']),t['id']) for t in expected if t['type']=='formula']
            near=max(candidates,default=(0.,None))
            unmatched.append({'id':r['id'],'page':label['page'],'bbox_pt':r['bbox_pt'],
                'nearest_formula_iou':near[0],'nearest_formula_id':near[1] if near[0] else None,
                'prediction':checks[r['id']]})
        for i,truth in enumerate(expected):
            if truth['type']!='formula':continue
            reg=got[aligned[i]] if i in aligned else None
            v=checks[reg['id']] if reg else {}
            raw=v.get('raw_plusm'); rebuilt=v.get('reconstructed')
            if raw is not None:
                key=Path(reg['image']).stem
                if model['predictions'].get(key)!=raw or model['crop_sha256'].get(key)!=reg['crop_sha256']:
                    raise ValueError(f'Raw evidence mismatch: {key}')
            chosen=(raw if raw and raw.strip() else rebuilt)
            want=truth['latex']
            id_=truth['id']
            warn=v.get('warning',False)
            exact=bool(chosen) and math_tokens(want)==math_tokens(chosen)
            normalized=bool(chosen) and normalized_math(want)==normalized_math(chosen)
            built_exact=bool(rebuilt) and normalized_math(want)==normalized_math(rebuilt)
            verdict='exact' if normalized else 'missing' if not chosen else 'unreviewed'
            if id_ in manual:
                h=manual[id_]
                if verdict!='unreviewed' or (h['expected'],h['actual'])!=(want,chosen) or h['verdict'] not in ('changed','equivalent') or not h['reason'].strip():
                    raise ValueError(f'Stale or malformed manual review: {id_}')
                verdict=h['verdict'];used_manual.add(id_)
            cases.append(dict(id=id_,expected=want,actual=chosen,raw_plusm=raw,rebuilt=rebuilt,
                placement=truth['placement'],raw_region_id=reg and reg['id'],token=exact,normalized=normalized,
                built_normalized=built_exact,plusm_token=bool(raw) and math_tokens(want)==math_tokens(raw),
                plusm_normalized=bool(raw) and normalized_math(want)==normalized_math(raw),
                warning=warn,status=v.get('status'),
                judgement=verdict,result_source=v.get('result_source','none')))
    if used_manual!=set(manual):raise ValueError('Manual review ids not applicable')
    result={k:report[k] for k in ('text_exact','text_cer','page_source','formula_detection','text_error_groups')}
    sampling=sorted(r['total_ms'] for r in model.get('samples',[]))
    rv=obs['timing']['route']
    result.update(formula=summary_counter(cases),by_placement={place:summary_counter([c for c in cases if c['placement']==place])
        for place in ('inline','display')},by_font=byfont,cases=cases,unmatched_candidates=unmatched,
        timing={'route':rv,'formula':obs['timing']['formula'],'check':obs['timing']['check'],
            'model_verify_ms':model.get('verify_ms'),'model_init_ms':model.get('init_ms'),
            'max_child_ws_bytes':model.get('peak_working_set_bytes'),'warm_n':len(sampling),
            'warm_median_ms':statistics.median(sampling) if sampling else None,
            'warm_p95_ms':sampling[(95*len(sampling)+99)//100-1] if sampling else None,
            'warm_max_ms':sampling[-1] if sampling else None})
    return result

def score(evidence,dest):
    manifest=frozen_labels()
    raw=read(evidence/'raw.json')
    p=evidence/'meaning-review.json'; meaning=read(p) if p.is_file() else {}
    if set(raw)!=set(manifest) or set(meaning)-set(manifest):raise ValueError('Frozen PDF set differs')
    write(dest,{n:score_doc(m,raw[n],meaning.get(n,{})) for n,m in manifest.items()})

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('mode',choices=['freeze','run','score']);p.add_argument('paths',nargs='+',type=Path)
    a=p.parse_args();paths=[i.resolve() for i in a.paths]
    try:
        action={'freeze':(freeze,2),'run':(run,3),'score':(score,2)}[a.mode]
        if len(paths)!=action[1]:p.error('freeze RUNTIME INPUTS | run RUNTIME INPUTS NEW_EVIDENCE | score EVIDENCE NEW_SCORE')
        action[0](*paths)
    except (ValueError,OSError) as e:p.exit(1,str(e)+'\n')
