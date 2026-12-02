#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
for test in reset ip reset_recovery config_tracking axi dynamic dynamic_independent uart_top uart_e2e; do
  bash "scripts/test_${test}.sh"
done
