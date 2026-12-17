"""Hoist tensor Constants for ORT quantizer, preserving lexical graph scopes."""
import argparse
from collections import Counter
from pathlib import Path
import onnx
from onnxruntime.quantization import quantize_dynamic,QuantType
p=argparse.ArgumentParser(description=__doc__)
p.add_argument("source",type=Path);p.add_argument("out",type=Path)
a=p.parse_args()
if a.out.exists(): raise FileExistsError(a.out)
m=onnx.load(a.source)
stats=Counter()
def hoist(g):
    retained=[]
    for n in g.node:
        if n.op_type=="Constant" and n.domain=="" and len(n.output)==1 and len(n.attribute)==1 and n.attribute[0].name=="value" and n.attribute[0].type==onnx.AttributeProto.TENSOR:
            t=n.attribute[0].t
            t.name=n.output[0]
            g.initializer.add().CopyFrom(t)
            stats["hoisted_constants"]+=1
        else:
            for attr in n.attribute:
                if attr.HasField('g'): hoist(attr.g)
                for sub in attr.graphs: hoist(sub)
            retained.append(n)
    del g.node[:]
    g.node.extend(retained)
hoist(m.graph)
print(stats,flush=True)
quantize_dynamic(m,a.out,op_types_to_quantize=["MatMul","Gemm"],per_channel=True,weight_type=QuantType.QInt8,extra_options={"EnableSubgraph":True})
onnx.checker.check_model(str(a.out))
out=onnx.load(a.out,load_external_data=False)
def ops(g):
    for n in g.node:
        yield n.op_type
        for attr in n.attribute:
            if attr.HasField('g'): yield from ops(attr.g)
            for sub in attr.graphs: yield from ops(sub)
print(Counter(ops(out.graph)))
