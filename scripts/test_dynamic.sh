#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
mkdir -p build
iverilog -g2012 -s tb_bearing_dynamic -o build/dynamic.vvp ip/neural_accelerator/rtl/*.sv rtl/axi/bearing_axi_npu.sv tb/tb_bearing_dynamic.sv
vvp build/dynamic.vvp
