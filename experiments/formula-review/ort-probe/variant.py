"""Build candidate model variants; outputs are excluded from version control."""
import argparse
from pathlib import Path
import onnx
from onnxruntime.quantization import QuantType, quantize_dynamic
from onnxconverter_common.float16 import convert_float_to_float16

p=argparse.ArgumentParser(description=__doc__)
p.add_argument("format",choices=["int8","fp16"]);p.add_argument("source",type=Path);p.add_argument("dest",type=Path)
a=p.parse_args()
if a.dest.exists(): raise FileExistsError(a.dest)
if a.format=="int8":
    quantize_dynamic(a.source,a.dest,op_types_to_quantize=["MatMul","Gemm"],per_channel=True,weight_type=QuantType.QInt8,extra_options={"EnableSubgraph":True})
else:
    model=convert_float_to_float16(onnx.load(a.source),keep_io_types=True)
    onnx.save(model,a.dest)
onnx.checker.check_model(str(a.dest))
