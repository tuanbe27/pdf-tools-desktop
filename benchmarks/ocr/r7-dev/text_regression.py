"""Compare byte-level text outputs on the same synthetic historical PDF inputs."""
import argparse
import json
from pathlib import Path
import subprocess
import sys

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from run_holdout_r5 import read,sha,write

def compare(old,new,inputs,out):
    out.mkdir()
    evidence={}
    for source in inputs:
        q=sha(source)
        key=source.stem+'-'+q[:8]
        evidence[key]={'pdf_sha256':q,'modes':{}}
        for mode,flags in [('extract',[]),('route',['--route'])]:
            roots=[out/(key+'-'+mode+'-'+variant) for variant in ('before','after')]
            outputs=[]
            for exe,dest in zip((old,new),roots,strict=True):
                p=subprocess.run([exe,'extract',source,dest,*flags],capture_output=True,check=True,timeout=180)
                files=[f for f in sorted(dest.iterdir()) if f.is_file() and f.suffix in ('.json','.txt','.md')
                       and 'timing' not in f.name]
                records={}
                for f in files:
                    if f.name=='layout.json':
                        # Timings are naturally different. Compare all other fields.
                        doc=read(f)
                        for page in doc['pages']:
                            page.pop('extract_ms',None)
                        import hashlib
                        records[f.name]=hashlib.sha256(json.dumps(doc,ensure_ascii=False,sort_keys=True).encode()).hexdigest()
                    else:records[f.name]=sha(f)
                outputs.append(records)
            if not outputs[0] or outputs[0]!=outputs[1]:raise ValueError((key,mode,outputs))
            evidence[key]['modes'][mode]=outputs[0]
        print(key,'text and layout unchanged',flush=True)
    write(out/'text-regression.json',evidence)

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('old_runtime',type=Path)
    parser.add_argument('new_runtime',type=Path)
    parser.add_argument('out',type=Path)
    parser.add_argument('inputs',nargs='+',type=Path)
    a=parser.parse_args()
    compare((a.old_runtime/'formula-review.exe').resolve(),(a.new_runtime/'formula-review.exe').resolve(),
            [p.resolve() for p in a.inputs],a.out.resolve())
