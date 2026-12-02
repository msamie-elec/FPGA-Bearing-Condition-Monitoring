# GUI and engineering guide — reference review and factual audit

## Source artwork and selection

The user's `images.zip` contained **44 PNG reference diagrams**. They span early Python/FPGA architectural sketches, early verification counts, older synthesis/DSP experiments, and the latest FBCM_20 fully pipelined architecture and performance discussion.

- Reference images **1–16** focus on the early signal flow, bearing mechanics, model integration, GUI layout and hardware/host roles. The new flow and source-scope figures (`01`, `02`, `03`, `09`) re-create the still-valid aspects.
- Reference images **17–25** include resource/performance views and earlier RTL pipeline suggestions. Their early numerical counts, old timing results and proposed configurations are not blindly reused.
- Reference images **26–44** concentrate on the DSP48E1 register stages, the difference between internal and external registers, the final balanced pipeline and verified engineering metrics. Updated figures (`06`, `10`, `12`) use the **FBCM_20 actual netlist/result** rather than the older proposal.
- Earlier screenshot concepts of the connection/neuron inspector inspired `07`. Actual popup values are taken from the currently loaded model and host reference arithmetic. The PNG shows clearly labelled illustrative numerical examples.

All 12 final figures are newly rendered by `bearing/help_assets/generate_hires.py`, and are supplied as high-resolution PNG plus editable SVG. The project does **not** copy the original 44 chat screenshots as embedded help pages.

## Current figures and their scope

| ID | Diagram | Factual purpose |
|---|---|---|
| 01 | System flow | Recorded/virtual host input → features → shared SIM/IMP input |
| 02 | Source signals | One vibration channel plus one current channel; FPGA is a classifier |
| 03 | Neural topology | Bundled 8→4→2 example; 40 INT8 weights, six INT32 biases |
| 04 | Input equations | Current implementation's eight selected features |
| 05 | Fixed-point equations | Signed INT8, signed INT32 wrap, shift, saturation, ReLU, argmax |
| 06 | DSP pipeline | Eight DSP48E1; AREG/BREG/MREG/PREG = 1 |
| 07 | Inspector | Actual model-loaded connection weights and host trace; example calculation illustrative |
| 08 | SIM and IMP | Two signed-score engines; scores not vibration or probabilities |
| 09 | UART/AXI | USB UART bridge, AXI-Lite model programming, AXI-Stream inference |
| 10 | Verification | User-reported FPGA parity, RTL vectors, reset tests, WNS and DRC |
| 11 | Limits | IP deployment is not a validated diagnosis or bearing-behaviour model |
| 12 | Core latency | Deterministic user-measured cycle counts for four topologies |

## Distinctions that must remain accurate

- SIM is the Python bit-exact *neural network* reference, not a second physically simulated motor.
- IMP is actual FPGA result received over UART when connected/programmed. No IMP result should be invented when FPGA is disconnected.
- Raw vibration, motor current and FFT are acquired/computed on the host side. The FPGA receives only quantised feature vectors.
- The model is trained offline, then topology/weights/biases are loaded into an already configured FPGA. No online retraining is implemented.
- No 3D vibration measurements, bearing behavioural prediction, severity estimate or RUL calculation exists in this design.
- Experimental model metadata expressly says `experimental_quality_not_accepted`.
- DSP verification follows FBCM_20 netlist mapping, not the earlier FBCM_18/19 proposals.
- FBCM_20 hardware test: firmware `0x00140001`, 1,024/1,024 signed-logit comparisons over 4 topologies.
- Timing/DRC results refer to the user's reported 100 MHz FBCM_20 implementation; this GUI-only ZIP has not been rerouted in Vivado.
- The `p_1_out__1` synthesis optimisation warning is documented, not hidden.
- The XDC's two first-stage false paths should be rechecked in Vivado if regenerating the implementation.

## GUI smoke/regression tests

`python -m unittest discover -s tests -p 'test_*.py'` tests all original application functions plus plot export. On systems with a graphical display, the `test_live_layout.py` test additionally creates the actual GUI, loads a model, exercises display toggles, selects an edge and a node, and validates the layout still functions. The help guide has also been exercised under a virtual display; this does not guarantee identical DPI rendering on every Windows monitor.
