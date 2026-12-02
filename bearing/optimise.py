"""Development-only grouped optimisation; never uses baseline test bearings for selection."""
import argparse,json
from pathlib import Path
import numpy as np
from sklearn.model_selection import StratifiedKFold
from sklearn.neural_network import MLPClassifier
from .train_export import read_features, calibration, encode_features, export_integer, stats
from .features import FEATURE_NAMES

def predict(q,w,b,s):
    a=q.astype(np.int64)
    for i,(wi,bi) in enumerate(zip(w,b)):
        total=a@np.asarray(wi,dtype=np.int64).T+bi
        total=((total+(1<<31)) & 0xffffffff)-(1<<31)
        a=np.clip(total>>s,-128,127)
        if i<len(w)-1:a=np.maximum(a,0)
    return a.argmax(axis=1)

def run(path,baseline,out,quick=False, names=FEATURE_NAMES):
    rows,x,y,g=read_features(path,names)
    conditions=np.array([r.get("operating_condition","unknown") for r in rows])
    old=json.loads(baseline.read_text()); reserved=set(old['bearing_groups']['test'])
    dev=~np.isin(g,list(reserved)); ids=np.unique(g[dev]); labels=np.array([y[g==i][0] for i in ids]); folds=list(StratifiedKFold(3,shuffle=True,random_state=42).split(ids,labels))
    candidates=[((4,), 'adam'),((8,), 'adam'),((16,8),'adam'),((16,8),'lbfgs')]
    if quick:candidates=candidates[:1]
    trials=[]
    for hidden,solver in candidates:
        for balanced in (False,True):
            scores={s:[] for s in (4,5,6)}; floats=[]; iterations=[]
            for tr,va in folds:
                t=np.flatnonzero(np.isin(g,ids[tr])); v=np.flatnonzero(np.isin(g,ids[va])); center,scale=calibration(x[t]); q=encode_features(x,center,scale)
                m=MLPClassifier(hidden_layer_sizes=hidden,solver=solver,max_iter=100 if quick else 1500,random_state=42)
                weights=np.ones(len(t))
                if balanced:
                    for c in (0,1):
                        for group in np.unique(g[t][y[t]==c]):
                            mask=g[t]==group; weights[mask]=len(t)/(2*len(np.unique(g[t][y[t]==c]))*mask.sum())
                m.fit(q[t],y[t],sample_weight=weights); iterations.append(int(m.n_iter_)); floats.append(stats(y[v],m.predict(q[v])))
                for s in scores:
                    w,b,_=export_integer(m,q[t],s); pred=predict(q[v],w,b,s); metric=stats(y[v],pred)
                    metric['per_bearing']={str(k):{'windows':int((g[v]==k).sum()),'class':int(y[v][g[v]==k][0]),'accuracy':float(np.mean(pred[g[v]==k]==y[v][g[v]==k]))} for k in np.unique(g[v])}
                    metric['bearing_balanced_accuracy']=float(np.mean([np.mean([a['accuracy'] for a in metric['per_bearing'].values() if a['class']==c]) for c in (0,1)]))
                    metric['per_condition']={str(k):{'windows':int((conditions[v]==k).sum()),'accuracy':float(np.mean(pred[conditions[v]==k]==y[v][conditions[v]==k]))} for k in np.unique(conditions[v])}
                    scores[s].append(metric)
            for s,metrics in scores.items():
                trials.append(dict(hidden=list(hidden),solver=solver,balanced=balanced,shift=s,folds=metrics,float_folds=floats,iterations=iterations,mean_balanced_accuracy=float(np.mean([a['balanced_accuracy'] for a in metrics])),mean_bearing_balanced_accuracy=float(np.mean([a['bearing_balanced_accuracy'] for a in metrics])),worst_bearing_balanced_accuracy=min(a['bearing_balanced_accuracy'] for a in metrics)))
            print(hidden,solver,balanced,flush=True)
    best=max(trials,key=lambda a:(a['worst_bearing_balanced_accuracy'],a['mean_bearing_balanced_accuracy'])); t=np.flatnonzero(dev); center,scale=calibration(x[t]); q=encode_features(x,center,scale); weights=np.ones(len(t))
    if best['balanced']:
        for c in (0,1):
            for group in np.unique(g[t][y[t]==c]):
                mask=g[t]==group; weights[mask]=len(t)/(2*len(np.unique(g[t][y[t]==c]))*mask.sum())
    m=MLPClassifier(hidden_layer_sizes=tuple(best['hidden']),solver=best['solver'],max_iter=100 if quick else 1500,random_state=42).fit(q[t],y[t],sample_weight=weights)
    w,b,_=export_integer(m,q[t],best['shift']); out.mkdir(parents=True,exist_ok=True)
    model=dict(format='fpga-bearing-int8-v1',model_status='experimental_quality_not_accepted',input_size=len(names),layer_sizes=best['hidden']+[2],feature_names=list(names),feature_center=center.tolist(),feature_scale=scale.tolist(),input_gain=20.,weights=w,biases=b,shift=best['shift'],classes=['Healthy bearing','Damaged bearing'])
    (out/'bearing_model.json').write_text(json.dumps(model,indent=2)); (out/'optimisation.json').write_text(json.dumps(dict(quick=quick,reserved=sorted(reserved),development=ids.tolist(),best=best,trials=trials),indent=2)); print(best,flush=True)
if __name__=='__main__':
    p=argparse.ArgumentParser(); p.add_argument('--features',type=Path,required=True); p.add_argument('--baseline',type=Path,required=True); p.add_argument('--output',type=Path,required=True); p.add_argument('--feature-count',type=int,choices=(8,16,24),default=8); p.add_argument('--quick',action='store_true'); a=p.parse_args(); from .advanced_features import NAMES; run(a.features,a.baseline,a.output,a.quick,NAMES[:a.feature_count])
