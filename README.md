# FPGA Bearing Condition Monitoring

**Healthy-versus-damaged rolling bearing classification using measured vibration and motor-current signals, INT8 neural-network inference, and an Arty A7 FPGA deployment interface.**

This is a standalone **experimental condition-monitoring application**, separate from the generic [FPGA Configurable Neural Accelerator](https://github.com/msamie-elec/FPGA-Configurable-Neural-Accelerator). This repository holds the signal-processing, model-training, evaluation and application GUI. It does not duplicate the accelerator's RTL/Vivado design.

## Status and accuracy claims

The source-data processing and model-export pipeline is implemented and unit-tested with synthetic **software test fixtures**, but **no classifier trained and validated on original measured Paderborn recordings is included**. The example labels refer to physical test specimens, not fabricated physical measurements. Any model-generated "healthy"/"damaged" result requires measured recordings and held-out bearing-level evaluation.

## Source measurements

[Official Paderborn University Bearing Data Center](https://mb.uni-paderborn.de/kat/forschung/bearing-datacenter/data-sets-and-download): synchronously collected vibration and motor-current records from documented healthy and damaged bearing specimens.

The original recordings are third-party materials licensed **CC BY-NC 4.0**. Do not commit or redistribute raw data without checking their terms. Store privately under ignored `data/bearing/raw`. The repository includes `bearing/paderborn_labels_official.csv` as a specimen-label reference based on the university's published experiments; confirm metadata against the recordings.

## Signal-to-FPGA workflow

1. Acquire real records from the official source, inspect the actual channel structure, and validate the sample rate and units.
2. Produce eight numerical features per aligned window (vibration RMS, standard deviation, crest factor, excess kurtosis; current RMS, standard deviation, crest factor, 4–12 kHz spectral fraction).
3. Split *by physical bearing ID*, never by random windows, to prevent data leakage.
4. Train a small **8→16→8→2** MLP, quantise to FPGA signed INT8 weights/activations and INT32 biases, and evaluate held-out accuracy and false-alarm rates.
5. Load the exported trained parameters over UART using the standalone adapter `host/npu_serial.py` and `bearing/model_io.py`. The accelerator bitstream must already be running on a compatible Arty A7.
6. Display genuine labelled samples in `bearing/gui.py`; edited values are shown as hypothetical, not as physically measured cases.

## Reproduce locally (Windows PowerShell)

```powershell
py -m pip install -r bearing/requirements.txt
py -m pip install "pyserial>=3.5,<4"
py -m unittest discover -s tests -p "test_bearing*.py" -v
```

Once real raw Paderborn MATLAB recordings are stored under `data/bearing/raw/`, run:

```powershell
py -m bearing.convert_mat --input data/bearing/raw --labels bearing/paderborn_labels_official.csv --output build/bearing/features.csv
py -m bearing.train_export --features build/bearing/features.csv --output build/bearing/trained
py -m bearing.gui
```

**Important:** `bearing/convert_mat.py` has not yet been checked against original Paderborn MAT files. It rejects unexpected structures; verify signal names/units with one source file before processing a large dataset.

See [documentation](docs/BEARING_APPLICATION.md) for the validation and experimental protocol.

## Separation of concerns

- **This repository:** experimental data handling, feature extraction, training, quantisation, held-out evaluation, bearing demonstration GUI.
- **Companion accelerator repository:** RTL, eight parallel INT8 MAC lanes, BRAM/DSP implementation, fixed-point arithmetic, UART controller, Vivado builds, hardware cycle/throughput benchmarks.

A bearing classifier can only be described as genuinely trained and validated after its original measurement files and test evidence are available.


## Licensing and related FPGA project

The project-owned software and documentation are available under the [MIT licence](LICENSE). The third-party [Paderborn University bearing recordings](https://mb.uni-paderborn.de/kat/forschung/bearing-datacenter/data-sets-and-download) are **not** covered by that licence: obtain them separately and follow their own terms (published as CC BY-NC 4.0). Other compatible datasets can be used subject to their own licences and input-format requirements.

This application demonstrates a bearing-monitoring use case for a configurable neural-network FPGA accelerator. See also the related [FPGA Edge AI Inference Accelerator](https://github.com/msamie-elec/FPGA-Edge-AI-Inference-Accelerator). That separate repository has not been changed.

For a downloaded GitHub ZIP, open a terminal in the extracted `FPGA-Bearing-Condition-Monitoring-main/` folder. Use repository-relative paths rather than paths from the developer's machine.
