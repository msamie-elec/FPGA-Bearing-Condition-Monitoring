# Local FPGA engineering environment report

Date: 2026-11-26 (Europe/London). Scope: initialization only; no new RTL, physical programming, release, commit or push.

## Repository and protection status

- Working directory: `C:\Mohammad\Electronics\FPGA\Projects\FPGA-Bearing-Condition-Monitoring\FBCM_1`.
- Cloned directly into the initially empty directory, without a nested repository.
- Origin (fetch/push): `https://github.com/msamie-elec/FPGA-Bearing-Condition-Monitoring`.
- Active branch: `agent-ip-foundation`, tracking `origin/agent-ip-foundation`.
- Latest fetched commit: `41521192a48f541fd7ec7f98445f5ce8181887be`, “Add synthetic bearing stimulus model and HIL development contract”, 2026-11-26 13:10:22 UTC.
- Read before engineering work: AGENTS.md, README.md, docs/AGENT_WORKFLOW.md, docs/HIL_PLAN.md.
- Project 3 was not opened for modification. All nine imported blobs and their manifest retain exact committed bytes; `git diff --exit-code -- ip` returns 0. No tests or acceptance criteria changed.
- Initialization adds `.gitattributes`, `scripts/engineer.py`, `scripts/vivado_engineering.tcl`, this report and `docs/LOCAL_ENGINEERING.md`; AGENTS.md links the local workflow. Changes are uncommitted for owner review.

The user's global `core.autocrlf=true` converted imported files to CRLF on initial clone. The first integrity check failed (exit 1). Each imported file was restored from `git show HEAD:<path>` only after verifying its blob hash against the existing manifest. The manifest itself was restored from HEAD. `.gitattributes` now preserves `ip/**` bytes and requires LF shell scripts. The original shell script's LF checkout was restored without changing its Git content. This repairs checkout transport, not protected IP logic.

## Discovered tools

Paths below were inspected on this machine, not assumed. Absence means not found in the inspected PATH/installations, not a full forensic scan of every drive. Windows installation roots, installed Python environments, AMD tool directories, and both Ubuntu distributions were inspected.

| Tool | Version / status | Executable or location |
|---|---|---|
| Windows Git | 2.51.2.windows.1 | `C:\Program Files\Git\cmd\git.exe` |
| GitHub CLI | Not found on Windows PATH or either WSL PATH | Optional; Git clone works without it |
| Vivado | 2025.2.1, SW build 6403652; successfully executed synthesis | `C:\AMDDesignTools\2025.2.1\Vivado\bin\vivado.bat` |
| xvlog / xelab / xsim | Each reports Vivado Simulator 2025.2.1 | Same Vivado `bin` directory, corresponding `.bat` files |
| Vivado Tcl | 8.6.13, executed by Vivado probe | Embedded in Vivado; standalone Tcl also found at `C:\Program Files\Git\mingw64\bin\tclsh.exe` and Conda `Library\bin\tclsh.exe` (standalone versions not queried) |
| Python selected | 3.12.10 | `C:\Programs\Python3_12_10\python.exe`; local environment `build\venv\Scripts\python.exe` |
| pip selected | 25.0.1 | `build\venv\Lib\site-packages\pip`; invoke local Python `-m pip` |
| NumPy | 2.5.5 | `build\venv\Lib\site-packages\numpy` |
| SciPy | 1.18.1 | `build\venv\Lib\site-packages\scipy` |
| scikit-learn | 1.9.1 | `build\venv\Lib\site-packages\sklearn` |
| pyserial | 3.5 | `build\venv\Lib\site-packages\serial` |
| WSL | 2.6.1.0; kernel 6.6.87.2-1 | `C:\Windows\System32\wsl.exe` |
| WSL Ubuntu | Default distro reports Ubuntu 26.04.1 LTS; Python 3.14.4 | `/usr/bin/python3`, `/usr/bin/git`; HDL tools/pip/make/Tcl not found on PATH |
| WSL Ubuntu-24.04 | Working RTL backend; Python 3.12.3; Git 2.43.0 | `/usr/bin/python3`, `/usr/bin/git` |
| WSL Icarus / vvp | 12.0 stable; regression passes | Ubuntu-24.04 `/usr/bin/iverilog`, `/usr/bin/vvp` |
| Windows Icarus | 12.0 development (`s20150603-1539-g2693dd32b`); compilation crashed in sandbox | `C:\Programs\iverilog\bin\iverilog.exe`, sibling `vvp.exe`; use WSL backend |
| GNU Make | 4.2.1 executed | `C:\AMDDesignTools\2025.2.1\Vitis\gnuwin\bin\make.exe`; also found in Vivado `gnuwin\bin` and Model_Composer `mingw64\bin` |
| Z3 | 5.1.0, version executable works | `C:\Programs\Anaconda\miniconda3\bin\z3.exe`; existing Python `z3-solver` 5.1.0.0 in Conda base |
| Verilator / Yosys / SymbiYosys | Not found in inspected Windows/WSL environments | Installation pending approval |
| Other formal solvers | Boolector, CVC5, Yices not found on either WSL PATH | No proof toolchain validated |
| cocotb | Not found in inspected selected/base/Conda environments | Optional future local installation |

Other existing Python installations were detected under `C:\Programs\Python_3_11_9`, `Python_3_13_2`, `Anaconda\miniconda3`, its `envs\conda_venv`, and Spyder runtime directories. Base Conda already has NumPy 2.5.5 and pyserial 3.5; the inspected Conda environment has NumPy 2.3.4 but lacks SciPy/scikit-learn. These environments were not changed. The user explicitly approved downloading local dependencies; installation into ignored `build/venv` succeeded (exit 0). Resolved dependency versions are saved in `build/environment/requirements-resolved.txt`; install details are in `pip_install.log` there. No system-wide packages or administrator changes were made.

## Device support and synthesis

Actual Vivado Tcl `get_parts -quiet` queries returned both `xc7a35ticsg324-1L` (the existing imported packaging target) and `xc7a35tcsg324-1`. Probe exited 0; evidence: `build/environment/vivado_probe.log`. This confirms installed device support; board preset files, cable drivers and physical hardware remain untested.

Out-of-context synthesis of the unchanged accelerator completed, exit 0, and wrote `build/vivado/synth/npu_ooc.dcp`. Resource report: 970 LUTs, 770 registers, 4 BRAM tiles, 12 DSPs. At a 10 ns reporting clock, synthesized estimates are WNS 3.126 ns and WHS 0.279 ns. These are **not post-route timing closure**. There are 356 inputs without input delays, 70 outputs without output delays, no OOC clock source location, and incomplete connectivity DRC coverage. DRC reports 25 warnings: one missing CFGBVS/CONFIG_VOLTAGE and 24 DSP input-pipelining warnings. No constraints or IP were changed to suppress warnings. See `build/vivado/synth/{timing,utilization,drc}.rpt` and `build/logs/synth.json`.

## Verification commands and results

Commands run from the repository root. `$python` below means `./build/venv/Scripts/python.exe`. The wrapper records exact expanded commands and per-process exits in `build/logs/*.json`.

| Activity | Exact command / invocation | Result | Exit |
|---|---|---|---|
| Imported integrity | `python scripts/check_ip.py` (also repeated through wrapper) | PASS: 9 upstream blobs | 0 |
| Original RTL + corner tests | `wsl -d Ubuntu-24.04 --cd /mnt/c/Mohammad/Electronics/FPGA/Projects/FPGA-Bearing-Condition-Monitoring/FBCM_1 --exec bash scripts/test_ip.sh` | PASS: 48 golden cases, widths 4/8/32, maximum 104 neurons; signed/ties/invalid config/busy-write/reset | 0 |
| Complete reusable baseline | `& $python scripts/engineer.py verify` | PASS: integrity, WSL RTL, all 12 Python tests; zero skips | 0 |
| Bearing application tests | `& $python scripts/engineer.py python` → `python -m unittest discover -s tests -p test*.py -v` | PASS: 8 application tests plus 4 simulator tests; zero skips | 0 |
| Mathematical bearing simulator | `& $python scripts/engineer.py simulator` → `python -m unittest discover -s tests -p test_bearing_simulator.py -v` | PASS: 4 tests | 0 |
| Vivado part/version probe | `vivado.bat -mode batch -source build/environment/probe_vivado.tcl -log build/environment/vivado_probe.log -journal build/environment/vivado_probe.jou` using discovered full executable path | PASS | 0 |
| Simulator executable checks | Discovered `xvlog.bat -version`, `xelab.bat -version`, `xsim.bat -version` | PASS: each launches; functional XSim regression NOT RUN | 0 |
| OOC synthesis | Set `VIVADO` to discovered path, then `& $python scripts/engineer.py synth` | PASS: synthesis smoke only, warnings retained | 0 |
| Integrated implementation / timing / CDC | Prepared `implement --project ...` command; integrated project absent | NOT RUN | — |
| Formal / AXI protocol verification | No harness or AXI RTL exists | NOT RUN | — |
| Physical HIL / board parity | Explicitly outside authorization | NOT RUN | — |

The Python training test uses synthetic fixtures; its printed perfect accuracy and “Measured test examples” filename are not evidence of measured bearing diagnostic accuracy. Mathematical simulator tests establish current software behavior, not physical calibration.

### Environmental failures and resolutions

1. Initial clone failed in sandbox (`getaddrinfo() thread failed`, exit 1); approved network execution cloned successfully, exit 0.
2. PowerShell profile attempted a failing Conda startup. All subsequent commands used no profile; no global profile edits.
3. Initial imported integrity failed due to CRLF (exit 1); exact committed bytes restored and checkout policy added, final PASS.
4. Initial shell regression failed on CRLF `pipefail` (exit 1); original LF checkout restored, final PASS.
5. WSL inventory initially denied sandbox access (exit 1); approved execution works. Vivado sandbox launch also failed (exit 1); approved process execution works. No automatic approval rejection blocked completion.
6. Native Windows Icarus compilation returned 3221225477 (`0xC0000005`) under sandbox. Cause beyond that environment was not diagnosed; no claim that all native installations are broken. WSL Icarus passes and is the configured default. Failure metadata remains in `build/logs/tb_npu_accelerator_ip_compile.json`.
7. A sandbox Python run initially hit temporary-directory permissions (exit 1, three errors). The runner now redirects TMP/TEMP/TMPDIR to root `build/tmp`; repeated full Python suite passes inside the sandbox, exit 0. Python bytecode goes to `build/pycache`.
8. Official manual-fetch helper hit sandbox DNS failure (exit 1); official subagent documentation was read through the web tool instead.

## Agent capability and configuration

Actual session tools support spawn/follow-up/message/wait/list/interrupt with four total concurrent agents including the lead. A separate read-only engineering reviewer was activated and reviewed baseline evidence and constraints; no other specialist agents were activated. Shared filesystem means disjoint ownership is necessary; independent reasoning does not imply worktree isolation. The repository-local configuration in `docs/LOCAL_ENGINEERING.md` covers all nine requested responsibilities and is linked from AGENTS.md. It uses supported instructions and commands, not an invented orchestration service or unverified config keys.

Final independent review found no blocking issues and verified the successful result metadata. Its timeout-log observation was addressed by retaining captured output; the documented limitation remains that a subprocess timeout does not guarantee cleanup of all descendant processes. The implementation command's missing-project guard was exercised and rejected the request before launching Vivado; this is not an implementation run.

## Missing tools, blockers and readiness

- Ready for AXI interface-contract design and subsequent test-first wrapper work: original IP regressions, Python tests and a Vivado synthesis smoke test pass. Substantial RTL development has not started.
- Ready for software bearing-model integration with deterministic synthetic stimuli, subject to the existing HIL contract; model calibration and measured-data validation remain open.
- Before formal gates, request approval for a WSL Ubuntu-24.04 toolchain installation: Verilator, Yosys, SymbiYosys, make, Tcl and a compatible solver such as Z3. Select mutually compatible versions and validate them with a real harness. Existing Windows Z3 does not by itself establish a working WSL formal flow.
- GitHub CLI is optional; install only if its workflows are needed. cocotb is optional for future protocol testing and can be isolated under build/. No installation of these tools was attempted.
- Integrated top, AXI wrappers, independent AXI tests/properties, reviewed board XDC and post-route timing/DRC/CDC evidence are absent. The prepared implementation runner cannot be exercised until those exist.
- Original measured Paderborn recordings, verified MAT channel mapping, calibrated mechanical model, held-out measured evaluation and genuine FPGA parity are pending. No physical hardware was programmed.
- Owner review of this report is required before any push. Generated logs, environments and synthesis outputs remain ignored beneath root build/; report and reusable source/configuration changes remain local and uncommitted.
