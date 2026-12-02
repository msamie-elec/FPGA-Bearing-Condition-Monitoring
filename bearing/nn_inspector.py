"""Host-side arithmetic trace; never presented as FPGA internal readback."""
from .model_io import measurement_to_int8

def trace(values, model):
    a=measurement_to_int8(values,model); layers=[a]; details=[]
    for l,(weights,biases) in enumerate(zip(model['weights'],model['biases'])):
        row=[]
        for w,b in zip(weights,biases):
            products=[int(x)*int(y) for x,y in zip(a,w)]
            total=(int(b)+sum(products)+(1<<31))% (1<<32)-(1<<31)
            shifted=total>>model['shift']; clipped=max(-128,min(127,shifted))
            activation=max(0,clipped) if l<len(model['weights'])-1 else clipped
            row.append(dict(products=products,bias=b,accumulator=total,shifted=shifted,clipped=clipped,activation=activation))
        details.append(row); a=[r['activation'] for r in row]; layers.append(a)
    return layers,details
