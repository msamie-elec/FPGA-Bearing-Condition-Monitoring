# Bearing condition monitoring architecture v1

Architecture frozen before new RTL, 2026-11-26. Target: Arty A7-35T (`xc7a35ticsg324-1L`), 100 MHz onboard oscillator. Imported neural IP and original tests remain frozen. Full interface contract: AXI_INTERFACE_SPEC.md; acceptance gates: VERIFICATION_PLAN.md.

```mermaid
flowchart LR
  R[Measured replay] --> DSP[Laptop DSP: eight features]
  S[Uncalibrated bearing simulator] --> DSP
  M[Manual features] --> Q[Manifest scaling and INT8 quantization]
  DSP --> Q
  Q --> P[Python exact reference and GUI]
  Q --> U[USB UART host]
  U --> B[UART framed request to AXI bridge]
  B --> L[AXI Lite registers and model loader]
  B --> A[AXI Stream packet interface]
  L --> N[Protected NPU 8 to 16 to 8 to 2]
  A --> N
  N --> O[Signed logits, class and cycle count]
  O --> B
  B --> U
```

## RTL hierarchy and ownership

`bearing_top` owns synchronized reset, RX synchronization, UART RX/TX and `uart_axi_bridge`. Bridge is AXI-Lite master and AXI-Stream source/sink. `bearing_axi_npu` owns both slave interfaces, a shared reservation controller, model completeness and result storage. It instantiates the unchanged `npu_accelerator_ip`, which contains `npu_scalable_core` and its eight weight banks. New bus RTL lives in rtl/axi; UART/control integration in rtl/integration; board top in rtl/top. No duplicated authoritative NPU source is maintained. Build projects reference the protected source directly; packaging uses a generated staging copy under build/ only.

## Hardware/software split

Version1 keeps sample generation/replay, spectral analysis, DSP, preprocessing, training and GUI on laptop. FPGA runs signed INT8 inference with INT32 accumulation/biases. Host programs all 272 weights and 26 biases, commits the model epoch and streams eight features. FPGA returns two signed logits, tie-stable class and cycle count. Python reference and actual FPGA output are separate display fields; no hardware connection is required for software operation. Actual data identities and labels are retained; synthetic modes are explicitly uncalibrated. Do not mix synthetic fixtures into held-out measured evaluation.

## Arbitration, reset and clocks

One synchronous 100 MHz domain; no generated data clocks. RX is the only asynchronous data input and passes through an ASYNC_REG two-flop synchronizer. Board reset uses asynchronous assertion and two-stage synchronous deassertion. UART state, packet parser, AXI channels, NPU control and model validity reset together. RAM is not physically cleared; completion tracking prevents its use until reloaded. AXI reset aborts queued transactions and stream reservation. Firmware follows one-request-at-a-time UART protocol. The wrapper arbitrates committed AXI writes ahead of a first stream beat and locks model writes from packet acceptance through output retirement. Malformed streams are drained through TLAST and return one error packet.

## Budgets and implementation gates

Initial planning budget (not measured implementation): total below 10,000 LUTs, 10,000 registers, 20 BRAM tiles and 40 DSPs, within the A7-35T. Protected NPU OOC baseline measured 970 LUTs/770 registers/4 BRAM/12 DSP; integrated resources must be measured separately. Fixed network has 26 neuron computations and 34 eight-lane groups. Budget NPU completion under 1,000 clocks (10 us); watchdog/latency tests must check measured implementation. UART 13-byte request plus 13-byte response costs about 2.26 ms at 115200 8N1 before software latency; do not equate this with NPU time. Model load has many acknowledged register writes and is intentionally slower than batched inference.

Board-level release gates: original integrity/regressions, independent AXI + end-to-end tests, multi-thousand exact inferences, practical formal safety evidence, synthesis and routed setup/hold nonnegative at 10ns, no unconstrained internal timing endpoints, reviewed I/O constraints, no unresolved DRC errors and reviewed CDC. Bitstream generation follows these gates; physical programming requires separate owner approval. UART asynchronous input/output timing exclusions must be narrowly scoped and justified, never used to hide internal paths. Expected physical part, board revision and UART pin direction must be checked before hardware testing.
