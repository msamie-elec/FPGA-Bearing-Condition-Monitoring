I agree with this direction. We have gradually moved away from the original purpose of the project by adding too many bearing-monitoring facilities and duplicating functionality across different pages.

> **Historical development record:** preserved for engineering provenance; not the current release instructions. Use the [current README](../README.md) and GUI for the final application.

**The primary purpose of this project is to demonstrate the industrial application of our reusable, configurable FPGA neural accelerator IP. Bearing condition monitoring is the application through which we demonstrate its capabilities.**

The GUI should communicate that distinction clearly.

We should simplify FBCM_34 and establish a definitive architecture for **FBCM_35**, with one functional workspace and four educational sections. All practical activities should take place in the main workspace. The other pages should explain the engineering and guide the user through those activities.

## **1. Overall GUI structure**

## **FPGA NEURAL ACCELERATOR**

Industrial application · Bearing condition monitoring

Main workspace

Project overview

Data & modelling

FPGA & IP

Practical experiments

Only the main workspace will execute inference, communicate with the FPGA, manipulate inputs or export results.

## **2. Main workspace — all functional activities**

We should retain the useful functionality developed in the earlier GUI versions, without adding unnecessary bearing-specific monitoring tools.

**FPGA Neural Accelerator | Bearing Condition Monitoring**

**01 · Input source**

Virtual

[Streamlined Bearing Fault Detection Using Artificial Intelligence in Permanent Magnet Synchronous Motors | MDPI](https://images.openai.com/static-rsc-4/0Nq4Cef8nawTaqwamhfMFSs57KT5D9X-fc0b6u21UxaFWlhYEgHRFFXcTBAiENwe63TtQcGKpbKK2gz80iEyqitNJFpIL-UkUg57FeG4S_DpUF1neW24g0k25Vso1bH5aq1b7t0CRIyrgTH3wc_5EgZcJI1jRXb1rXb5IjyZ9FU?purpose=inline)

Speed (RPM)

Load

Fault severity

Noise

Open MAT recording

Window start sample

0

**02 · Neural accelerator**

**Neural network**

Signals / FFT

Features

8 → 4 → 2 · INT8 weights · INT32 accumulation

Neuron / connection inspector

Selected weight, bias, accumulator and activation

**03 · FPGA setup**

[System Boards](https://images.openai.com/static-rsc-4/FWuZn9kyaL5R6KGNs_S922lCM3_xcP6nVKqsWwVPi2RhBZl0JxdI22wu5HtzLt574m7AHDs7fDvvDLFg7Puz_V2zcAPMA-GBLgCwPKPbafc-8egua7uPGlFTXeu_-t3j_UFMh52jryNpTM_Wf2SKhQW7TgwORuj3naWaUNmecm8?purpose=inline)

Firmware identified

Model programmed

UART active

Connect FPGA

Load model

Program model

**04 · Execution**

Python + FPGA

Run

Pause

Step

Reset

Exact match · 68 cycles

Export results

Illustrative layout — displayed scores and status indicators are examples, not live results.

The main workspace should allow the user to select three input sources:

| Source   | Purpose                                                                             |
| -------- | ----------------------------------------------------------------------------------- |
| Virtual  | Generate synthetic vibration and motor-current signals under controlled conditions. |
| Recorded | Replay actual experimental measurements from MAT files.                             |
| Manual   | Supply individual feature values directly to investigate neural network behaviour.  |

And two execution modes: **Python only** and **Python + FPGA**.

This provides sufficient functionality to demonstrate the accelerator without attempting to develop a complete commercial condition-monitoring product.

## **3. Project overview**

This page should explain why the project exists, its industrial relevance and the complete system architecture.

[Streamlined Bearing Fault Detection Using Artificial Intelligence in Permanent Magnet Synchronous Motors | MDPI](https://images.openai.com/static-rsc-4/0Nq4Cef8nawTaqwamhfMFSs57KT5D9X-fc0b6u21UxaFWlhYEgHRFFXcTBAiENwe63TtQcGKpbKK2gz80iEyqitNJFpIL-UkUg57FeG4S_DpUF1neW24g0k25Vso1bH5aq1b7t0CRIyrgTH3wc_5EgZcJI1jRXb1rXb5IjyZ9FU?purpose=inline)

[MEMS Sensor Selection Guide: Accelerometer, Gyroscope & Pressure Design 2026](https://images.openai.com/static-rsc-4/-jPDz9CDfPXWTbKBV_4zzT5oo91DnI4SaiaI1xvFKLOlB_lsrcbwFRsh2p41cs2X24BDt8x9uhQN996ONtHCKW6rMygMYGcArwKWromQVdJIVMaXsG1aWE-sVlMEGiCoBOt4EynCtsA3aOZCv0gx5Drc82PcWkUROnjh19OhSEY?purpose=inline)

[Arty A7-100T: Artix-7 FPGA Development Board - Digilent](https://images.openai.com/static-rsc-4/eo_fqomu7dZINQIURR-OhEkustKeOelBLQvIDE2gQC44_nKhBz0mN1T1DXUKn6EAFnyiAPuCAlnFCPQvHDiug9pBoYI-Zsu7XggP0VYTw6tcvwyZSbthhbkIqaS9pE6HV3EpCLhJKPiP4-QZJKCfR5HhKz0tzAtNdVTZ9MBRXFs?purpose=inline)

6

### **Industrial problem**

Industrial motors, pumps, turbines and other rotating machinery require reliable methods for detecting deterioration before mechanical failures occur.

Conventional threshold-based monitoring can struggle to distinguish changes caused by bearing damage from changes caused by operating speed, load and environmental noise.

AI offers a way to learn relationships between multiple signal features. FPGA implementation offers an opportunity to execute trained models with predictable computational latency and configurable hardware.

Our reusable neural accelerator addresses the need to deploy different supported neural network configurations without redesigning the RTL or regenerating the bitstream for every model.

### **Complete system overview**

Proposed documentation diagram. Offline training, runtime feature extraction and FPGA inference are distinct processes.

This page should also clearly distinguish the existing prototype from a future industrial deployment. Currently, the laptop performs signal processing and feature extraction; the FPGA performs neural inference. We are not claiming that the entire monitoring system operates independently on the FPGA.

## **4. Data and modelling**

This page should explain how we move from physical measurements to the inputs of the neural accelerator.

[The test rig of “Bearing Fault Dataset” of Paderborn. | Download Scientific Diagram](https://images.openai.com/static-rsc-4/XCU9_Uq99T3Vi7gh46UtiI6N26yd3Cpcy54JFrTQD8TmsmNm4zcw9DdA3HjY8k68BDqlkf4CJCO9VdSCcKRmJlhCAZ1-1EpFCfJeyitEoQDMy_1v4xkTqh7gXs6QtRJKH6etUzJdK96a65lkuhLIdWfQTaF__PIEFnaSfoCoPYo?purpose=inline)

**Paderborn Bearing Data Center**

Experimental recordings from a controlled bearing test rig, including vibration and motor-current measurements under different operating conditions and bearing states.

[Official dataset and documentation](https://mb.uni-paderborn.de/en/kat/research/bearing-datacenter?utm_source=chatgpt.com)

The page should explain the recording format, measured channels, operating conditions, bearing labels, windowing, feature extraction, model training, quantisation and evaluation.

### **From raw data to neural network inputs**

Illustrative signals and encoded values. Actual inputs depend on the selected recording and loaded model.

### **Mathematical feature definitions**

The equations should be properly typeset, accompanied by explanations of their physical significance.

| Feature                  | Mathematical definition                                                   |
| ------------------------ | ------------------------------------------------------------------------- |
| RMS                      | \\(\displaystyle \sqrt{\frac{1}{N}\sum\_{n=1}^{N}x_n^2}\\)                |
| Standard deviation       | \\(\displaystyle \sqrt{\frac{1}{N}\sum\_{n=1}^{N}(x_n-\mu)^2}\\)          |
| Crest factor             | \\(\displaystyle \frac{\max_n \|x_n\|}{\operatorname{RMS}(x)}\\)          |
| Excess kurtosis          | \\(\displaystyle \frac{\mathbb{E}[(x-\mu)^4]}{\sigma^4}-3\\)              |
| High-band power fraction | \\(\displaystyle \frac{P\_{4-12\\,\mathrm{kHz}}}{P\_{\mathrm{non-DC}}}\\) |

These definitions will be checked against the actual source implementation before publication.

The page must make clear that the neural network receives the **quantised feature vector**, not the entire raw vibration and current recordings.

It should also distinguish diagnostic accuracy from Python–FPGA arithmetic agreement. They are separate measures of system performance.

## **5. FPGA hardware and reusable IP**

This should be one of the most important sections of the project, particularly for our GitHub and professional portfolio.

[Reusable FPGA Configurable Neural Accelerator — GitHub](https://github.com/msamie-elec/FPGA-Configurable-Neural-Accelerator?utm_source=chatgpt.com)

### **Hardware architecture**

Conceptual hardware hierarchy. Final documentation will follow the actual RTL hierarchy and interfaces.

### **FPGA implementation evidence**

Based on our earlier implementation results, we have useful engineering evidence to present.

Clock frequency

# **100 MHz**

Timing slack

# **+1.475 ns**

Estimated power

# **76 mW**

**FPGA resource utilisation**

LUT

12%

Flip-flops

4%

DSP

13%

Block RAM

8%

LUTRAM

2%

BUFG

3%

Previously reported implementation figures. These must be reconciled with the final firmware reports before inclusion in the released guide.

The hardware section should cover both advantages and limitations.

| Advantages                          | Limitations                                             |
| ----------------------------------- | ------------------------------------------------------- |
| Reusable neural accelerator         | Limited supported network operations                    |
| Configurable topology               | Maximum layer widths and memory capacity                |
| Parallel INT8 arithmetic            | Quantisation can reduce model accuracy                  |
| Predictable inference cycles        | UART introduces communication overhead                  |
| Low estimated FPGA power            | Power estimate is not a physical measurement            |
| Model changes without new bitstream | Supported configurations only                           |
| Bit-exact Python comparison         | Arithmetic agreement does not prove diagnostic accuracy |

We should also include RTL simulation, regression testing, timing closure, hardware testing and remaining reliability limitations. This demonstrates the engineering effort rather than simply presenting an AI application.

## **6. Practical experiments — instructions only**

We can retain the six-option navigation menu from FBCM_34. However, the right-hand page will contain only instructions, diagrams, photographs and expected observations.

There will be **no duplicate execution controls or separate inference mechanisms**.

[Trends bei Kugellagern  für Elektroantriebe](https://images.openai.com/static-rsc-4/gKZqwMNEoDl83BPirqkUaXt-lXaV920vs0UmQK1EDm7rqMtgYCgq73sm5xf20Cj2QnOZnoMK-lFnRNCKdjBMXliV3kB1AJUa0fudeY_MVIpYDuuMG8fUvsqIorx_huVQsoLAkCgz5YYTvCWL7x7Qo9hJGEtOAeKtt98L0UBnlh4?purpose=inline)

**Experiment 1 — Virtual bearing monitoring**

Learn how to generate controlled inputs and examine the accelerator's response without physical hardware.

[New York](https://images.openai.com/static-rsc-4/p8D0684yIEL8InTPdLNw1r6aZWKXblUSa7bhwmZcap33YgV_7yKr5SicIzf85rDtuJ4pxHsJeeHuUoa7F9wTNCoRqXeqlImEav7CtbHCkSHudNaYqw8Ix-lNw9ZX0ozQ58AEE-iLFWdKgB7OW5tPZYjY4OZc0rCze7MtukLDwjg?purpose=inline)

**Experiment 2 — Physical FPGA verification**

Configure the FPGA, establish communication, program the model and compare exact inference results.

[Bearing test rig of Paderborn university experiment | Download Scientific Diagram](https://images.openai.com/static-rsc-4/Jyo7oQ5h7FRD9KOdueZWV15x-IKm2OK2akSOOrjvYQeGJkIBwWsBVq9skMX_Zatbn6TTo-1L7yiO4yge5B-P5Vob7UfvjaMLGlpUb7QdmFxsdoy45Q0KsbnMA4QMXeoTTQ5dIvOPfaVyd2s_XFT-4gCJymK8uV_tMBEwhzUn_xA?purpose=inline)

**Experiment 3 — Real experimental data**

Download recordings, load MAT files and evaluate inference using measured signals.

**Experiment 4 — Manual neural network inputs**

Investigate feature encoding, weights, neuron activations and sensitivity to input changes.

**Experiment 5 — Export and analyse results**

Export signals, features, scores and hardware comparison results for external analysis.

**Experiment 6 — Configurable neural accelerator**

Demonstrate different supported neural network architectures using the same FPGA bitstream.

### **Example of the instructional format**

Practical experiments / Experiment 3

# **Real experimental bearing data**

**Objective**

Demonstrate neural accelerator inference using actual experimental vibration and motor-current measurements.

[Episodic Training and Feature Orthogonality-Driven Domain Generalization for Rotating Machinery Fault Diagnosis Under Unseen Working Conditions](https://images.openai.com/static-rsc-4/ApJQQqX3CpfmEeAUVknjp-ebHy6Oi3aLtD4ECJWuAJDeMomc0HQs4Y16pPyfAcp9h9QwYnoD2DwQlG4QsVvehiLj9WvEMReqCV4_6lNqgHVpiZbRNza_-dyl5cJJQJMDITQ2qgu_YCuF7kaZidzYdZlJTWLX6ecNWHgvk1P4cK0?purpose=inline)

[mdpi.com](https://www.mdpi.com/2075-1702/13/7/563?utm_source=chatgpt.com)

**Required files**

**K001.zip**

Healthy bearing recordings

**KA04.zip**

Outer-race damaged bearing recordings

[Official dataset download](https://mb.uni-paderborn.de/kat/forschung/bearing-datacenter/data-sets-and-download?utm_source=chatgpt.com)

**Procedure**

1. Download and extract both archives.
2. Return to the **Main workspace**.
3. Load the trained neural network model.
4. Select Python only, or connect and program the FPGA for hardware comparison.
5. Click **Open MAT recording**.
6. Select `N09_M07_F10_K001_1.mat`.
7. Set the window start sample to zero.
8. Press **Step** to process one window.
9. Inspect the signals, FFT, features and neural network scores.
10. Press Run, followed by Pause, and export the results.
11. Repeat using `N09_M07_F10_KA04_1.mat`.

**Expected observations**

Illustrative waveforms, not measured experimental results.

**Assessment**

Compare the predicted class with the known bearing condition. Separately, check whether Python and FPGA produce identical signed output scores.

Every experiment should follow this consistent format: objective, prerequisites, numbered procedure, expected observations and assessment.

## **7. Visual and technical quality**

We should retain NiceGUI but use it differently. The engineering guide should essentially behave like a professionally illustrated technical manual, while the main workspace behaves like an interactive engineering application.

| Element               | Implementation approach                                  |
| --------------------- | -------------------------------------------------------- |
| Real equipment        | High-resolution photographs with appropriate permissions |
| System block diagrams | SVG vector graphics                                      |
| Hardware hierarchy    | SVG based on actual RTL                                  |
| Equations             | MathJax or MathML                                        |
| Live graphs           | Interactive plotting library                             |
| Instructions          | Native HTML text                                         |
| Page layout           | Responsive CSS                                           |
| Navigation            | Compact, consistent tabs                                 |
| Browser zoom          | 100%                                                     |
| Offline operation     | Locally bundled permitted assets                         |

We should avoid extracting small images from previous screenshots and enlarging them. That is one reason why the current images appear blurred.

## **8. Development plan for FBCM_35**

| Component             | Action                                                      |
| --------------------- | ----------------------------------------------------------- |
| Main workspace        | Restore and integrate the established functional facilities |
| Practical experiments | Remove duplicated inference controls                        |
| Project overview      | Develop complete illustrated documentation                  |
| Data and modelling    | Explain the complete data pipeline                          |
| FPGA and IP           | Document architecture, resources and verification           |
| Existing RTL          | Preserve unchanged                                          |
| Existing neural IP    | Preserve unchanged                                          |
| GUI validation        | Test layout, scrolling, resizing and callbacks              |
| Hardware validation   | Recheck Python–FPGA communication and arithmetic agreement  |

**I suggest treating this as our definitive GUI architecture**, rather than continuing to introduce new functionality with each iteration.

The priority is now to present the engineering work we have already undertaken in a coherent, attractive and technically accurate way.

The layouts above are design proposals, not implemented changes. Before producing FBCM_35, the current source, firmware reports, model configurations and image permissions need to be checked. In particular, I would not carry forward unverified diagnostic accuracy claims or present illustrative results as measured engineering evidence.