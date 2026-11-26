#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
python3 scripts/check_ip.py
ip=ip/neural_accelerator
mkdir -p build
python3 "$ip/host/reference_scalable.py" build
for tb in tb_npu_accelerator_ip tb_npu_corner_cases; do
  iverilog -g2012 -Wall -s "$tb" -o "build/$tb.vvp" "$ip/rtl/npu_weight_bank.sv" "$ip/rtl/npu_scalable_core.sv" "$ip/rtl/npu_accelerator_ip.sv" "$ip/tb/$tb.sv"
  timeout 120 vvp "build/$tb.vvp"
done
