# Local engineering configuration

## Commands

Run from the repository root in PowerShell without a profile (`pwsh -NoProfile`):

```powershell
$python = './build/venv/Scripts/python.exe'
& $python scripts/engineer.py verify
& $python scripts/engineer.py integrity
& $python scripts/engineer.py rtl --backend wsl --distro Ubuntu-24.04
& $python scripts/engineer.py python
& $python scripts/engineer.py simulator
# Ensure Vivado is on PATH, or set VIVADO to your installed executable.
$env:VIVADO = (Get-Command vivado -ErrorAction Stop).Source
& $python scripts/engineer.py synth
# Only after a reviewed integrated project and constraints exist in build/:
& $python scripts/engineer.py implement --project build/integrated/bearing.xpr
```

`verify` runs manifest integrity, the unchanged original RTL shell regression, and all Python tests. No installations are performed by the runner. Commands fail on subprocess errors and preserve command, cwd and exit code in `build/logs/*.json`, with output in adjacent `.log` files. A simulation timeout is 120 seconds. Native Linux can use `python scripts/engineer.py verify --backend native` with dependencies installed. Executables resolve through PATH or uppercase environment overrides (`IVERILOG`, `VVP`, `WSL`, `VIVADO`). The selected Python interpreter runs the Python tests.

Timeout logs retain captured output and return 124. The Python timeout terminates the immediate child only; WSL/Vivado descendant cleanup is not guaranteed. If a run times out, inspect remaining processes before rerunning. The unchanged WSL test script additionally applies its own 120-second timeout to each simulation.

`synth` is an out-of-context smoke build of the imported accelerator for `xc7a35ticsg324-1L`, with a 10 ns reporting clock. It is not an integrated Arty implementation. `implement` requires an existing `.xpr` under root build/ and at least one XDC; it runs through routing and produces setup/hold, unconstrained-path, DRC, CDC and utilization reports. Merely completing the command is not a timing acceptance gate. Review constraints and all reports independently. An integrated project can reference external paths internally: the implementation owner must ensure every generated run directory stays within root build/. Neither command programs hardware or writes a bitstream. The implementation path is prepared but not end-to-end validated because no integrated project exists.

Do not invoke the imported packaging Tcl directly: it places generated files under the imported IP hierarchy. A future packaging adapter must stage an exact verified copy beneath root build/ before invoking it.

## Supported agent operation

This session exposes actual spawn, follow-up, message, interrupt, list and wait subagent tools, with four total simultaneous slots including the lead. Subagents share this filesystem; they do not imply separate worktrees. One independent read-only reviewer was activated during initialization. Other roles below are reusable assignment contracts, not running agents or an installed orchestration service. Use the lead plus at most three scoped workers and rotate roles. Do not create user-owned chats as an implicit worker mechanism.

The repository's AGENTS.md links this configuration. No undocumented TOML keys, model overrides or permission bypasses are installed. The observed session tools are authoritative for this run; future sessions must inspect their available capabilities. [OpenAI subagent documentation](https://learn.chatgpt.com/docs/agent-configuration/subagents) provides product guidance.

| Responsibility | Ownership and handoff |
|---|---|
| Lead FPGA engineering/integration | Interface contracts, integration plan and gate evidence; assign disjoint files and serialize merges. |
| Mechanical bearing modelling | `bearing/simulator.py` and model documentation; assumptions, units, deterministic seeds, defect-frequency checks; synthetic output remains uncalibrated. |
| DSP/signal processing | Feature extraction and DSP contracts; eight-feature ordering, sample rate, windowing and independent numerical references. |
| ML/quantisation | Training/export/model IO; bearing-level split, training-only scaling, INT8 saturation/logits/ties and held-out measured metrics. Coordinate shared files with DSP/GUI. |
| RTL/AXI development | New `rtl/axi`, `rtl/integration`, `rtl/top`; approved interfaces first, independent AW/W, WSTRB, stalls/reset, arbitration and model-load completeness. |
| Independent simulation/formal | Tests and future formal harnesses; freeze acceptance before RTL, independent scoreboards, reproducible seeds, proof assumptions/depth and counterexamples. Never edit protected tests to force passes. |
| Vivado implementation/timing | Build scripts and future constraints; synth/route evidence, 100 MHz setup/hold, unconstrained paths, DRC/CDC review. No unjustified exceptions. |
| GUI/HIL | Existing GUI and host transport; distinct measured replay, synthetic and manual modes, provenance and real hardware parity. Physical programming requires owner approval. |
| Independent engineering review | Read-only review of source diffs, test logs, constraints, provenance and limitations; separate agent from authors, report findings before integration. |

Every handoff records files changed, exact commands/exit codes, PASS/FAIL/NOT RUN gates and limitations. Project 3 and imported IP/manifest remain frozen. No push until the owner reviews the environment report. Do not run untrusted PR code on this personal machine.
