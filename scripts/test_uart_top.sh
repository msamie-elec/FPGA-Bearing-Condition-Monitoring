#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
python3 scripts/check_ip.py
mkdir -p build/uart
iverilog -g2012 -Wall -s tb_bearing_uart_top -o build/uart/test.vvp ip/neural_accelerator/rtl/*.sv rtl/axi/bearing_axi_npu.sv rtl/integration/*.sv rtl/top/bearing_top.sv tb/tb_bearing_uart_top.sv
vvp build/uart/test.vvp
