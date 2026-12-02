# FBCM_62 — release verification and reproducibility

**Source revision:** FBCM_62 source with approved portable launcher, navigation and narrative System Overview, 2 December 2026. **Publishable scope:** educational/engineering portfolio reference application, not certified diagnosis. This document does not substitute for a Vivado sign-off package.

## GUI change

The `Developed by Dr Mohammad Samie` label has been removed from the top-right masthead and placed **below the main workstation's content**, horizontally centred, with subdued typography. It is shown on the main workstation page, not as a global credit appended to the setup/overview pages. The licence remains available from the GUI. The separate Project Setup page has been removed: launch and environment preparation are handled by the root launchers, and optional engineering instructions are on FPGA & IP. Context & methodology precedes System overview; the latter retains its illustrations with narrative explanations of components, communication, decision-making and the implemented scope.

The separate, redistribution-unconfirmed motor photograph is omitted; the included vector **representative test-rig schematic** is now used in the GUI and help pages.

## Source integrity and testing

| Check | Outcome | Status |
|---|---|---|
| `python scripts/check_ip.py` | `6 exact upstream Git blobs, 3 verified local revisions` | PASS |
| `python -m pytest -q --disable-warnings` | `59 passed, 1 skipped, 8 subtests passed` | PASS |
| `bash scripts/test_ip.sh` in this packaging environment | Icarus `iverilog` not installed | **BLOCKED**; not a failed HDL assertion |
| NiceGUI Linux wheel installation | Supplied wheel set, NiceGUI 3.19.0, Python 3.13.5 | Installed |
| NiceGUI server startup | Framework boot on alternate local test port (8091) | Start verified; rendered browser interaction not confirmed |
| Actual web UI browser click/zoom inspection | Browser sandbox blocks local URL | **Not confirmed** in this environment |
| Physical FPGA and recorded-data acceptance | No attached board/raw MAT recordings in current environment | **Not rerun** |

**Separately archived operator evidence:** `docs/evidence/fbcm62/system.log` records **13 PASS / 0 FAIL / 3 SKIP** in Python-only testing; model loading, virtual modes, controls, export and navigation passed, while physical hardware and recorded Healthy/Damaged classes were skipped. `docs/evidence/fbcm61/python_gui_summary.json` records **15 PASS / 0 FAIL / 1 SKIP** in a prior Python-only run with recordings. The user reported FBCM_61 physical **16/16** pass; its original full hardware log was not included in this FBCM_62 archive.

## Bundled classifier is not yet accepted

The supplied model at `build/bearing/topology_search/bearing_model.json` is 8→4→2, `model_status: experimental_quality_not_accepted`. Reported held-out balanced accuracy is 0.706, damaged recall 0.790 and false-alarm rate 0.379. **Do not present the model as validated industrial damage diagnosis.** Bearing-ID grouping and signal metadata must be preserved when evaluating any trained replacement. All score values output by the hardware are signed INT8 logits, **not probabilities**.

## Hardware boundaries

The computer handles real or virtual signal windows, DSP feature extraction and reference calculation. AXI4-Lite and AXI4-Stream are **internal FPGA interfaces**, joined to the host by the UART bridge. No on-board physical accelerometer/current ADC chain, DMA, MicroBlaze software control or physical board-power meter is claimed. Source top and prior evidence may be found in `rtl/top`, `docs/evidence`, and `vivado/`.

## Publishing rules

- Keep `ip/neural_accelerator/` and `ip/LOCAL_REVISION.json` unmodified; run the integrity checker after any release packaging change.
- Keep the bundled JSON example model even though generated `build/` outputs otherwise remain ignored.
- Do not distribute raw Paderborn MAT files or imply their licence permits commercial redistribution.
- Keep licensed/unverified third-party visual references out of the source package.
- Keep source images, verified reference documents, CI workflows, RTL, simulations and scripts together.
- For a future physical sign-off, attach exact Git SHA, bitstream hash, model hash, serial identity, routed timing/DRC/methodology and saved FPGA test summary.

## Related projects

- [Configurable Neural Accelerator — originating reusable IP](https://github.com/msamie-elec/FPGA-Configurable-Neural-Accelerator)
- [FPGA Edge AI Inference Accelerator — related edge-AI engineering project](https://github.com/msamie-elec/FPGA-Edge-AI-Inference-Accelerator) (**unchanged** by this release)

## GitHub portability and licensing patch
The extracted repository includes a `data/` directory for optional recordings, which can alternatively be selected from other local directories using the Main workspace. Displayed commands assume the terminal is already at the downloaded project root. Relative build and test commands are portable across checkout names. The new project `LICENSE` is MIT, but downloaded Paderborn recordings remain outside that licence; other recordings and input datasets retain their own licensing and parser constraints. This documentation update does not alter neural model parameters, HDL or timing evidence.

## Reference routed implementation

The [2 December 2026 Arty A7-35T evidence](evidence/arty_a7_2026-12-02/README.md) records positive setup/hold slack, complete routing and zero DRC violations. The power figure is estimated; external I/O timing warnings and a RAM advisory remain. The latest Python regression is a separate execution, not a repeat of Vivado or physical board testing.
