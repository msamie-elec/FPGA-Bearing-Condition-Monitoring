#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
python3 scripts/check_ip.py
python3 scripts/generate_axi_vectors.py
ip=ip/neural_accelerator/rtl
iverilog -g2012 -Wall -s tb_bearing_axi_npu -o build/axi/test.vvp "$ip/npu_weight_bank.sv" "$ip/npu_scalable_core.sv" "$ip/npu_accelerator_ip.sv" rtl/axi/bearing_axi_npu.sv tb/tb_bearing_axi_npu.sv
vvp build/axi/test.vvp
