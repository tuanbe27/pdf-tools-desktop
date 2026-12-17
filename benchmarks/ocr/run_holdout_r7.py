"""R7 one-shot run, and later re-score the immutable raw evidence offline."""
import argparse
from pathlib import Path
import shutil
import subprocess

from run_holdout_r5 import assets, available, invoke, sha, read, write
from score import normalized_math

HERE=Path(__file__).resolve().parent
LABEL=HERE/'holdout-r7/expected.json'
LABEL_SHA='b3d0f13627ce16c5811c72851d457dd3f128c9db7242adae3d99d6698243f493'
LOCK=HERE/'r7-final-config.json'
REQUIRED_RAM=2<<30

def git(*args):
    return subprocess.check_output(['git',*args],cwd=HERE.parents[1])

def frozen_labels(source=None):
    if sha(LABEL)!=LABEL_SHA:raise ValueError('Frozen R7 manifest mismatch')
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

def accepted_dev():
    score=HERE/'evidence/r7-dev-review/step7-score.json'
    reports=read(score)
    saves={k:v for k,v in reports.items() if k.endswith('-export.pdf')}
    if len(saves)!=3 or len(reports)!=6:raise ValueError('Six measured DEV PDFs required')
    for n,v in reports.items():
        if (v['confirmed_wrong']['correct'] or v['unreviewed_by_state'].get('confirmed',0)
            or v['text_exact']['correct']!=v['text_exact']['total']
            or (n in saves and v['review_burden']['correct']*5>=v['review_burden']['total']*3)):
            raise ValueError('DEV gate failed: '+n)
    return sha(score)

def freeze(runtime,source):
    dev_score_hash=accepted_dev()
    frozen_labels(source)
    write(LOCK,{'manifest_sha256':LABEL_SHA,'runtime':fingerprint(runtime),'step7_dev_score_sha256':dev_score_hash,
        'settings':{'route':['extract','--route','--formula-check'],'dpi':144,'formula_model_variant':'int8',
         'doc_batches':6,'min_ram_bytes':REQUIRED_RAM,'max_peak_child_bytes':1717986918,'max_warm_ms':3000,
         'base_padding_pt':8,'prose_adjacent_padding_pt':2,'prose_clearance_pt':.5,
         'match_iou':.5,'review_states':['confirmed','image_required','different'],
         'structure_rule':'R7 narrow numeric fraction wrapper at terminal position only',
         'immutable_review':'incomplete/advisory/fragment cannot confirm; comparison never alters raw',
         'sources':'raw +M retained if present; rebuilt alternate; no automatic content correction',
         'layout_and_formula_code_commit':git('rev-parse','HEAD').decode().strip()}})

def run(runtime,source,evidence):
    files=frozen_labels(source)
    lock=read(LOCK)
    if (git('show','HEAD:benchmarks/ocr/r7-final-config.json')!=LOCK.read_bytes()
        or git('rev-parse','HEAD^').decode().strip()!=lock['settings']['layout_and_formula_code_commit']
        or git('status','--porcelain','--untracked-files=no').strip()):
        raise ValueError('Freeze commit and clean tracked contents required before inference')
    if (fingerprint(runtime)!=lock['runtime'] or lock['manifest_sha256']!=LABEL_SHA
         or lock['step7_dev_score_sha256']!=accepted_dev()):
        raise ValueError('Runtime or labels differ from freeze')
    if available()<REQUIRED_RAM:raise OSError('RAM below 2 GiB: no inference started')
    if evidence.exists():raise FileExistsError(evidence)
    stamp={'head':git('rev-parse','HEAD').decode().strip(),'lock_sha256':sha(LOCK),
           'manifest_sha256':LABEL_SHA,'available_bytes':available()}
    # Fixed local marker independent of the chosen output directory: one attempt.
    write(HERE.parents[1]/'target/r7-holdout-once-marker.json',stamp)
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

def score_r7(path, output, meaning=None):
    import sys
    sys.path.insert(0,str(HERE/'r7-dev'))
    from run_step7 import review_report
    evidence=read(path)
    files=frozen_labels()
    if files.keys()!=evidence.keys():raise ValueError('Frozen PDF set differs')
    audits=read(meaning) if meaning else {}
    if audits.keys()-files.keys():raise ValueError('Unexpected review document')
    result={}
    for n,m in files.items():
        obs=evidence[n]
        if 'failure' in obs:
            result[n]=obs
            continue
        manual=audits.get(n,{})
        report=review_report(m,obs,manual)
        cases={q['id']:q for q in report['cases']}
        for key,j in manual.items():
            c=cases[key]
            if (c['expected'],c['actual'],c['judgement'])!=(j['expected'],j['actual'],j['verdict']):
                raise ValueError('Stale meaning review '+key)
        pairs={}
        for page in m['pages']:
            for r in page['regions']:
                if r['kind']!='formula' or not r.get('control'):continue
                name=r['control'].rsplit('-',1)[0]
                c=cases[r['id']]
                pairs.setdefault(name,[]).append({k:c[k] for k in ('id','expected','actual','judgement','review_state')})
        for name,pair in pairs.items():
            if len(pair)!=2 or normalized_math(pair[0]['expected'])==normalized_math(pair[1]['expected']):
                raise ValueError('Bad structural control '+name)
        report['control_pairs']=pairs
        result[n]=report
        print(n,report['states'],report['wrong_by_state'],report['unreviewed_by_state'],report['text_exact'],flush=True)
    write(output,result)

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('mode',choices=['freeze','run','score'])
    p.add_argument('paths',nargs='+',type=Path)
    a=p.parse_args()
    args=[i.resolve() for i in a.paths]
    if len(args) not in {'freeze':(2,),'run':(3,),'score':(2,3)}[a.mode]:
        p.error('freeze RUNTIME INPUTS | run RUNTIME INPUTS NEW_EVIDENCE | score RAW NEW_SCORE [MEANING]')
    {'freeze':freeze,'run':run,'score':score_r7}[a.mode](*args)
