# Measured bearing topology search
Keep the existing fixed-topology deployment unchanged. Search exports are experimental and must not be programmed through the current AXI wrapper unless compatible and independently verified.
Download additional official Paderborn specimens into data/bearing/raw, retaining K001 and KA04. Suggested minimum additional set: K002–K006, KA15, KA16, KA22, KA30, KI04, KI14 (check official label manifest). Prefer all 32 specimens for a stronger evaluation. Keep raw data out of Git.

From repository root:

```
py -m bearing.measured_features --input data/bearing/raw --output build/bearing/features.csv
py -m bearing.train_export --features build/bearing/features.csv --output build/bearing/topology_search --search-topology
```

Seven architectures, two regularisation settings, three shifts. Train-only calibration, disjoint bearing IDs, validation-only selection. Choose smallest MAC count meeting validation thresholds (balanced accuracy and damaged recall >= 75%, false alarm <= 25%); otherwise select experimental candidate by balanced accuracy. Test only selected candidate. Metrics are window-level, not independent specimen-level estimates. Thresholds are provisional engineering criteria, not safety certification. The existing default training command remains fixed topology. Share the resulting JSON for review; do not deploy experimental models yet.
