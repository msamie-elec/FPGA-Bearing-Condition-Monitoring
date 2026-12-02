#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
mkdir -p build/config_tracking
iverilog -g2012 -Wall -s tb_config_tracking -o build/config_tracking/test.vvp ip/neural_accelerator/rtl/*.sv rtl/axi/bearing_axi_npu.sv tb/tb_config_tracking.sv
vvp build/config_tracking/test.vvp
