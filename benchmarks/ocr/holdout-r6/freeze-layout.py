"""Freeze author labels using PDF pixels only; never invoke OCR or extract text."""
import argparse
import copy
import hashlib
import json
from pathlib import Path
import pymupdf
import numpy as np

def sha(p):
    with p.open('rb') as f: return hashlib.file_digest(f,'sha256').hexdigest()

def pixel_bounds(img, box):
    l,t,r,b=[round(v*2) for v in box]
    y,x=np.where(img[t:b,l:r])
    if not len(x): raise ValueError(f'No ink in author window {box}')
    if min(x)==0 or min(y)==0 or max(x)==r-l-1 or max(y)==b-t-1:
        raise ValueError(f'Ink crosses author window {box}')
    return [(min(x)+l)/2,(min(y)+t)/2,(max(x)+l+1)/2,(max(y)+t+1)/2]

def freeze(source,out):
    docs=json.loads((source/'expected-author.json').read_bytes())
    records={}
    for name, author in docs.items():
        for mode in ('export','print'):
            filename=f'{name}-{mode}.pdf'
            item=source/filename
            pages=copy.deepcopy(author)
            with pymupdf.open(item) as pdf:
                if len(pages)!=4 or len(pdf)!=4: raise ValueError(f'PDF page count: {filename}')
                for page, expected in zip(pdf,pages):
                    if (page.rect.width,page.rect.height)!=(612,792): raise ValueError('Expected US Letter')
                    pix=page.get_pixmap(matrix=pymupdf.Matrix(2,2),colorspace=pymupdf.csGRAY)
                    mask=np.frombuffer(pix.samples,np.uint8).reshape(pix.height,pix.width)<110
                    for label in expected['regions']:
                        try: label['bbox_pt']=pixel_bounds(mask,label['window'])
                        except ValueError as e: raise ValueError(f'{filename} {label["id"]}: {e}') from e
                    expected['pdf_font_resources']=sorted({f[3] for f in page.get_fonts(full=True)})
                producer=pdf.metadata.get('producer','')
            if mode=='print' and 'Microsoft' not in producer: raise ValueError(f'Unexpected producer: {producer}')
            if sum(q['kind']=='formula' for p in pages for q in p['regions'])!=24: raise ValueError('Expected 24 formulas')
            records[filename]=dict(document=name,export_mode=mode,pages=pages,producer=producer,
                sha256=sha(item),bytes=item.stat().st_size,source_docx_sha256=sha(source/(name+'.docx')),
                local_only=True)
    if len(records)!=6: raise ValueError('Expected three paired documents')
    payload=dict(schema='gonpdf-r6-frozen-v1',win_word=(source/'versions.txt').read_text('utf-8-sig').strip(),
        coordinates='top-left PDF points from author windows and raster only; 144 dpi',engine_runs=0,files=records)
    with out.open('x',encoding='utf8',newline='\n') as f:
        json.dump(payload,f,ensure_ascii=False,indent=2)
        f.write('\n')
    print('label SHA-256',sha(out))

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('source',type=Path);p.add_argument('output',type=Path)
    a=p.parse_args();freeze(a.source,a.output)
