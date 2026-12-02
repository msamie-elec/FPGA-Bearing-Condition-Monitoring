# Laptop bearing stimulus and DSP

`bearing/simulator.py` generates repeatable vibration/current pairs. `bearing/analysis.py` provides the shared time series, Hann amplitude spectra, eight features and provenance for the GUI. They execute on the laptop in Version 1. They are engineering stimuli, not a calibrated physical model or evidence of measured diagnostic accuracy.

## Inputs and model assumptions

The configuration exposes healthy, outer-race, inner-race, rolling-element (`ball`) and cage conditions, 600–3600 rpm, dimensionless load 0.1–2, severity 0–1 and additive Gaussian noise 0–1. A seed determines both noise streams. Geometry, contact angle, electrical fundamental, vibration resonance and damping are explicit. Invalid/nonfinite values, fractional element counts and impact frequencies above Nyquist are rejected before allocation.

Let rotation frequency be `fr=rpm/60`, rolling-element count `N`, diameter/pitch ratio `r`, contact angle `a`, and `q=r*cos(a)`. The characteristic stimulus frequencies are:

| Condition | Frequency |
|---|---|
| Outer race | `N*fr*(1-q)/2` |
| Inner race | `N*fr*(1+q)/2` |
| Ball spin | `fr*(1-q*q)/(2*r)` |
| Cage | `fr*(1-q)/2` |

These ideal kinematic formulas assume no slip and fixed geometry/speed. A damped 3 kHz sinusoid repeats at the selected frequency. Inner-race pulses have shaft-rate amplitude modulation to illustrate load-zone variation. The optional ball impact multiplier 1 or 2 explicitly distinguishes ball spin from a possible two-contact repetition; neither is asserted to match a particular real bearing. Cage damage is an illustrative periodic excitation, not a validated cage failure model. Geometry defaults are assumptions and do not silently claim to reproduce the measured Paderborn bearing geometry.

The motor current contains an adjustable 50 Hz default electrical carrier, dimensionless defect-rate amplitude modulation, and an illustrative damped 6 kHz component. It does not model an inverter, motor pole count/slip, mechanical torque transfer, electrical dynamics, saturation or a calibrated sensor. It therefore must not be used to assert current-sideband amplitudes, physical currents, fault detectability or real machine accuracy. Real external-bearing current signatures depend on transmission through the drivetrain; see the [original Paderborn experiment paper](https://mb.uni-paderborn.de/fileadmin-mb/kat/PDF/Veroeffentlichungen/20160703_PHME16_CM_bearing.pdf).

All amplitudes use arbitrary units. Load is a gain knob, not newtons or Nm; severity is not measured damage size or remaining useful life. A configured fault is a synthetic scenario label, not ground truth from a physical specimen. The analysis provenance retains `kind=synthetic`, the exact seed/configuration, and `ground_truth=null`.

## DSP contract

Vibration and current arrays must be aligned, finite and one-dimensional. Analysis returns the existing authoritative feature order: vibration RMS, standard deviation, crest factor, excess kurtosis; current RMS, standard deviation, crest factor, and 4–12 kHz power fraction. No feature definition is duplicated or altered. Model preprocessing and INT8 conversion use the model manifest through `bearing/model_io.py`.

Display spectra remove the mean and use a symmetric Hann window, coherent-gain normalization and one-sided amplitude scaling. The plotted ordinate is amplitude in source units, not PSD. Spectrum resolution is `sample_rate/sample_count`. The feature extractor's existing 4–12 kHz ratio intentionally retains its original independent definition. Waveforms, spectra and features alone do not imply a classification; a loaded model is required for predictions.

## Validation

Original simulator tests remain unchanged. New `tests/test_bearing_analysis.py` checks sinusoid frequency/amplitude, all five modes, exact seed replay, speed scaling, noise-free load scaling, zero-severity equivalence, finite features/provenance and invalid parameter rejection. Test results are recorded in the development verification report. Measured-data validation is separate in `MEASURED_DATA_REPORT.md`.
