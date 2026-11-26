# Project 4 AXI contract v1

Frozen before RTL implementation, 2026-11-26. Acceptance is defined independently in VERIFICATION_PLAN.md. All buses use one 100 MHz clock and synchronous active-low `aresetn`. No AXI4-Full, DMA or processor is required. The application topology is fixed at 8→16→8→2; shift is configurable 0–15. The protected generic NPU remains unchanged.

## Module and signals

`bearing_axi_npu` ports: `aclk`, `aresetn`; AXI-Lite `s_axi_awaddr[7:0]`, `s_axi_awvalid`, `s_axi_awready`, `s_axi_wdata[31:0]`, `s_axi_wstrb[3:0]`, `s_axi_wvalid`, `s_axi_wready`, `s_axi_bresp[1:0]`, `s_axi_bvalid`, `s_axi_bready`, `s_axi_araddr[7:0]`, `s_axi_arvalid`, `s_axi_arready`, `s_axi_rdata[31:0]`, `s_axi_rresp[1:0]`, `s_axi_rvalid`, `s_axi_rready`; Stream `s_axis_tdata[31:0]`, `s_axis_tvalid`, `s_axis_tready`, `s_axis_tlast`, `m_axis_tdata[31:0]`, `m_axis_tvalid`, `m_axis_tready`, `m_axis_tlast`. No TKEEP: every beat has four valid bytes. No AXI protection/security attributes are used.

One outstanding write and one read are supported. AW and W are buffered independently in any arrival order. A joined write commits exactly once; B and R payload/valid remain stable until handshake. Unaligned or undefined addresses, forbidden writes and invalid values return SLVERR (2); successful accesses return OKAY (0). No response reordering. Zero WSTRB is a no-op at a writable valid address, including command registers; invalid/read-only addresses still reject writes. Ordinary registers merge selected byte lanes. Write-only registers read zero. Reset cancels all unfinished transactions and results; the master must restart canceled work.

## Register map (byte offsets)

| Offset | Name | Access and meaning |
|---|---|---|
| 00 | ID | RO `0x42434D31` (BCM1) |
| 04 | STATUS | RO bit0 reserved/busy (packet assembly through result retirement, or control inference), bit1 result_valid sticky, bit2 error sticky, bit3 model_ready, bit4 loading; others zero |
| 08 | CONTROL | WO one-hot command: bit0 START using feature registers; bit1 CLEAR_STATUS; bit2 BEGIN_LOAD. Selected strobes apply. Multiple/reserved command bits SLVERR. Zero command no-op. |
| 0C | SHIFT | RW low nibble shift (reset 4), upper bits must remain zero; writable only loading and idle; selected byte merge |
| 10 | FEATURE0 | RW signed feature bytes 0..3; idle-only |
| 14 | FEATURE1 | RW signed feature bytes 4..7; idle-only |
| 18 | RESULT | RO latest completed result word (same packing as stream beat0) |
| 1C | CYCLES | RO latest NPU inference cycles, zero for rejected packet |
| 20 | LOAD_COUNTS | RO bits15:0 unique weight count (0..272), bits31:16 unique bias count (0..26) |
| 24 | WEIGHT_ADDR | RW low 12 bits sparse NPU address; upper bits zero; idle/loading-only |
| 28 | WEIGHT_DATA | WO bits7:0 signed weight, commit only if WSTRB[0]; other bytes ignored. Reject address outside used image. Loading/idle-only |
| 2C | BIAS_ADDR | RW low 7 bits sparse address; upper bits zero; idle/loading-only |
| 30 | BIAS_DATA | WO signed INT32; only WSTRB=F accepted (0 no-op); partial nonzero write rejected to avoid incomplete bias. Loading/idle-only |
| 34 | MODEL_COMMIT | WO value 1, WSTRB[0] required; upper selected bits zero. Succeeds only loading, idle, exactly all required addresses loaded and shift valid. Sets ready and closes loading. |
| 38 | TOPOLOGY | RO `0x02081008`: input 8, hidden0 16, hidden1 8, output 2 |

BEGIN_LOAD is allowed only idle, clears model_ready, unique-address completeness maps/counts, sticky result/error and opens loading. It does not erase RAM; RAM contents cannot be used until every required address is written in this epoch and MODEL_COMMIT succeeds. Duplicate writes update data but not completeness counts. BEGIN_LOAD is required before any programming and before replacing a model. Model RAM writes while ready/closed or reserved are SLVERR, never silently accepted. CLEAR_STATUS clears sticky result/error only, can execute busy, and cannot cancel an inference. START requires idle+model_ready; otherwise SLVERR and sticky error. Configuring an unsupported topology is impossible: TOPOLOGY is read-only.

Used weight addresses: `layer*1024 + neuron*32 + input`, with `(inputs,neurons)` `(8,16),(16,8),(8,2)`: 272 unique weights. Bias addresses: `layer*32+neuron`, 26 unique biases. All other addresses are invalid. Reset clears loaded maps/ready/loading; no inference may use uninitialized BRAM. Configuration and RAM writes never coincide with NPU start.

## Features and results

Input stream is exactly two 32-bit beats, little-endian signed INT8 bytes. Beat0 features0–3 has TLAST=0. Beat1 features4–7 has TLAST=1. Features are: vibration RMS, vibration standard deviation, vibration crest factor, vibration excess kurtosis, current RMS, current standard deviation, current crest factor, current 4–12 kHz spectral fraction. Host applies the manifest's training-derived center/scale and saturation; FPGA receives only quantized bytes.

Output is exactly two beats. Beat0 bits7:0 signed healthy logit, bits15:8 signed damaged logit, bit16 predicted class (0 healthy/1 damaged), bits23:17 zero, bits31:24 error code. Beat1 is unsigned inference cycle count and TLAST=1; beat0 TLAST=0. Codes: 0 success, 1 model incomplete, 2 malformed input, 3 NPU error. Error results have zero logits/class/cycles. Class ties use index0. Latency counts clock edges from the NPU accepting start through its valid completion as observed by the wrapper; UART/host transport time is excluded. Verification checks this boundary definition against waveforms.

Every accepted stream packet ending TLAST produces one ordered two-beat response, including malformed/model-incomplete packets. Early TLAST produces error2. Missing TLAST on beat1 enters drain mode, accepts/discards until TLAST and then produces one error2. A sender that never sends TLAST holds reservation indefinitely; reset is the defined recovery. Output remains bitwise stable under backpressure. There is one in-flight packet/result; no queue-based drops. A valid framed packet with no model produces error1 without invoking the NPU. Packet shape errors take precedence over model readiness.

START produces the same sticky RESULT/CYCLES state but **no stream output**. Stream completion also updates the sticky registers. START is reserved until NPU completion; streaming is reserved from first input handshake through final output handshake. Any new input is backpressured during reservation. Reads remain available. Write commits have priority over a simultaneous first stream beat, by deasserting stream ready on the commit cycle. While a packet is reserved all model/config/feature writes and START are rejected; CLEAR_STATUS remains permitted. An accepted but not-yet-joined AW or W alone does not reserve the NPU.

## UART transport v1

Separate from the legacy Project3 protocol. 115200 baud, 8N1, one request outstanding, all multibyte integers little endian. Fixed 12-byte request: `A5 command address strobes data0[4] data1[4]` followed by one XOR checksum over command through data1 (13 bytes total). Commands: 01 AXI write (address+strobes+data0), 02 AXI read (address), 03 stream inference (data0+data1 eight features), 04 ping. Unused fields zero. All requests have the same length. Bridge validates checksum before any AXI side effect; bad checksum or unknown command receives error.

Fixed 12-byte response: `5A command status reserved data0[4] data1[4]` plus XOR over command through data1 (13 bytes total). status0=success; 1=checksum; 2=unknown command; 3=AXI SLVERR; 4=stream error; 5=RX frame/timeout error. Read returns data0; inference returns packed result and cycle count. Ping data0 is ID. No automatic retries of writes/inferences. UART receiver synchronizes RX with two flip-flops. Packet timeout (default 100 ms) resets partial packet reception; no acceptance of bytes while executing/responding is promised, so host waits for the complete reply. Framing errors clear the partial request. The host must resynchronize before retrying, and distinguish measured FPGA cycles from host monotonic round-trip time.
