"""Physical FPGA parity test. Synthetic vectors, not diagnostic accuracy."""
import argparse, csv, json, random, sys, time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from host.bearing_axi_serial import BearingAxiBoard, verify_firmware
from bearing.axi_application import program


def reference(x, model):
    for layer, (weights, biases) in enumerate(zip(model['weights'], model['biases'])):
        y=[]
        for w,b in zip(weights,biases):
            s=(sum(a*c for a,c in zip(x,w))+b+2**31)%2**32-2**31
            q=max(-128,min(127,s >> model['shift']))
            y.append(max(0,q) if layer<len(model['weights'])-1 else q)
        x=y
    return x, int(x[1]>x[0])


def fixtures(seed):
    rng=random.Random(seed)
    for dims,shift in [((8,16,8,2),5),((8,4,2),3),((16,16,8,2),6),((24,16,8,2),7)]:
        yield dict(input_size=dims[0],layer_sizes=list(dims[1:]),shift=shift,
                   weights=[[[rng.randint(-8,8) for _ in range(a)] for _ in range(b)] for a,b in zip(dims,dims[1:])],
                   biases=[[rng.randint(-512,512) for _ in range(b)] for b in dims[1:]])


def main():
    p=argparse.ArgumentParser(description=__doc__); p.add_argument('--port',required=True); p.add_argument('--count',type=int,default=256,help='vectors per model'); p.add_argument('--output',type=Path,default=Path('build/hil')); a=p.parse_args()
    if a.count<4:p.error('count must be at least 4')
    import serial
    a.output.mkdir(parents=True,exist_ok=True)
    seed=20261126; rng=random.Random(seed+1); total=passed=0; error=None; firmware=None
    latencies={}
    start=time.monotonic()
    try:
        with serial.Serial(a.port,115200,timeout=2,write_timeout=2) as s, (a.output/'parity.csv').open('w',newline='') as f:
            s.reset_input_buffer(); board=BearingAxiBoard(s); firmware=verify_firmware(board); print(f"Verified firmware: 0x{firmware:08x}",flush=True)
            writer=csv.writer(f); writer.writerow(['model','case','features','expected_logits','actual_logits','expected_class','actual_class','cycles','match'])
            for i,m in enumerate(fixtures(seed)):
                print('Programming',m['input_size'],m['layer_sizes'],flush=True); program(board,m)
                n=m['input_size']; vectors=[[0]*n,[127]*n,[-128]*n,[-128 if j%2 else 127 for j in range(n)]]
                vectors += [[rng.randint(-128,127) for _ in range(n)] for _ in range(a.count-4)]
                for j,x in enumerate(vectors):
                    expected,winner=reference(x,m); actual,cls,cycles=board.infer(x)
                    ok=list(actual)==expected and cls==winner and cycles==(352,68,480,608)[i]
                    latencies.setdefault(i, []).append(cycles)
                    total+=1; passed+=int(ok); writer.writerow([i,j,json.dumps(x),expected,list(actual),winner,cls,cycles,ok]); f.flush()
                print(f'Model {i}: cumulative {passed}/{total}',flush=True)
    except Exception as exc:
        error=repr(exc); print(error,file=sys.stderr)
    ok=error is None and total==4*a.count and passed==total
    summary=dict(firmware_build=firmware,seed=seed,port=a.port,planned=4*a.count,executed=total,passed=passed,error=error,success=ok,elapsed_seconds=time.monotonic()-start,purpose='synthetic hardware parity, not diagnostic accuracy')
    summary['cycles_by_model']={str(i):dict(min=min(v),max=max(v),mean=sum(v)/len(v)) for i,v in latencies.items()}
    (a.output/'summary.json').write_text(json.dumps(summary,indent=2)+'\n'); print(json.dumps(summary,indent=2)); return 0 if ok else 1

if __name__=='__main__': raise SystemExit(main())
