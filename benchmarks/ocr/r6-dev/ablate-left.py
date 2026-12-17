import argparse, hashlib, json, math, shutil, subprocess
from pathlib import Path
from PIL import Image

def read(p): return json.loads(p.read_bytes())
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()

ap=argparse.ArgumentParser()
for name in ('old_evidence','runtime','out'): ap.add_argument(name,type=Path)
a=ap.parse_args()
old,rt,out=(p.resolve() for p in (a.old_evidence,a.runtime,a.out))
layouts=read(old/'raw-regions.json')
checks=read(old/'crop-hashes.json')
prior=read(old/'plusm-int8.json')['predictions']
assert set(layouts)=={'free-export.pdf','free-print.pdf','windows-export.pdf','windows-print.pdf'}
out.mkdir()
dest=out/'crops';dest.mkdir()
rows=[]
for name,doc in layouts.items():
 for page in doc['pages']:
  for q in page['regions']:
   if q['type']!='formula': continue
   k=name[:-4]+'-'+q['id']
   src=old/'formula-crops'/(k+'.png')
   assert sha(src)==checks[k+'.png']
   im=Image.open(src).convert('RGB')
   x0,_,x1,_=q['crop_bbox_pt']; left=q['bbox_pt'][0]
   assert abs(im.width/(x1-x0)-2)<.001
   candidates=[t for t in page['regions'] if t['type']=='text' and t['bbox_pt'][2]<left and t['bbox_pt'][3]>q['bbox_pt'][1] and t['bbox_pt'][1]<q['bbox_pt'][3]]
   last=max(candidates,key=lambda t:t['bbox_pt'][2],default=None)
   last_right=last['bbox_pt'][2] if last else x0
   mid=math.ceil((last_right-x0)*2)
   specs={'original':0, 'left4':math.floor((left-4-x0)*2),
          'left2':math.floor((left-2-x0)*2),'left0':math.floor((left-x0)*2),
          'mask-prose':mid}
   for mode,i in specs.items():
    i=max(0,min(im.width-1,i))
    target=dest/(mode+'-'+k+'.png')
    if mode=='original': shutil.copyfile(src,target)
    elif mode=='mask-prose':
     img=im.copy()
     if i: img.paste('white',(0,0,i,im.height))
     img.save(target)
    else: im.crop((i,0,im.width,im.height)).save(target)
    ink=sum(1 for y in range(im.height) for x in range(i) if min(im.getpixel((x,y)))<160)
    rows.append({'mode':mode,'document':name,'id':k,'left_pixels_removed':i,'dark_pixels':ink,
      'prior':prior[k],'preceding_text':last.get('text') if last else None,'preceding_right':last_right if last else None,
      'formula_left':left,'sha256':sha(target)})
(out/'crops.json').write_text(json.dumps(rows,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
with (out/'formula.log').open('xb') as w:
 subprocess.run([str(rt/'formula-review.exe'),'formula-plusm','int8',str(dest),str(out/'plusm.json')],stdout=w,stderr=subprocess.STDOUT,check=True)
