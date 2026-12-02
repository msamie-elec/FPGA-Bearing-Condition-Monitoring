#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
mkdir -p build/reset
iverilog -g2012 -Wall -s tb_npu_reset_recovery -o build/reset/recovery.vvp ip/neural_accelerator/rtl/*.sv tb/tb_npu_reset_recovery.sv
vvp build/reset/recovery.vvp
