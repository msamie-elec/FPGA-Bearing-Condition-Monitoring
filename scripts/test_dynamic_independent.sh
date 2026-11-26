#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
python3 scripts/check_ip.py
python3 scripts/generate_dynamic_independent.py
iverilog -g2012 -Wall -s tb_dynamic_independent -o build/dynamic_independent/test.vvp ip/neural_accelerator/rtl/*.sv rtl/axi/bearing_axi_npu.sv tb/tb_dynamic_independent.sv
timeout 180 vvp build/dynamic_independent/test.vvp
