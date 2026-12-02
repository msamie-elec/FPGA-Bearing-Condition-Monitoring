# FPGA Bearing Condition Monitoring

**An interactive FPGA edge-AI engineering demonstrator for rolling-bearing condition monitoring, using a configurable INT8 neural-network accelerator on the Digilent Arty A7-35T (Artix-7).**

The project combines real-recording replay, a virtual motor/bearing stimulus, feature extraction, grouped model evaluation, Python fixed-point inference, an **AXI4-Lite + AXI4-Stream FPGA subsystem**, UART model programming, numerical parity checks, and a multi-page NiceGUI workstation. The FPGA performs inference; signal acquisition, FFT/feature processing, training, and rendering remain on the host.

> **Engineering status:** this is a research/portfolio demonstrator, **not a certified bearing diagnostic, safety shutdown system or trained product with accepted real-world performance**. The bundled 8→4→2 example is explicitly labelled `experimental_quality_not_accepted` in its model manifest. Hardware parity establishes numerical agreement, **not** diagnostic accuracy. Real Paderborn MAT data are **not distributed** here.

**Related FPGA projects:** [FPGA Configurable Neural Accelerator — reusable core IP](https://github.com/msamie-elec/FPGA-Configurable-Neural-Accelerator) · [FPGA Edge AI Inference Accelerator — related edge-AI engineering work](https://github.com/msamie-elec/FPGA-Edge-AI-Inference-Accelerator). The Edge AI repository is linked for context and **has not been modified** as part of this release.

## Workstation and experiments

![Approved illustrative main workstation layout — a schematic, not a live browser capture](docs/approved_workspace.png)

*Illustrative approved layout. Actual controls and graphics follow the source GUI; this picture is not a measured board or classifier result.*

The workstation opens directly in **Main workspace**. New visitors can then follow the project narrative in the order below; experienced users can return straight to the operational workspace.

| GUI tab | What you can explore |
|---|---|
| Main workspace | Operate the monitor, inspect the neural network, compare software and hardware inference and import/export observations. |
| Context & methodology | Understand the industrial problem, the motivation for reusable edge-AI hardware and the engineering development approach. |
| System overview | Follow the physical components, communication and data flow through the illustrated architecture; a worked example explains the signed-score decision rule and the distinction between hardware parity and diagnosis. |
| Data & modelling | Explore recordings, features, model training, quantisation and diagnostic evaluation. |
| FPGA & IP | Inspect the RTL/IP hierarchy, reference-board evidence and optional FPGA deployment and verification instructions. |
| Practical experiments | Follow guided investigations of the integrated system. |

There is no separate setup page: the launcher prepares the application before it opens, and optional hardware engineering instructions are in FPGA & IP.  The main workspace supports Run, Pause, Step and Reset; interactive neuron/synapse inspection; feature traces; Python (SIM) and FPGA (IMP) signed-logit comparisons; chart enlargement; recording playback; and CSV/ZIP export. Inference windows, classification outputs and waveform visualisations are tagged according to their origin (virtual, recording or manual).

## System architecture

```mermaid
flowchart LR
    A[Recorded or virtual signals] --> B[Host waveform windows + FFT<br/>model-compatible features]
    B --> C[Manifest-based normalisation<br/>signed INT8 quantisation]
    M[Manual features] --> C
    C --> D[Independent Python fixed-point reference]
    C --> E[USB UART · framed requests]
    E --> F[FPGA UART/AXI bridge]
    F --> G[AXI4-Lite<br/>model/config/status]
    F --> H[AXI4-Stream<br/>feature/result packets]
    G --> I[Reusable configurable INT8 NPU<br/>shared multipliers + BRAM]
    H --> I
    I --> J[Signed INT8 logits<br/>argmax + cycle count]
    J --> F
    D --> K[Numerical comparison + GUI]
    F --> K
```

### Hardware and software boundaries

| Layer | Implementation | Responsibility |
|---|---|---|
| GUI | NiceGUI 3.19 / Python | Interactive virtual/recorded/manual experiments, logit visualisation, model loading, plots and exports |
| DSP and ML preparation | Python / NumPy / SciPy / scikit-learn | Time windows, feature vectors, grouped training, fixed-point reference and model manifests |
| Transport | USB UART, 115200 baud | Host–Arty A7 configuration, commands and inference responses |
| FPGA interface | Custom AXI4-Lite and AXI4-Stream RTL | Register/control access and inference packet transport; not a MicroBlaze subsystem |
| Compute | Imported and locally integrated neural IP | Programmable MLP inference using signed INT8 weights/activations and INT32 accumulation |
| Reference hardware | Arty A7-35T / Vivado 2025.2.1 | 100 MHz FPGA target; actual setup/hold and DRC must be checked for **each** new build |

For register maps, framing, and resets see [AXI interface specification](docs/AXI_INTERFACE_SPEC.md) and [system architecture](docs/SYSTEM_ARCHITECTURE.md). The imported IP is protected by a [source integrity checker](scripts/check_ip.py); **this bearing integration contains locally verified revisions and is not asserted byte-identical to every upstream file**.

## Quick start: software workstation

Download **Code → Download ZIP** and extract the project anywhere. Install Python 3.13 if needed. On Windows double-click **START_GUI.bat**; on Linux run `bash START_GUI.sh` from the extracted folder. First launch creates a local virtual environment and installs dependencies (internet access needed unless already installed); later launches reuse it. The browser opens automatically at http://127.0.0.1:8080. Keep the launcher terminal open; Ctrl+C stops the server. No FPGA, Vivado or recordings are needed to explore the GUI. The bundled model fixture is required and checked by the launcher.

Manual alternative (from the project root): install `bearing/requirements.txt`, NiceGUI 3.19.0 and pytest in your Python environment, then run `python -m bearing.web_monitor`.

**Raw dataset:** download compatible recordings separately. For convenience, store them in `data/` **within the extracted repository**, which contains a README. No dataset directory needs to be configured before launching the GUI. You may also use recordings or feature data from other compatible sources and select recordings from any accessible directory using the Main workspace import control. The current Paderborn MAT reader expects its documented measurement schema, so unrelated sources may require conversion. Obtain Paderborn recordings separately from the [Paderborn Bearing Data Center](https://mb.uni-paderborn.de/kat/forschung/bearing-datacenter/data-sets-and-download). Review attribution and non-commercial-use terms and inspect channel units/rates before training. The repository does not contain raw MAT recordings.

## FPGA reference board and portability

The Digilent Arty A7-35T is the reference board. All FPGA utilisation, timing, power and clock-dependent performance metrics in the GUI are baseline guidance for this implementation only. Alternative boards/devices can be used with compatible firmware and host protocol, adapted clock/pin constraints, and fresh synthesis, implementation and validation in appropriate FPGA CAD tools. Do not reuse the reference metrics as results for a different target. See [2 December routed reports](docs/evidence/arty_a7_2026-12-02/README.md).

## FPGA build and test

Open **Vivado 2025.2.1 Tcl Console** from the project root:

```tcl
source vivado/create_bearing_project.tcl
launch_runs synth_1 -jobs 4
wait_on_run synth_1
launch_runs impl_1 -to_step write_bitstream -jobs 4
wait_on_run impl_1
open_run impl_1
report_timing_summary -report_unconstrained
report_drc
report_methodology
```

Review routed setup/hold, route completion, timing exclusions and all DRC warnings. The generated UART-compatible board bitstream belongs in `build/integrated/bearing.runs/impl_1/bearing_top.bit` and is **not** committed to GitHub. See [hardware instructions](docs/LOCAL_ENGINEERING.md), [verification plan](docs/VERIFICATION_PLAN.md) and the GUI **FPGA & IP** page.

For optional Python engineering tests, first activate the launcher environment (`.\.venv\Scripts\Activate.ps1` in PowerShell or `source .venv/bin/activate` on Linux), or use an independently prepared Python environment. Stop the GUI server before hardware tests to release the serial port. Run reproducible software and RTL checks:

```bash
python -m pytest -q
python scripts/check_ip.py
bash scripts/test_reliability.sh   # needs iverilog and vvp, e.g. WSL Ubuntu
```

Full Python-only system test (requires the workstation's bundled model fixture):

```bash
python -m scripts.test_gui_system
```

For real MAT + FPGA testing, supply the actual recordings directory and real serial port:

```powershell
python -m scripts.test_gui_system --hardware --port COM3 --data-root "data/" --require-recordings
```

**Important:** `--require-recordings` treats missing recordings as failures. The Python-only system test explicitly skips hardware and may skip recorded examples when no data are supplied. Do not report such skipped tests as passing physical tests.

## Engineering evidence (different execution environments)

| Evidence | Result | Qualification |
|---|---|---|
| Final release Python regression (2 Dec 2026) | **59 passed, 1 skipped, 8 subtests passed** | Python tests; no Vivado or physical FPGA execution in this run |
| FBCM_62 Python-only GUI system test | **13 PASS, 0 FAIL, 3 SKIP** | Hardware and two recorded-data classes omitted in this execution |
| FBCM_61 Python GUI experiment with supplied recordings | **15 PASS, 0 FAIL, 1 SKIP** | Hardware skipped; archived `docs/evidence/fbcm61/` |
| FBCM_61 physical end-to-end run | **16/16 reported by project owner** | Not independently rerun in this release; require original system logs for a new sign-off |
| Imported neural IP integrity | **6 exact upstream Git blobs + 3 verified local revisions** | [Integrity checker](scripts/check_ip.py); this is not full hardware equivalence |
| AXI/RTL simulation | Scripts and testbenches included | Re-run on WSL Linux/Vivado; Python test pass is not an HDL pass |
| Bearing classifier (bundled example) | Held-out balanced accuracy **0.706**, damaged recall **0.790**, false-alarm rate **0.379** | **Experimental quality not accepted**; not reliable diagnostic performance |

### Reference implementation results (2 December 2026)

| Routed Arty A7-35T metric | Result |
|---|---:|
| Worst setup / hold slack | +1.112 ns / +0.031 ns |
| Total negative setup / hold slack | 0 ns / 0 ns |
| LUTs / flip-flops | 2,635 / 1,604 |
| DSP blocks / RAMB18 | 8 / 8 |
| Routed nets / routing errors | 3,711 of 3,711 / 0 |
| DRC violations | 0 |
| Estimated on-chip power | 82 mW |

[Original reference reports (host metadata redacted)](docs/evidence/arty_a7_2026-12-02/README.md) were supplied by the project owner with a generated bitstream. External I/O delay warnings and a RAM advisory remain. These are board-specific reference results, not a new physical verification run or a power measurement.

Hardware runs in historical reports, Python-only tests, simulation and source-code review are separate forms of evidence. Archived earlier Vivado reports are historical and must not be represented as fresh routed sign-off. No physical power measurement or operational fault-detection reliability is claimed. See [release verification](docs/RELEASE_VERIFICATION.md).

## Repository map

```text
bearing/          NiceGUI workstation; simulator, signal/ML processing, model export, experiment analysis
rtl/              AXI4-Lite/AXI4-Stream controller, UART bridge, Arty top-level RTL
ip/               Protected accelerator RTL, manifest and local revision metadata
host/             Serial protocol and board interaction
vivado/           Reproducible project and engineering report scripts
constraints/      Arty A7-35T timing/pin constraints
tb/ + formal/     Self-checking RTL and bounded/formal-tool smoke tests
scripts/          Unit/HIL test runners, engineering tools and packaging checks
tests/            Python regression tests
docs/             Architecture, detailed interface, evidence and guides
data/             User-supplied recordings (ignored), with import instructions
build/            Generated implementation files (ignored), except bundled example JSON model
```

## Scope and licensing

**Project-owned source code and documentation are released under the [MIT License](LICENSE), copyright (c) 2026 Dr Mohammad Samie.** This includes the bearing integration and the included project-owned accelerator IP revisions to the extent the author holds the applicable rights. See the separate upstream [configurable neural accelerator](https://github.com/msamie-elec/FPGA-Configurable-Neural-Accelerator) for the origin of the reusable core. The related [FPGA Edge AI Inference Accelerator](https://github.com/msamie-elec/FPGA-Edge-AI-Inference-Accelerator) is a separate project and its repository is not modified by this release.

**External datasets are excluded from the MIT licence.** No raw Paderborn recordings are bundled. Paderborn's published dataset terms include **CC BY-NC 4.0**, and users must obtain and comply with the terms directly from the [university source](https://mb.uni-paderborn.de/kat/forschung/bearing-datacenter/data-sets-and-download). Other datasets may also be used, subject to their own licences, format and preprocessing compatibility. Third-party Vivado/AMD tooling, device libraries and third-party Python dependencies retain their own licensing terms. A locally supplied motor photograph without confirmed redistribution permission was excluded from this release.

**Portable repository structure:** keep source, models and outputs beneath the extracted folder; optional datasets go in `data/`. The GUI automatically locates its project resources relative to its own Python file and does not require your copy to be in any particular parent directory. For a fresh clone, the default directory name is `FPGA-Bearing-Condition-Monitoring`; both forms work.
