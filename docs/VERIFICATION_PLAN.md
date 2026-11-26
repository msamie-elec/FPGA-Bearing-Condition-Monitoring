# Independent verification plan

Protocol acceptance baseline frozen before new RTL implementation on 2026-11-26. The verification specialist is independent of the RTL author. Existing imported tests and source manifest remain unchanged. Interface-specific transactions follow `AXI_INTERFACE_SPEC.md` once published; this plan does not relax that contract.

## Required acceptance gates

| Gate | Acceptance evidence |
|---|---|
| G0 Protected baseline | Exact nine-blob manifest check, unchanged original 48-vector RTL regression and corner cases, original bearing Python tests; zero unexplained skips. |
| G1 AXI4-Lite protocol | AW before W, W before AW and simultaneous arrival; independent channel stalls; exactly one B per joined transaction; exactly one R per accepted AR; B/R payload stability until accepted; byte write strobes including zero strobe; bad/misaligned address responses; reset aborts partial transactions. |
| G2 Model/control safety | Incomplete or invalid configuration cannot infer; each required model entry must be programmed; duplicate writes cannot fake completeness; unsafe programming/configuration during active inference rejected; control/stream arbitration deterministic; result signedness, saturation, feature order and lowest-index tie behavior retained. |
| G3 AXI4-Stream protocol | Exact packet format and TLAST; valid input acceptance only on handshake; no drop/duplication/reordering of accepted valid requests; stable output while stalled; early/late TLAST detected; malformed packet recovery; reset aborts pending requests as documented. |
| G4 Numerical randomized regression | At least 4096 valid inferences across independently generated models/features with deterministic random seeds and exact signed logits/class scoreboarding; no synthetic accuracy claim. Directed arithmetic boundary/tie cases supplement randomized coverage. |
| G5 Formal | An actual small unbounded proof validates the toolchain. Practical wrapper protocol safety properties are checked separately; report top, assumptions, engine, depth and whether bounded or unbounded. No liveness claim under indefinitely stalled peers. |
| G6 UART end-to-end | Serial command framing, AXI read/write transaction responses, feature submission and result retrieval against an independent expected model; malformed command/error handling and reset. |
| G7 GUI/software | Software-only three-mode behavior, provenance labeling, distinct Python/FPGA results, and separate inference-cycle/host-round-trip timing. Physical FPGA results never synthesized by the GUI. |
| G8 Implementation | Synthesis/route complete for Arty A7-35T at 100 MHz; inspect setup/hold, unconstrained paths, utilization, DRC and CDC; no unsupported timing exceptions. Bitstream only after documented gates. |
| G9 Hardware | NOT RUN until separately authorized: physical programming, signed-logit parity, inference latency and multi-thousand-case hardware campaign. |

## Stimulus and checker independence

The new scoreboard computes fixed-point integer arithmetic from model parameters instead of using DUT internal state or reproducing the RTL state machine. It observes only public handshakes/register outputs. Testbench traffic randomizes AW/W order, response readiness and stream gaps. Counters distinguish submitted, accepted and returned transactions. Expected output is queued at request acceptance, not at response generation.

Model values and input vectors are reproducible from recorded Python random seeds. Signed values include -128, 127, zero and ties. Original accelerator regressions remain separate to detect wrapper-independent regressions. Testbenches fail through `$fatal` and have watchdogs. All generated vectors, simulator images, waveforms, reports and temporary files belong in ignored root `build/`.

## Reset, malformed traffic and limits

Reset assertions are directed at partial AW/W, outstanding responses, partial input frames, active inference and stalled output. Transactions intentionally aborted by reset are removed from the scoreboard according to the interface contract and are not called successful completions. Malformed traffic is checked against documented error/recovery behavior rather than assumed to produce inference results. Persistent malformed input without TLAST may require explicit reset; this must be stated in the interface contract.

Test execution must preserve exact command, exit code, seed/count, observed PASS marker and relevant warnings. FAIL, PASS and NOT RUN are distinct. A proof of an abstract primitive is not proof of the complete NPU wrapper. Post-synthesis estimated timing is not post-route timing closure. Real measured-data quality and classifier accuracy are independent from bit-exact RTL parity.
