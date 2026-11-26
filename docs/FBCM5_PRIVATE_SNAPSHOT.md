# FBCM_5 hardware baseline — private GitHub snapshot

**Date:** 2026-11-26  
**Repository:** `msamie-elec/FPGA-Bearing-Condition-Monitoring`  
**Branch:** `backup/fbcm5-2026-11-26-hardware-baseline`  
**Source:** exact source/artifacts selected from the user-supplied FBCM_5 ZIP for backup; unchanged RTL and IP files.  

## Reported verification at this checkpoint

- Arty A7-35T bitstream generated and board configured successfully.
- RTL simulation: upstream IP integrity 9/9 blobs, 48 golden IP cases, AXI 4096-vector regression, three dynamic topology configurations, UART end-to-end 64-vector regression, and reset regression passed on the user's computer.
- Post-route setup WNS: +1.475 ns; hold WHS: +0.035 ns; target 100 MHz. Reported LUTs approximately 2460, DSP48s 12, RAMB18s 8.
- Reported Vivado on-chip power estimate: approximately 76 mW, **not measured power**.
- A GUI screenshot showed an individual Python-to-FPGA exact inference match, but **not** the complete 1,024-vector physical-board regression.
- Bearing classifier diagnostic generalisation is not yet accepted; model artefacts are for research/development and numerical demonstration. Do not represent them as production-qualified fault detection.

## Contents / reproduction

- RTL, AXI wrapper, UART integration, NPU import, verification testbenches, FPGA constraints, Vivado project generation scripts, GUI, Help figures, engineering reports and generated bitstream are saved.
- Saved training artefacts include the files present in the supplied archive. The exact trained model used in every previous screenshot cannot be inferred solely from this archive; check model IDs before claiming otherwise.
- Paderborn recording files and derived extracted CSV datasets are **not** included. Obtain data from https://mb.uni-paderborn.de/kat/forschung/bearing-datacenter/data-sets-and-download and respect the CC BY-NC 4.0 dataset terms.
- Trained weights produced using this data are kept in a **private** repository; rights and permissible public/commercial use remain to be clarified before changing repository visibility.
- `build/venv`, caches and temporary Vivado build outputs are omitted. Rebuild from the project scripts.
- `build/integrated/bearing.xpr` is preserved as an archival file; regenerate a portable Vivado project using the existing Tcl scripts as needed.

## Open work

1. Complete 1,024-vector physical board HIL regression and preserve the summary.
2. Implement GUI dual-color Python/FPGA logits and time-series comparison.
3. Add hardware/GUI indicators for FPGA configured, NPU weights programmed and UART activity with verified rather than inferred status.
4. Fix DPI/axis-label overlap and clipping in the GUI.
5. Document measured-data provenance and quantitatively validate bearing classification using bearing-ID-grouped holdouts.
6. Review model redistribution rights before public publication.

## SHA-256 checksum manifest

`FBCM_5_private_backup.zip`: `20dd9b483853f9fb2c18e93e9374f6d09022b8d199ea89d330133f290c930ff4`

| File | SHA-256 |
|---|---|
| `ip/neural_accelerator/rtl/npu_accelerator_ip.sv` | `0abf9d51c33e4816d9ab927c2b91bd2dce340290a6e312d7b360797bc2c3f6d5` |
| `ip/neural_accelerator/rtl/npu_scalable_core.sv` | `6515b5865c2b520f346f9f308fad28e5bc4a118eefaa7608960f3c94bb05e473` |
| `ip/neural_accelerator/rtl/npu_weight_bank.sv` | `d214ef430d878c53347ac9349a0d702ff323ca163844baffa0f077ee039da5c4` |
| `rtl/axi/bearing_axi_npu.sv` | `fad7ed1c227a468dcea0bd11cffd2b1ae301aea7fd9f8fde1404c93f901f9f23` |
| `rtl/top/bearing_top.sv` | `95a4e604c64456faa91abdd51eeb1fe1c10771ad7d20d68779e1800d008f360b` |
| `build/bearing/topology_search/bearing_model.json` | `883194c449f0e09cc6711c7d7462e11f1c921695baf12b8d5a01628cae7c6c88` |
| `build/integrated/bearing.runs/impl_1/bearing_top.bit` | `f9c9d9eefd0fc72a9ce2c4e9c3fae87de368ad278de190eb1aff43628e936c75` |
