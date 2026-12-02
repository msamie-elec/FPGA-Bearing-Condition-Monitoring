"""Audit and replay the actual Paderborn X/Y MATLAB schema.

Raw files stay unchanged. Empty Unit fields remain explicitly unverified.
The two waveform channels must reference the same monotonic time axis.
"""
import argparse
from dataclasses import dataclass
import hashlib
import json
from pathlib import Path

import numpy as np
from scipy.io import loadmat

from .analysis import analyze_signals
from .build_feature_table import BEARING_CODE, load_labels
from .convert_mat import CONDITION


@dataclass(frozen=True)
class MeasuredRecording:
    time: np.ndarray
    vibration: np.ndarray
    current: np.ndarray
    provenance: dict


def _text(value):
    array = np.asarray(value)
    return str(array.item()) if array.size == 1 else ''


def read_recording(path, labels_path=Path('bearing/paderborn_labels_official.csv')):
    path = Path(path)
    content = loadmat(path, simplify_cells=True)
    roots = [v for k,v in content.items() if not k.startswith('__')]
    if len(roots) != 1 or not isinstance(roots[0], dict):
        raise ValueError('Expected exactly one Paderborn measurement structure')
    root = roots[0]
    if not isinstance(root.get('Y'), list) or not isinstance(root.get('X'), list):
        raise ValueError('Expected Paderborn X time axes and Y channels')
    channels = {}
    for entry in root['Y']:
        name = _text(entry.get('Name', ''))
        if name in channels:
            raise ValueError(f'Duplicate channel {name}')
        channels[name] = entry
    required = ('vibration_1', 'phase_current_1')
    if any(name not in channels for name in required):
        raise ValueError('Missing named vibration/current channel')
    axes, arrays = [], []
    for name in required:
        entry = channels[name]
        index = entry.get('XIndex')
        if not isinstance(index, (int, np.integer)) or not 1 <= index <= len(root['X']):
            raise ValueError('Invalid channel XIndex')
        axis = root['X'][index-1]
        if entry.get('Raster') != axis.get('Raster') or entry.get('DownSampling') != 1:
            raise ValueError('Raster/downsampling mapping requires investigation')
        x = np.asarray(axis['Data'], dtype=float)
        y = np.asarray(entry['Data'], dtype=float)
        if (x.ndim != 1 or y.shape != x.shape or len(x) < 32
                or not np.isfinite(x).all() or not np.isfinite(y).all()
                or not np.all(np.diff(x) > 0)):
            raise ValueError('Nonfinite, unaligned or nonmonotonic channel data')
        axes.append((index, x))
        arrays.append(y)
    if axes[0][0] != axes[1][0] or not np.array_equal(axes[0][1], axes[1][1]):
        raise ValueError('Vibration/current do not share the same time axis')
    bearing_match, condition_match = BEARING_CODE.search(path.stem), CONDITION.search(path.stem)
    if not bearing_match or not condition_match:
        raise ValueError('Unrecognized measurement filename')
    specimen = bearing_match.group(1).upper()
    labels = load_labels(Path(labels_path))
    if specimen not in labels:
        raise ValueError('Specimen absent from explicit label manifest')
    time = axes[0][1]
    deltas = np.diff(time)
    effective_fs = (len(time)-1)/(time[-1]-time[0])
    metadata = {
        'kind': 'measured', 'source_file': path.name, 'bearing_id': specimen,
        'ground_truth': int(labels[specimen]), 'operating_condition': condition_match.group(1).upper(),
        'sha256': hashlib.sha256(path.read_bytes()).hexdigest(),
        'samples': len(time), 'shared_xindex': axes[0][0],
        'raster': channels[required[0]]['Raster'],
        'nominal_sample_rate_hz': 64000.0,
        'effective_sample_rate_hz': float(effective_fs),
        'time_start_s': float(time[0]), 'time_end_s': float(time[-1]),
        'time_step_min_s': float(deltas.min()), 'time_step_max_s': float(deltas.max()),
        'time_step_median_s': float(np.median(deltas)),
        'uniform_time_axis': bool(np.allclose(deltas, deltas.mean(), rtol=1e-5, atol=1e-12)),
        'units': {'vibration': _text(channels['vibration_1'].get('Unit', '')) or 'unverified source units',
                  'current': _text(channels['phase_current_1'].get('Unit', '')) or 'unverified source units'},
        'channel_names': list(channels), 'license': 'CC BY-NC 4.0',
        'source_url': 'https://groups.uni-paderborn.de/kat/BearingDataCenter/',
    }
    return MeasuredRecording(time, arrays[0], arrays[1], metadata)


def replay_window_fits(recording, start, samples=8192, sample_rate_hz=64000.0):
    """Check the same uniform-grid endpoint used by replay_window."""
    return start >= 0 and recording.time[0] + (start + samples - 1)/sample_rate_hz <= recording.time[-1]


def replay_window(recording, start=0, samples=8192, sample_rate_hz=64000.0):
    """Explicitly interpolate both channels onto one uniform grid for FFT.

    start is an index into the requested uniform grid measured from raw time[0].
    This display/feature preprocessing is disclosed in provenance, not hidden.
    """
    if (not isinstance(start, int) or start < 0 or not isinstance(samples, int) or samples < 32
            or not np.isfinite(sample_rate_hz) or sample_rate_hz <= 24000):
        raise ValueError('Invalid replay window or sample rate')
    time = recording.time[0] + (start + np.arange(samples))/sample_rate_hz
    if time[-1] > recording.time[-1]:
        raise ValueError('Replay window extends beyond recording')
    vib = np.interp(time, recording.time, recording.vibration)
    cur = np.interp(time, recording.time, recording.current)
    provenance = dict(recording.provenance, window_start_sample=start,
                      replay_sample_rate_hz=sample_rate_hz,
                      preprocessing='linear interpolation from shared recorded X timestamps to uniform grid')
    return analyze_signals(vib, cur, sample_rate_hz, provenance=provenance)


def audit(input_dir, output, labels_path=Path('bearing/paderborn_labels_official.csv')):
    files = sorted(Path(input_dir).rglob('*.mat'))
    if not files:
        raise ValueError('No actual MAT recordings found')
    records = [read_recording(path, labels_path).provenance for path in files]
    result = {'records': records, 'count': len(records),
              'bearing_ids': sorted({r['bearing_id'] for r in records}),
              'training_ready': False,
              'training_note': 'Use the unchanged trainer bearing-count/split gates; audit success alone never authorizes accuracy claims.'}
    Path(output).parent.mkdir(parents=True, exist_ok=True)
    Path(output).write_text(json.dumps(result, indent=2), encoding='utf-8')
    return result


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--input', type=Path, required=True)
    parser.add_argument('--output', type=Path, default=Path('build/bearing/recording_audit.json'))
    parser.add_argument('--labels', type=Path, default=Path('bearing/paderborn_labels_official.csv'))
    args = parser.parse_args()
    result = audit(args.input, args.output, args.labels)
    print(f"Audited {result['count']} files, specimens {result['bearing_ids']}; report {args.output}")
