#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
mkdir -p build/formal
sby -f -d build/formal/toolchain_smoke formal/toolchain_smoke.sby
