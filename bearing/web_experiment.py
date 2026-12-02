"""Experiment 1: shared host inference, no FPGA writes."""
from .analysis import analyze_simulation
from .simulator import BearingConfig
from .advanced_features import NAMES, extract
from .model_io import reference_prediction

def evaluate(model, **settings):
    a=analyze_simulation(BearingConfig(duration=.128, diameter_ratio=.2324, **settings))
    bank=dict(zip(NAMES,extract(a.vibration,a.current,a.sample_rate_hz)))
    values=[float(bank[n]) for n in model['feature_names']]
    q,scores,pred=reference_prediction(values,model)
    return a,values,q,scores,pred
