"""Re-score DEV review gates using immutable R6 labels and saved model outputs."""
import argparse
from collections import Counter
import json
from pathlib import Path
import sys

OCR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(OCR))
from score_r4 import count

EVIDENCE = OCR / 'evidence' / 'r6-holdout'


def read(path):
    return json.loads(path.read_bytes())


def write_new(path, payload):
    with path.open('x', encoding='utf8', newline='\n') as f:
        json.dump(payload, f, ensure_ascii=False, indent=2)
        f.write('\n')


def collect(stage_folders, output):
    originals = read(EVIDENCE / 'raw.json')
    evidence = {}
    for stage, folder in zip(('after_step4', 'after_step5'), stage_folders, strict=True):
        snapshot = {}
        for name, raw in originals.items():
            run = folder / Path(name).stem
            layout = read(run / 'route' / 'layout.json')
            checks_doc = read(run / 'check' / 'formula-checks.json')
            if layout['source_sha256'] != raw['layout']['source_sha256'] or checks_doc['source_sha256'] != layout['source_sha256']:
                raise ValueError(f'{name}: wrong PDF')
            old, new = [{r['id']:r for p in doc['pages'] for r in p['regions'] if r['type']=='formula'}
                        for doc in (raw['layout'], layout)]
            if set(old) != set(new) or set(new) != set(checks_doc['checks']):
                raise ValueError(f'{name}: different region inventory')
            for key, r in new.items():
                if any(r[k] != old[key][k] for k in ('bbox_pt','crop_sha256','image')):
                    raise ValueError(f'{name}: boxes/crops differ')
                if checks_doc['checks'][key]['raw_plusm'] != raw['checks'][key]['raw_plusm']:
                    raise ValueError(f'{name}: raw inference differs')
            snapshot[name] = {'source_sha256':layout['source_sha256'],
                'checks':{k:{n:q.get(n) for n in ('status','review_state','raw_plusm','reconstructed','reason')}
                          for k,q in checks_doc['checks'].items()}}
        evidence[stage] = snapshot
    write_new(output,evidence)


def measure(input_path, output):
    saved = read(EVIDENCE / 'score.json')
    original = read(EVIDENCE / 'raw.json')
    phases = read(input_path)
    assert set(phases) in ({'after_step4', 'after_step5'}, {'after_step5', 'after_step6'})
    result = {}
    for name, base in saved.items():
        models = original[name]['checks']
        original_proxy = sum(r['warning'] or not r['raw_region_id'] for r in base['cases'])
        state3 = {k:{**q,'review_state':
                    'confirmed' if q['status']=='structures_match' else
                    'different' if q['status'] in ('mismatch','structure_mismatch') else 'image_required'}
                  for k,q in models.items()}
        configs = {'step3_virtual':state3}
        for step,snapshot in phases.items():
            q=snapshot[name]
            assert q['source_sha256']==original[name]['layout']['source_sha256']
            configs[step]=q['checks']
        steps={}
        for step, checks in configs.items():
            assert set(checks)==set(models)
            assert all(checks[k]['raw_plusm']==models[k]['raw_plusm'] for k in models)
            all_states=Counter(); errors=Counter(); true_count=0; false_different=0
            proved_case={}
            for c in base['cases']:
                d=checks.get(c['raw_region_id'],{})
                state=d.get('review_state','missing_region')
                if state not in ('confirmed','different','image_required','missing_region'):
                    raise ValueError(state)
                all_states[state]+=1
                proved_case[c['id']]={'region':c['raw_region_id'],'state':state,'meaning':c['judgement'],
                    'plusm':d.get('raw_plusm'),'rebuilt':d.get('reconstructed')}
                if c['judgement']=='changed':
                    errors[state]+=1
                if c['judgement'] in ('exact','equivalent'):
                    true_count+=1
                    false_different+=state=='different'
            n=len(base['cases']); confirmed=all_states['confirmed']
            unmatched={r['id']:{'state':checks[r['id']]['review_state'],'iou':r['nearest_formula_iou'],
                'nearest_formula_id':r['nearest_formula_id'],'plusm':checks[r['id']]['raw_plusm']}
                       for r in base['unmatched_candidates']}
            steps[step]={'states':dict(all_states),'meaning_errors':dict(errors),
                'wrong_among_confirmed':count(errors['confirmed'],confirmed),
                'mandatory_or_missing':count(n-confirmed,n),
                'false_different':count(false_different,true_count),'cases':proved_case,
                'unmatched_predictions':unmatched}
        result[name]={'r6_warning_or_missing_proxy':count(original_proxy,len(base['cases'])),
                      'r6_text_exact_unchanged':base['text_exact'],'steps':steps}
        print(name,[(k,x['mandatory_or_missing'],x['wrong_among_confirmed'],x['false_different'])
                    for k,x in steps.items()],flush=True)
    write_new(output,result)


if __name__ == '__main__':
    cli=argparse.ArgumentParser()
    cli.add_argument('mode',choices=('collect','score'))
    cli.add_argument('paths',nargs='+',type=Path)
    args=cli.parse_args()
    if args.mode=='collect' and len(args.paths)==3:
        collect(args.paths[:2],args.paths[2])
    elif args.mode=='score' and len(args.paths)==2:
        measure(*args.paths)
    else:
        cli.error('collect STAGE4 STAGE5 NEW_REPLAY | score REPLAY NEW_SCORE')
