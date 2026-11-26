# Measured data validation — 2026-11-26
Baseline: user-supplied 1.zip, interrupted Codex workspace. All 160 MAT recordings from K001 and KA04 passed bearing.measured audit. Both channels share XIndex 2; timestamps strictly increasing but nonuniform in every recording. Effective rates 63999.7395–65683.6475 Hz; nominal 64000 Hz is an existing assumption, not independently calibrated. Source units absent in all selected channel metadata. The supplied specimen PDFs identify 6203 deep groove bearings, eight balls of diameter 6.75 mm, contact angle 0 degrees; pitch diameters K001 29.05 mm and KA04 28.55 mm. Geometry alone does not calibrate amplitudes or current response.

New exporter uses the same linear interpolation onto a 64 kHz grid as replay_window, unlike legacy convert_mat which assumes uniform samples. Use `python -m bearing.measured_features --input data/bearing/raw --output build/bearing/features.csv`. 8192 samples, nonoverlapping windows, 4960 rows (2480 per specimen, 620 per specimen/condition). SHA256 and window metadata retained. Interpolation is an explicit preprocessing choice; spectral sensitivity to timestamp irregularity remains to be evaluated. No raw or derived data redistributed.

Median vibration RMS by condition (unverified source units):

| Condition | K001 | KA04 |
|---|---:|---:|
| N09_M07_F10 | .349542 | .216747 |
| N15_M01_F10 | .380043 | .543856 |
| N15_M07_F04 | .363476 | .429857 |
| N15_M07_F10 | .353843 | .477229 |

Two specimens cannot satisfy existing trainer gate (>=8 total, >=3 per class). No real-data classifier trained; no accuracy claim. Do not use synthetic fixture accuracy as measured evidence. AXI, GUI integration and Vivado not changed. Apply only the three files in this patch; preserve local Codex changes and protected IP. Run `python -m unittest discover -s tests -p 'test*.py'` after integration.
