# FBCM_3 development patch

> **Historical development record:** preserved for engineering provenance; not the current release instructions. Use the [current README](../README.md) and GUI for the final application.
Copy FBCM_2 to FBCM_3, preserving raw data and baseline model. Overlay this patch. Requires scikit-learn >=1.7 (sample_weight support). No RTL changes. Run from project root:

    py -m unittest discover -s tests -p "test_*.py" -v
    py -m bearing.optimise --features build/bearing/features.csv --baseline build/bearing/topology_search/bearing_model.json --output build/bearing/optimisation

Quick mode tested on supplied real feature table. Full search not executed here. Three stratified specimen-level development folds, baseline test specimens excluded. All exported models remain experimental; no independent acceptance claim. The GUI model reader now accepts variable topology, but AXI hardware remains fixed at 8-16-8-2 and rejects other models before programming. Feature redesign and RTL extension pending. Do not publish raw or derived dataset without licence review.
