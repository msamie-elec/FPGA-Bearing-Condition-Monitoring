#!/usr/bin/env bash
set -eu
cd -- "$(dirname -- "$0")"
exec python3.13 -m scripts.launch_gui
