"""Export timestamp-aligned measured features; no classifier fitting."""
import argparse
import csv
from pathlib import Path
import numpy as np
from .measured import read_recording
from .features import FEATURE_NAMES, extract_features


def export(input_dir, output, labels, fs=64000., window=8192, stride=8192, advanced=False):
    if not np.isfinite(fs) or fs <= 24000 or window < 32 or stride < 1:
        raise ValueError('Invalid sampling/window parameters')
    files = sorted(Path(input_dir).rglob('*.mat'))
    if not files:
        raise ValueError('No MAT recordings')
    from .advanced_features import NAMES, extract
    names, extractor = (NAMES, extract) if advanced else (FEATURE_NAMES, extract_features)
    rows = []
    for path in files:
        r = read_recording(path, labels)
        count = int(np.floor((r.time[-1]-r.time[0])*fs))+1
        t = r.time[0]+np.arange(count)/fs
        t = t[t <= r.time[-1]]
        v = np.interp(t,r.time,r.vibration)
        c = np.interp(t,r.time,r.current)
        p = r.provenance
        for start in range(0,len(t)-window+1,stride):
            f = extractor(v[start:start+window],c[start:start+window],fs)
            rows.append([path.name,p['bearing_id'],p['ground_truth'],start,p['operating_condition'],fs,window,p['sha256'],*f])
    if not rows:
        raise ValueError('No complete windows')
    output = Path(output)
    output.parent.mkdir(parents=True,exist_ok=True)
    with output.open('w',newline='',encoding='utf-8') as h:
        w=csv.writer(h)
        w.writerow(['source_file','bearing_id','class_id','window_start_sample','operating_condition','sample_rate_hz','window_samples','source_sha256',*names])
        w.writerows(rows)
    return len(rows)

if __name__ == '__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--input',type=Path,required=True)
    p.add_argument('--output',type=Path,required=True)
    p.add_argument('--labels',type=Path,default=Path('bearing/paderborn_labels_official.csv'))
    p.add_argument("--advanced",action="store_true")
    a=p.parse_args()
    print('Exported',export(a.input,a.output,a.labels,advanced=a.advanced),'measured windows; not independent specimens')
