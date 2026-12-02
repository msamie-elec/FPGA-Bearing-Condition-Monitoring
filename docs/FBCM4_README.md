# FBCM_4 feature investigation patch

> **Historical development record:** preserved for engineering provenance; not the current release instructions. Use the [current README](../README.md) and GUI for the final application.
Apply over FBCM_3. No RTL or protected IP changes. Advanced bank has 24 features; compare 8, 16, 24 prefixes using the same reserved bearing IDs and development folds. The prefixes are fixed candidates, not learned feature selection. Envelope features are broadband Hilbert-envelope descriptors, not calibrated fault-frequency measurements. No bearing geometry or RPM assumptions. Models remain experimental. GUI dynamically rebuilds feature fields and NN diagram from model manifest; current AXI hardware still rejects unsupported topology. Do not program experimental models as accepted diagnostics.

PowerShell from project root:
```
py -m unittest discover -s tests -p "test_*.py" -v
py -m bearing.measured_features --input data/ --output build/bearing/features_advanced.csv --advanced
foreach ($n in 8,16,24) {
  py -m bearing.optimise --features build/bearing/features_advanced.csv --baseline build/bearing/topology_search/bearing_model.json --output "build/bearing/fbcm4_$n" --feature-count $n
  if ($LASTEXITCODE -ne 0) { break }
}
py -m bearing.monitor
```
Keep original baseline and raw files. Training may take considerable time. Reports include per-bearing and per-condition window accuracy; reserved bearings are not used for selection. No new independent test set or FPGA verification is claimed. Dynamic AXI and UART integration remain a separate engineering task.
