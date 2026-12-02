# Bearing HIL development contract

Project 3 is frozen. Project 4 contains its pinned IP and all new wrappers.
Version 1: laptop generates or replays synchronous vibration/current windows, extracts the existing eight features, quantises with the trained model manifest and sends them via USB UART to an AXI bridge on Arty A7. AXI4-Lite configures the NPU; AXI4-Stream carries inference vectors/results. The board executes inference; the GUI compares logits and class against Python. No physical bearing is required.
Three modes: real recording replay (retain specimen and window provenance), synthetic bearing stimulus (explicitly uncalibrated), manual features (hypothetical). Never label synthetic classification as measured accuracy.
The simulator uses assumed geometry, characteristic defect frequencies, damped vibration bursts and illustrative current modulation. Its amplitudes are arbitrary, not calibrated SI units. Ball spin frequency is not necessarily the impact repetition frequency in a real bearing. Severity is a stimulus knob, not measured damage size or remaining life. Default 64 kHz is a simulator choice, not verified dataset metadata.
Train/evaluate using real Paderborn data with bearing-level splits; check licensing before commercial reuse. Do not mix synthetic samples into held-out measured evaluation.
Future stages: move DSP to FPGA after bandwidth/resource study; optionally use second Arty as signal emulator. Neither is required for version 1.
Acceptance: deterministic synthetic signals, finite eight-feature vectors, real-data provenance, independent AXI protocol tests, exact hardware/Python parity, post-route timing, actual board evidence. Synthetic model calibration, GUI integration, AXI and hardware tests remain pending.
