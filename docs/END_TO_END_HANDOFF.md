# End-to-end integration draft
Run from repository root. Existing AXI and imported IP unchanged.

- `python -m unittest discover -s tests -p 'test_*.py' -v`
- `bash scripts/test_uart_e2e.sh`: four full model loads, 16 independent golden vectors each, positive cycle count. RTL not executed in author environment.
- `python -m bearing.monitor`: three-mode GUI; select MAT recording or generate virtual signals, or edit features manually. Load model JSON, connect, program, compare. Synthetic amplitudes are not calibrated; edited features are hypothetical. No automatic classifier claims. GUI not visually tested.
- `vivado -mode batch -source vivado/build_bearing.tcl`: creates project and runs synthesis/implementation, reports timing, utilization, DRC and estimated power; no bitstream. Existing project directory may need moving aside before a fresh run. Check pin mapping against board revision first.
- `python -m bearing.measured_features --input data/bearing/raw --output build/bearing/features.csv` then `python -m bearing.train_export --features build/bearing/features.csv --output build/bearing/trained` only after obtaining sufficient independent specimens. Existing split gates unchanged.

Formal protocol proof, additional dataset acquisition, physical testing and GUI display validation remain pending. Existing formal script is only a toolchain smoke test. UART test uses accelerated baud divisor, not physical baud validation. No new raw data distributed.
