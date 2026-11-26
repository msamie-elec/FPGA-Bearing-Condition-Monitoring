"""Application model loader for Project 4 AXI transport, not legacy UART."""
from .model_io import reference_prediction


def program(board, model):
    dims = [model.get('input_size',8), *model.get('layer_sizes',(16,8,2))]
    if not 2<=len(dims)<=5 or dims[-1]!=2 or any(not 1<=d<=32 for d in dims):
        raise ValueError('Unsupported topology')
    board.ping()
    if board.read(0x48)!=0x42434d32:
        raise RuntimeError('FBCM5 bitstream required')
    board.write(8,4)
    padded=dims+[0]*(5-len(dims))
    config=sum(d<<(8*i) for i,d in enumerate(padded[:4]))
    tail=padded[4]|((len(dims)-1)<<8)
    board.write(0x40,config); board.write(0x44,tail)
    if board.read(0x40)!=config or board.read(0x44)!=tail:
        raise RuntimeError('Topology readback mismatch')
    board.write(12,model['shift'])
    nw=nb=0
    for l,(ni,no) in enumerate(zip(dims,dims[1:])):
        for n in range(no):
            for i in range(ni):
                board.write(0x24,l*1024+n*32+i)
                board.write(0x28,model['weights'][l][n][i]&255,1); nw+=1
            board.write(0x2c,l*32+n)
            board.write(0x30,model['biases'][l][n]); nb+=1
    if board.read(0x20)!=(nb<<16|nw):
        raise RuntimeError('Incomplete model load')
    board.write(0x34,1)
    if not board.read(4)&8:
        raise RuntimeError('Model not ready')


def compare(board, features, model):
    q, logits, pred = reference_prediction(features,model)
    actual, winner, cycles = board.infer(q)
    return {'int8':q,'reference':list(logits),'fpga':list(actual),'class':winner,
            'reference_class':pred,'cycles':cycles,'match':list(actual)==list(logits) and winner==pred and cycles>0}
