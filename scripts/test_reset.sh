#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
mkdir -p build/reset
iverilog -g2012 -Wall -s tb_bearing_reset -o build/reset/test.vvp ip/neural_accelerator/rtl/*.sv rtl/axi/bearing_axi_npu.sv rtl/integration/*.sv rtl/top/bearing_top.sv tb/tb_bearing_reset.sv
vvp build/reset/test.vvp
