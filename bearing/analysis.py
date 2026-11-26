"""Laptop-only signal analysis shared by replay, simulator and GUI modes."""
from dataclasses import asdict, dataclass

import numpy as np

from .features import FEATURE_NAMES, extract_features
from .simulator import BearingConfig, frequencies, generate


def amplitude_spectrum(signal, sample_rate_hz):
    """Return Hz and single-sided Hann-window amplitude (source units).

    Remove the mean, apply a symmetric Hann window, and correct its coherent
    gain. This is an amplitude display, not a calibrated power spectral density.
    """
    x = np.asarray(signal, dtype=float)
    if (x.ndim != 1 or x.size < 32 or not np.isfinite(x).all()
            or not np.isfinite(sample_rate_hz) or sample_rate_hz <= 0):
        raise ValueError("Finite 1D samples and positive sample rate required")
    window = np.hanning(x.size)
    amplitude = np.abs(np.fft.rfft((x - x.mean()) * window)) / window.sum()
    amplitude[1:] *= 2
    if x.size % 2 == 0:
        amplitude[-1] /= 2
    return np.fft.rfftfreq(x.size, 1.0/sample_rate_hz), amplitude


@dataclass(frozen=True)
class SignalAnalysis:
    time: np.ndarray
    vibration: np.ndarray
    current: np.ndarray
    frequency_hz: np.ndarray
    vibration_amplitude: np.ndarray
    current_amplitude: np.ndarray
    features: np.ndarray
    sample_rate_hz: float
    provenance: dict

    def feature_dict(self):
        return dict(zip(FEATURE_NAMES, map(float, self.features)))


def analyze_signals(vibration, current, sample_rate_hz, *, provenance):
    vib = np.asarray(vibration, dtype=float)
    cur = np.asarray(current, dtype=float)
    if vib.ndim != 1 or cur.ndim != 1 or vib.shape != cur.shape:
        raise ValueError("Aligned one-dimensional vibration/current arrays required")
    features = extract_features(vib, cur, sample_rate_hz)
    hz, vib_amp = amplitude_spectrum(vib, sample_rate_hz)
    _, cur_amp = amplitude_spectrum(cur, sample_rate_hz)
    return SignalAnalysis(np.arange(len(vib))/sample_rate_hz, vib.copy(), cur.copy(),
                          hz, vib_amp, cur_amp, features, float(sample_rate_hz), dict(provenance))


def analyze_simulation(config=BearingConfig()):
    _, vibration, current = generate(config)
    return analyze_signals(vibration, current, config.sample_rate, provenance={
        "kind": "synthetic", "source": "uncalibrated mathematical bearing simulator",
        "condition": config.condition, "ground_truth": None,
        "units": {"vibration": "arbitrary", "current": "arbitrary"},
        "configuration": asdict(config), "characteristic_frequencies_hz": frequencies(config),
        "warning": "Configured condition is a stimulus label, not measured damage or diagnostic accuracy.",
    })
