"""Convert original 36 dev formula PNGs into vendor inputs for offline Rust probe."""
import argparse
from pathlib import Path
p=argparse.ArgumentParser(description=__doc__)
p.add_argument('out',type=Path); p.add_argument('crops',type=Path)
p.add_argument('--count', required=True, type=int)
opts=p.parse_args()
files=sorted(opts.crops.glob('*-formula-*.png'))
if not 1 <= opts.count <= 128 or len(files) != opts.count or len(set(f.stem for f in files)) != opts.count:
    raise ValueError('expected --count distinct formula crops, up to 128')
from paddlex.inference.common.reader import ReadImage
from paddlex.inference.models.formula_recognition.processors import LatexImageFormat, UniMERNetImgDecode, UniMERNetTestTransform
read=ReadImage(format="RGB")
decode=UniMERNetImgDecode((384,384))
transform=UniMERNetTestTransform()
layout=LatexImageFormat()
opts.out.mkdir()
for f in files:
 arr,=layout(transform(decode(read(imgs=[str(f)]))))
 if arr.shape!=(1,1,384,384): raise ValueError(arr.shape)
 with (opts.out/(f.stem+'.f32')).open('xb') as out: arr.astype('<f4').tofile(out)
