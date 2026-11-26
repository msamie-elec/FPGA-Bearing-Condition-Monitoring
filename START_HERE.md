# FBCM5 engineering candidate — start here
Extract to a new directory (do not overwrite FBCM4). Copy your existing data/bearing/raw directory and baseline build/bearing/topology_search/bearing_model.json into the same relative locations. You can also reuse build/bearing/features_advanced.csv if unchanged. Raw data and generated builds are intentionally excluded.

PowerShell from project root:

    py -m pip install -r bearing/requirements.txt
    py scripts/check_ip.py
    py -m unittest discover -s tests -v
    py -m bearing.measured_features --input data/bearing/raw --output build/bearing/features_advanced.csv --advanced
    py -m bearing.optimise --features build/bearing/features_advanced.csv --baseline build/bearing/topology_search/bearing_model.json --output build/bearing/fbcm5_24 --feature-count 24
    py -m bearing.monitor

In WSL from project root (Icarus Verilog installed):

    bash scripts/test_ip.sh
    bash scripts/test_axi.sh
    bash scripts/test_dynamic.sh
    bash scripts/test_uart_top.sh
    bash scripts/test_uart_e2e.sh

Do not proceed to board programming if any regression fails. In Vivado Tcl console, source vivado/build_bearing.tcl using its full path. Inspect timing and DRC before generating bitstream. The project targets Arty A7-35T. Use the new bitstream, not the previous wrapper. Load the newly trained model in GUI, connect, program, compare Python and FPGA signed logits. Use measured recordings for diagnostic assessment, not virtual signals. See docs/FBCM5_STATUS.md for limitations and register additions. Older documents are historical.
