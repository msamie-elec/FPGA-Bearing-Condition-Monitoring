"""Read and validate trained bearing-model manifests; program existing FPGA UART.

Refuses corrupted or incomplete model files rather than silently loading
zero weights. The FPGA protocol itself performs no authenticity verification.
"""
from __future__ import annotations

import json
from pathlib import Path
import numpy as np

from .features import FEATURE_NAMES
from .train_export import encode_features, fixed_infer

SIZES=(16,8,2)


def read_model(path):
    record=json.loads(Path(path).read_text(encoding="utf-8"))
    if record.get("format")!="fpga-bearing-int8-v1":
        raise ValueError("Unrecognised bearing-model format")
    sizes=tuple(record.get("layer_sizes",[]))
    ni=record.get("input_size")
    if type(ni)!=int or not 1<=ni<=32 or not 1<=len(sizes)<=4 or sizes[-1]!=2 or any(type(n)!=int or not 1<=n<=32 for n in sizes):
        raise ValueError("Invalid bearing topology")
    from .advanced_features import NAMES
    names=record.get("feature_names",[])
    if len(names)!=ni or len(set(names))!=ni or not set(names)<=set(NAMES):
        raise ValueError("Feature order differs from trained model")
    shift=record.get("shift")
    if not isinstance(shift,int) or not 0<=shift<=15:
        raise ValueError("Invalid FPGA right shift")
    widths=(ni,*sizes)
    weights=record["weights"]
    biases=record["biases"]
    if len(weights)!=len(sizes) or len(biases)!=len(sizes):
        raise ValueError("Incorrect layer count")
    for l in range(len(sizes)):
        if len(weights[l])!=widths[l+1] or len(biases[l])!=widths[l+1]:
            raise ValueError("Incorrect neuron count in model")
        for neuron in weights[l]:
            if len(neuron)!=widths[l]:
                raise ValueError("Incorrect input width in model")
            if any(type(w)!=int or not -128<=w<=127 for w in neuron):
                raise ValueError("Invalid signed INT8 model weight")
        if any(type(b)!=int or not -(1<<31)<=b<(1<<31) for b in biases[l]):
            raise ValueError("Invalid signed INT32 bias")
    for key in ("feature_center","feature_scale"):
        values=np.asarray(record[key],dtype=float)
        if values.shape!=(ni,) or not np.all(np.isfinite(values)):
            raise ValueError(f"Invalid {key}")
    if any(s<=0 for s in record["feature_scale"]):
        raise ValueError("Preprocessing scale must be positive")
    return record


def measurement_to_int8(features,record):
    x=np.asarray(features,dtype=float)
    if x.shape!=(len(record["feature_center"]),) or not np.all(np.isfinite(x)):
        raise ValueError("Model-sized finite measured feature values required")
    return encode_features(x,np.asarray(record["feature_center"]),
                            np.asarray(record["feature_scale"])).tolist()


def reference_prediction(features,record):
    q=measurement_to_int8(features,record)
    outputs,pred=fixed_infer(q,record["weights"],record["biases"],record["shift"])
    return q,outputs,pred


def load_fpga_model(board,record,progress=None):
    """Program weights/biases to the existing UART NPU. Wait for ACK per write."""
    if tuple(record["layer_sizes"])!=SIZES:
        raise ValueError("Legacy loader requires fixed topology")
    previous=8
    total=sum(w*p for p,w in zip((8,16,8),(16,8,2)))
    done=0
    for layer,width in enumerate(SIZES):
        for neuron in range(width):
            for feature in range(previous):
                board.write_weight(layer*1024 + neuron*32 + feature,
                                   record["weights"][layer][neuron][feature])
                done+=1
                if progress and (done%32==0 or done==total):
                    progress(done,total)
            board.write_bias(layer*32+neuron,record["biases"][layer][neuron])
        previous=width
    board.configure(8,SIZES,shift=record["shift"])
