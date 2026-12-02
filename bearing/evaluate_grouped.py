"""Predeclared nested specimen-group evaluation of existing measured features.

No untouched-test claim: all local bearings have historical exposure. Outer folds
estimate this fixed procedure; no outer result participates in candidate selection.
"""
from __future__ import annotations
import argparse
import copy
import csv
import hashlib
import json
import time
import warnings
from pathlib import Path

import numpy as np
from sklearn.exceptions import ConvergenceWarning
from sklearn.model_selection import StratifiedKFold
from sklearn.neural_network import MLPClassifier
from threadpoolctl import threadpool_limits

from .advanced_features import NAMES, extract
from .build_feature_table import load_labels
from .measured import read_recording
from .train_export import calibration, encode_features, export_integer

SEED = 20261126
CANDIDATES = (
    dict(name='8x8_scaled_balanced', features=8, hidden=[8], normalized=True, balanced=True, alpha=.1),
    dict(name='16x8_scaled_balanced', features=16, hidden=[8], normalized=True, balanced=True, alpha=.1),
    dict(name='24x8_scaled_balanced', features=24, hidden=[8], normalized=True, balanced=True, alpha=.1),
    dict(name='24x16x8_scaled_balanced', features=24, hidden=[16,8], normalized=True, balanced=True, alpha=.1),
    dict(name='24x8_raw_balanced', features=24, hidden=[8], normalized=False, balanced=True, alpha=.1),
    dict(name='24x8_scaled_unweighted', features=24, hidden=[8], normalized=True, balanced=False, alpha=.1),
)
PROTOCOL = dict(seed=SEED, outer_folds=3, inner_folds=2, max_iterations=250,
                max_fun=10000, train_windows_per_bearing_condition=32,
                shifts=[4,5,6], candidates=list(CANDIDATES),
                selection='mean inner class-balanced per-bearing accuracy, then worst inner fold, then fewer parameters',
                decision='signed argmax; ties class0; no tuned post-hoc threshold',
                evaluation_scope='exploratory nested grouped validation; no pristine external test available')


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def dump(path, value):
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    Path(path).write_text(json.dumps(value, indent=2, allow_nan=False), encoding='utf-8')


def load_table(path):
    with Path(path).open(newline='', encoding='utf-8-sig') as handle:
        rows = list(csv.DictReader(handle))
    required = {'source_file','bearing_id','class_id','window_start_sample',
                'operating_condition','source_sha256','sample_rate_hz','window_samples', *NAMES}
    if not rows or not required <= rows[0].keys():
        raise ValueError('Expected measured advanced-feature table with source provenance')
    x = np.asarray([[float(r[n]) for n in NAMES] for r in rows])
    y = np.asarray([int(r['class_id']) for r in rows])
    groups = np.asarray([r['bearing_id'] for r in rows])
    conditions = np.asarray([r['operating_condition'] for r in rows])
    keys = [(r['source_file'], int(r['window_start_sample'])) for r in rows]
    if not np.isfinite(x).all() or set(y) != {0,1} or len(set(keys)) != len(keys):
        raise ValueError('Nonfinite features, invalid classes or duplicate windows')
    for group in np.unique(groups):
        if len(set(y[groups == group])) != 1:
            raise ValueError('Conflicting labels within a physical bearing')
    return rows, x, y, groups, conditions


def group_folds(y, groups, indices, count, seed):
    indices = np.asarray(indices)
    ids = np.unique(groups[indices])
    labels = np.array([y[indices][groups[indices] == g][0] for g in ids])
    if any(np.sum(labels == c) < count for c in (0,1)):
        raise ValueError('Too few physical bearings per class for grouped folds')
    splitter = StratifiedKFold(count, shuffle=True, random_state=seed)
    result = []
    for train, valid in splitter.split(ids, labels):
        a = indices[np.isin(groups[indices], ids[train])]
        b = indices[np.isin(groups[indices], ids[valid])]
        assert not set(groups[a]) & set(groups[b])
        result.append((a,b))
    return result


def sample_training(indices, groups, conditions, cap):
    selected = []
    for group in np.unique(groups[indices]):
        for condition in np.unique(conditions[indices]):
            subset = indices[(groups[indices] == group) & (conditions[indices] == condition)]
            if len(subset):
                selected.extend(subset[np.linspace(0, len(subset)-1, min(cap,len(subset)), dtype=int)])
    return np.asarray(selected, dtype=int)


def sample_weights(y, groups):
    weights = np.zeros(len(y), dtype=float)
    for c in (0,1):
        specimens = np.unique(groups[y == c])
        if not len(specimens):
            raise ValueError('Both classes are required in a training fold')
        for specimen in specimens:
            mask = groups == specimen
            weights[mask] = len(y)/(2*len(specimens)*mask.sum())
    return weights


def scores(y, prediction):
    cm = np.zeros((2,2), dtype=int)
    np.add.at(cm, (y, prediction), 1)
    tn,fp,fn,tp = map(int, cm.ravel())
    specificity = tn/(tn+fp) if tn+fp else None
    recall = tp/(tp+fn) if tp+fn else None
    return dict(samples=len(y), confusion_matrix_rows_actual_0_1=cm.tolist(),
                accuracy=float(np.mean(y == prediction)),
                balanced_accuracy=(specificity+recall)/2 if specificity is not None and recall is not None else None,
                damaged_recall=recall, healthy_specificity=specificity,
                false_alarm_rate=1-specificity if specificity is not None else None,
                f1_score=2*tp/(2*tp+fp+fn) if 2*tp+fp+fn else 0.)


def detailed_scores(y, prediction, groups, conditions):
    result = scores(y, prediction)
    result['per_bearing'] = {str(g): dict(class_id=int(y[groups == g][0]),
        windows=int(np.sum(groups == g)), accuracy=float(np.mean(y[groups == g] == prediction[groups == g])))
        for g in np.unique(groups)}
    result['bearing_balanced_accuracy'] = float(np.mean([
        np.mean([v['accuracy'] for v in result['per_bearing'].values() if v['class_id'] == c])
        for c in (0,1)]))
    result['per_operating_condition'] = {str(c): scores(y[conditions == c], prediction[conditions == c])
                                       for c in np.unique(conditions)}
    return result


def fixed_logits(q, weights, biases, shift, diagnostics=False):
    a = np.asarray(q, dtype=np.int64)
    clips = []
    for layer, (w,b) in enumerate(zip(weights,biases)):
        accum = a @ np.asarray(w, dtype=np.int64).T + np.asarray(b, dtype=np.int64)
        # Original accelerator wraps INT32, then arithmetic shift and saturation.
        accum = (accum + 2**31) % 2**32 - 2**31
        shifted = accum >> shift
        clips.append(float(np.mean((shifted < -128) | (shifted > 127))))
        a = np.clip(shifted, -128, 127)
        if layer < len(weights)-1:
            a = np.maximum(a, 0)
    if diagnostics:
        return a, dict(layer_saturation_fraction=clips,
                       output_tie_fraction=float(np.mean(a[:,0] == a[:,1])))
    return a


def fit_candidate(candidate, indices, x, y, groups, conditions):
    fit_ids = sample_training(indices, groups, conditions, PROTOCOL['train_windows_per_bearing_condition'])
    n = candidate['features']
    center, scale = calibration(x[fit_ids,:n])
    q = encode_features(x[:,:n], center, scale)
    divisor = 20. if candidate['normalized'] else 1.
    model = MLPClassifier(hidden_layer_sizes=tuple(candidate['hidden']), solver='lbfgs',
                          alpha=candidate['alpha'], max_iter=PROTOCOL['max_iterations'],
                          max_fun=PROTOCOL['max_fun'], random_state=SEED, tol=1e-5)
    weighting = sample_weights(y[fit_ids], groups[fit_ids]) if candidate['balanced'] else np.ones(len(fit_ids))
    start = time.perf_counter()
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter('always', ConvergenceWarning)
        model.fit(q[fit_ids]/divisor, y[fit_ids], sample_weight=weighting)
    integer_source = copy.deepcopy(model)
    integer_source.coefs_[0] /= divisor
    info = dict(training_windows=len(fit_ids), training_bearings=sorted(set(groups[fit_ids])),
                n_iter=int(model.n_iter_), loss=float(model.loss_),
                elapsed_s=time.perf_counter()-start,
                convergence_warnings=[str(w.message) for w in caught],
                input_saturation_fraction=float(np.mean((q[fit_ids] == -128) | (q[fit_ids] == 127))))
    return model, integer_source, q, fit_ids, center, scale, info


def select_candidate(pool, x, y, groups, conditions, seed):
    folds = group_folds(y, groups, pool, PROTOCOL['inner_folds'], seed)
    trials = []
    for candidate in CANDIDATES:
        results = {shift: [] for shift in PROTOCOL['shifts']}
        for fold, (train, valid) in enumerate(folds):
            model, source, q, fit_ids, _, _, info = fit_candidate(candidate, train, x, y, groups, conditions)
            float_pred = model.predict(q[valid]/(20. if candidate['normalized'] else 1.))
            for shift in PROTOCOL['shifts']:
                w,b,_ = export_integer(source, q[fit_ids], shift)
                pred = fixed_logits(q[valid],w,b,shift).argmax(axis=1)
                results[shift].append(dict(fold=fold, train_bearings=sorted(set(groups[train])),
                    validation_bearings=sorted(set(groups[valid])), fit=info,
                    floating=detailed_scores(y[valid],float_pred,groups[valid],conditions[valid]),
                    int8=detailed_scores(y[valid],pred,groups[valid],conditions[valid])))
        widths = [candidate['features'],*candidate['hidden'],2]
        parameters = sum(a*b+b for a,b in zip(widths,widths[1:]))
        for shift, fold_results in results.items():
            values = [r['int8']['bearing_balanced_accuracy'] for r in fold_results]
            trials.append(dict(candidate=candidate, shift=shift, parameters=parameters,
                mean_inner_bearing_balanced_accuracy=float(np.mean(values)),
                worst_inner_bearing_balanced_accuracy=float(min(values)), folds=fold_results))
    best = max(trials, key=lambda r:(r['mean_inner_bearing_balanced_accuracy'],
               r['worst_inner_bearing_balanced_accuracy'], -r['parameters'], -r['shift']))
    return best, trials


def model_manifest(candidate, shift, source, q, fit_ids, center, scale, groups, feature_digest):
    weights,biases,_ = export_integer(source,q[fit_ids],shift)
    return dict(format='fpga-bearing-int8-v1', model_type='nested_grouped_development_candidate',
        model_status='experimental_quality_not_accepted', input_size=candidate['features'],
        layer_sizes=candidate['hidden']+[2], feature_names=list(NAMES[:candidate['features']]),
        classes=['Healthy bearing','Damaged bearing'], feature_center=center.tolist(),
        feature_scale=scale.tolist(), input_gain=20., shift=shift, weights=weights, biases=biases,
        dataset_provenance='Local Paderborn measured feature table; CC BY-NC 4.0; not redistributed',
        feature_table_sha256=feature_digest,
        training_bearings=sorted(set(groups[fit_ids])), evaluation_scope=PROTOCOL['evaluation_scope'],
        selected_candidate=candidate, decision_threshold='signed argmax; ties class0')


def audit_data(path, raw, output):
    rows,x,y,groups,conditions = load_table(path)
    by_file = {}
    for row in rows:
        by_file.setdefault(row['source_file'],[]).append(row)
    files = sorted(Path(raw).rglob('*.mat'))
    if len({p.name for p in files}) != len(files) or {p.name for p in files} != set(by_file):
        raise ValueError('Raw files and feature-table source inventory differ')
    records=[]
    comparisons=[]
    compared=set()
    for index,file in enumerate(files):
        record=read_recording(file)
        p=record.provenance
        entries=by_file[file.name]
        if any(r['source_sha256'] != p['sha256'] or r['bearing_id'] != p['bearing_id']
               or int(r['class_id']) != p['ground_truth'] or r['operating_condition'] != p['operating_condition']
               or float(r['sample_rate_hz']) != 64000 or int(r['window_samples']) != 8192 for r in entries):
            raise ValueError(f'Feature provenance mismatch: {file}')
        count=int(np.floor((record.time[-1]-record.time[0])*64000))+1
        starts=list(range(0,count-8192+1,8192))
        if sorted(int(r['window_start_sample']) for r in entries) != starts:
            raise ValueError(f'Window coverage mismatch: {file}')
        key=(p['bearing_id'],p['operating_condition'])
        if key not in compared:
            t=record.time[0]+np.arange(8192)/64000
            f=extract(np.interp(t,record.time,record.vibration),np.interp(t,record.time,record.current),64000)
            first=next(r for r in entries if int(r['window_start_sample']) == 0)
            expected=np.array([float(first[n]) for n in NAMES])
            if not np.allclose(f,expected,rtol=1e-9,atol=1e-11):
                raise ValueError(f'Recomputed feature mismatch: {file}')
            comparisons.append(dict(source_file=file.name,max_abs_error=float(np.max(abs(f-expected)))))
            compared.add(key)
        records.append(p)
        if (index+1)%200 == 0:
            print(f'Audit {index+1}/{len(files)}',flush=True)
    result=dict(status='PASS', files=len(files), windows=len(rows), specimens=len(set(groups)),
        healthy_specimens=len(set(groups[y==0])), damaged_specimens=len(set(groups[y==1])),
        raw_bytes=sum(p.stat().st_size for p in files), feature_table_sha256=digest(path),
        original_known_unreadable_file='KA08/N15_M01_F10_KA08_2.mat absent on arrival; not deleted in this run',
        recomputed_feature_windows=comparisons, records=records)
    dump(output,result)
    return result


def evaluate(path, output):
    output=Path(output); output.mkdir(parents=True,exist_ok=True)
    dump(output/'protocol.json',PROTOCOL)
    rows,x,y,groups,conditions=load_table(path)
    checksum=digest(path)
    indices=np.arange(len(y))
    outer=group_folds(y,groups,indices,PROTOCOL['outer_folds'],SEED)
    prediction_int=np.full(len(y),-1);prediction_float=np.full(len(y),-1)
    outer_reports=[]
    for fold,(pool,test) in enumerate(outer):
        print(f'Outer fold {fold+1}: selecting on {len(set(groups[pool]))} training specimens',flush=True)
        best,trials=select_candidate(pool,x,y,groups,conditions,SEED+fold+1)
        candidate=best['candidate'];shift=best['shift']
        model,source,q,fit_ids,center,scale,info=fit_candidate(candidate,pool,x,y,groups,conditions)
        manifest=model_manifest(candidate,shift,source,q,fit_ids,center,scale,groups,checksum)
        logit,diag=fixed_logits(q[test],manifest['weights'],manifest['biases'],shift,True)
        prediction_int[test]=logit.argmax(axis=1)
        prediction_float[test]=model.predict(q[test]/(20. if candidate['normalized'] else 1.))
        report=dict(fold=fold,test_bearings=sorted(set(groups[test])),selected=best,inner_trials=trials,fit=info,
            floating=detailed_scores(y[test],prediction_float[test],groups[test],conditions[test]),
            int8=detailed_scores(y[test],prediction_int[test],groups[test],conditions[test]),
            quantisation=diag, float_int8_class_agreement=float(np.mean(prediction_float[test]==prediction_int[test])))
        outer_reports.append(report)
        dump(output/f'outer_{fold}.json',report)
        dump(output/f'outer_{fold}_model.json',manifest)
        print('Outer',fold,'BA',report['int8']['balanced_accuracy'],'FAR',report['int8']['false_alarm_rate'],flush=True)
    assert np.all(prediction_int >= 0) and np.all(prediction_float >= 0)
    report=dict(protocol=PROTOCOL,feature_table_sha256=checksum,windows=len(y),specimens=len(set(groups)),
        outer_folds=outer_reports,
        floating=detailed_scores(y,prediction_float,groups,conditions),
        int8=detailed_scores(y,prediction_int,groups,conditions),
        float_int8_class_agreement=float(np.mean(prediction_int==prediction_float)))
    for kind in ('floating','int8'):
        values=[r[kind]['bearing_balanced_accuracy'] for r in outer_reports]
        report[kind]['outer_bearing_balanced_accuracy_mean']=float(np.mean(values))
        report[kind]['outer_bearing_balanced_accuracy_std']=float(np.std(values,ddof=1))
    dump(output/'evaluation.json',report)
    print('Selecting deployment candidate with grouped CV; no independent final-model test claim',flush=True)
    best,trials=select_candidate(indices,x,y,groups,conditions,SEED+99)
    candidate=best['candidate'];shift=best['shift']
    model,source,q,fit_ids,center,scale,info=fit_candidate(candidate,indices,x,y,groups,conditions)
    manifest=model_manifest(candidate,shift,source,q,fit_ids,center,scale,groups,checksum)
    dump(output/'bearing_model.json',manifest)
    dump(output/'deployment_selection.json',dict(best=best,trials=trials,fit=info,
         note='Refit on all development specimens; nested OOF metrics belong to the procedure, not an untouched test of this model.'))
    # Record OOF decisions only, retaining source metadata for repeatable inspection.
    with (output/'out_of_fold_predictions.csv').open('w',newline='',encoding='utf-8') as handle:
        writer=csv.writer(handle)
        writer.writerow(['source_file','bearing_id','operating_condition','window_start_sample','actual','float_class','int8_class'])
        for i,row in enumerate(rows):
            writer.writerow([row['source_file'],groups[i],conditions[i],row['window_start_sample'],int(y[i]),int(prediction_float[i]),int(prediction_int[i])])
    print(json.dumps({k:report[k] for k in ('floating','int8')},indent=2),flush=True)
    return report


if __name__ == '__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--features',type=Path,default=Path('build/bearing/features_advanced.csv'))
    parser.add_argument('--output',type=Path,default=Path('build/bearing/nested_evaluation'))
    parser.add_argument('--audit-raw',type=Path)
    parser.add_argument('--audit-only',action='store_true')
    args=parser.parse_args()
    with threadpool_limits(limits=1):
        if args.audit_raw:
            result=audit_data(args.features,args.audit_raw,args.output/'data_audit.json')
            print('Data audit',result['status'],result['files'],'recordings',flush=True)
        if not args.audit_only:
            evaluate(args.features,args.output)
