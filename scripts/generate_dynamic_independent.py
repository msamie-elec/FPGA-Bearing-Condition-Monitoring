"""Independent dynamic-topology parity vectors (not classifier training)."""
from pathlib import Path
import json
import random

def signed32(x):
    x &= 0xffffffff
    return x-(1<<32) if x&(1<<31) else x

def infer(xs, dims, weights, biases, shift):
    for layer, width in enumerate(dims[1:]):
        ys=[]
        for n in range(width):
            total=signed32(biases[layer*32+n]+sum(x*weights[layer*1024+n*32+i] for i,x in enumerate(xs)))
            y=max(-128,min(127,total >> shift))
            ys.append(max(0,y) if layer<len(dims)-2 else y)
        xs=ys
    return xs,0 if xs[0]>=xs[1] else 1

def main():
    out=Path('build/dynamic_independent');out.mkdir(parents=True,exist_ok=True)
    configs=[(24,16,8,2),(32,32,32,32,2),(5,7,2),(1,2),(16,16,8,2)]
    shifts=[4,6,3,0,5]
    rng=random.Random(2026112618);weights_all=[];biases_all=[];vectors=[];config_words=[]
    for model,(dims,shift) in enumerate(zip(configs,shifts)):
        w=[rng.randrange(-8,9) for _ in range(4096)]
        b=[rng.randrange(-256,257) for _ in range(128)]
        if model==3:
            w[0],w[32]=127,-128;b[0],b[1]=2147483647,-2147483648
        padded=list(dims)+[0]*(5-len(dims))
        config_words.append(sum(x<<(8*i) for i,x in enumerate(padded[:4]))|((padded[4]|((len(dims)-1)<<8))<<32))
        for case in range(128):
            xs=([0]*dims[0] if case==0 else [127]*dims[0] if case==1 else [-128]*dims[0] if case==2 else [rng.randrange(-128,128) for _ in range(dims[0])])
            logits,winner=infer(xs,dims,w,b,shift)
            # Poison unused bytes; they must never influence the configured width.
            packed=sum((x&255)<<(8*i) for i,x in enumerate(xs+[93]*(32-len(xs))))
            vectors.append((packed<<17)|((logits[0]&255)<<1)|((logits[1]&255)<<9)|winner)
        weights_all+=w;biases_all+=b
    for name,values,digits,mask in [('weights',weights_all,2,255),('biases',biases_all,8,0xffffffff),('vectors',vectors,69,(1<<273)-1),('configs',config_words,16,(1<<64)-1),('shifts',shifts,1,15)]:
        (out/(name+'.hex')).write_text(''.join(f'{v&mask:0{digits}x}\n' for v in values))
    (out/'manifest.json').write_text(json.dumps(dict(seed=2026112618,topologies=configs,shifts=shifts,cases=640,cases_per_model=128),indent=2)+'\n')
    print('DYNAMIC INDEPENDENT GOLDEN: 640 cases, 5 topologies, seed=2026112618')
if __name__=='__main__':main()
