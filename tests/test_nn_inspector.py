import random
from pathlib import Path
from bearing.model_io import read_model,reference_prediction
from bearing.nn_inspector import trace

def test_trace_matches_reference():
    model=read_model(Path('build/bearing/topology_search/bearing_model.json'))
    rng=random.Random(9)
    for _ in range(100):
        values=[c+s*rng.uniform(-4,4) for c,s in zip(model['feature_center'],model['feature_scale'])]
        layers,details=trace(values,model)
        q,out,_=reference_prediction(values,model)
        assert layers[0]==q and layers[-1]==out
        assert all(d['activation']==a for row,acts in zip(details,layers[1:]) for d,a in zip(row,acts))
